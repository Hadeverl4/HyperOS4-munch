#!/usr/bin/env python3
"""M3 Q2 (read-only): device-tree audit for the munch boot chain.
For each candidate pair <base DTB, dtbo> it
  1. picks the base FDT for kona v2.1 (msm-id 0x164 0x20001) and the dtbo entry for munch (board-id 0x32),
  2. checks that EVERY external fixup label of the overlay exists in the base __symbols__ (ABL's overlay apply
     fails hard on an unresolved label, so anything below 100 %% is a boot blocker),
  3. simulates the overlay merge by path (property values only; phandle numbers are not renumbered),
  4. collects charging / battery / thermal-mitigation nodes of the merged tree and compares them, property by
     property, with the reference pair (stock base + stock dtbo).
Pure Python, nothing executed from the inputs.
  5. optional --image <kernel Image>: every compatible of an enabled node in each merged tree is looked up in the
     kernel Image (built-in of_device_id tables); the Lineage-own pair is the baseline for "devices lost/gained".
Usage: q2-dt-audit.py [--image <kernel Image>] <out.json> <ref-label>=<base>,<dtbo> [<label>=<base>,<dtbo> ...]
       (the first pair is the reference; <base> may be a vendor_boot dtb section, a .dtb or a dtb concatenation;
        <dtbo> may be a dtbo.img DT table or a single .dtbo; ':same' pairs another label's dtbo with this base)
"""
import hashlib, json, re, struct, sys

MSM_V21 = (0x164, 0x20001)
BOARD_MUNCH = 0x32
CHG_RE = re.compile(r'smb5|qpnp-qg|fg-gen4|fg_gen4|bq27z561|bq2597x|ln8000|batterydata|battery-data|battery|charger|'
                    r'pd_policy|pd-policy|usbpd|cp_qc30|step-chg|jeita|thermal-mitigation|thermal-fcc|cutoff|'
                    r'qcom,fcc|float-volt|fv-max|recharge|ffc|cp-|xm_|mi,|bms|pmic-voter|usb-icl', re.I)


def sha(b): return hashlib.sha256(b).hexdigest()


def fdt_blobs(d):
    if d[:4] == b'\xd7\xb7\xab\x1e':                      # Android DT table (dtbo.img)
        esz, n, off = struct.unpack_from('>III', d, 12)
        for i in range(n):
            sz, o = struct.unpack_from('>II', d, off + i * esz)
            yield i, d[o:o + sz]
        return
    i, k = 0, 0
    while True:
        i = d.find(b'\xd0\x0d\xfe\xed', i)
        if i < 0: return
        tot = struct.unpack_from('>I', d, i + 4)[0]
        if tot < 40 or i + tot > len(d): i += 4; continue
        yield k, d[i:i + tot]; i += tot; k += 1


def parse(b):
    magic, total, o_st, o_str, _, ver, _, _, s_str, s_st = struct.unpack_from('>10I', b, 0)
    if magic != 0xd00dfeed or total != len(b): raise SystemExit('bad FDT header')
    strs = b[o_str:o_str + s_str]
    p, end = o_st, o_st + s_st
    nodes, stack = {}, []
    while p < end:
        tok = struct.unpack_from('>I', b, p)[0]; p += 4
        if tok == 1:
            e = b.index(b'\0', p); name = b[p:e].decode('utf-8', 'replace'); p = (e + 4) & ~3
            stack.append(name)
            path = '/' + '/'.join(stack[1:]) if len(stack) > 1 else '/'
            nodes.setdefault(path, {})
        elif tok == 2:
            stack.pop()
        elif tok == 3:
            ln, no = struct.unpack_from('>II', b, p); p += 8
            pname = strs[no:strs.index(b'\0', no)].decode()
            path = '/' + '/'.join(stack[1:]) if len(stack) > 1 else '/'
            nodes[path][pname] = b[p:p + ln]; p = (p + ln + 3) & ~3
        elif tok == 4:
            continue
        elif tok == 9:
            break
        else:
            raise SystemExit('bad FDT token %d' % tok)
    return nodes


def cells(v): return list(struct.unpack('>%dI' % (len(v) // 4), v)) if len(v) % 4 == 0 else None


def strlist(v):
    if v and v[-1:] == b'\0' and all(32 <= c < 127 or c == 0 for c in v):
        return [s.decode() for s in v[:-1].split(b'\0')]
    return None


def show(v):
    s = strlist(v)
    if s is not None and not (len(v) % 4 == 0 and len(s) == 1 and len(s[0]) < 2): return s
    c = cells(v)
    if c is not None: return c if len(c) <= 48 else c[:48] + ['...%d cells' % len(c)]
    return v.hex()[:96]


def pick_base(path):
    d = open(path, 'rb').read()
    for i, b in fdt_blobs(d):
        n = parse(b)
        mid = cells(n.get('/', {}).get('qcom,msm-id', b'')) or []
        if tuple(mid[:2]) == MSM_V21:
            return {'file': path, 'index': i, 'bytes': len(b), 'sha256': sha(b)}, n
    raise SystemExit('no kona v2.1 FDT in ' + path)


def pick_overlay(path):
    d = open(path, 'rb').read()
    for i, b in fdt_blobs(d):
        n = parse(b)
        bid = cells(n.get('/', {}).get('qcom,board-id', b'')) or []
        if bid[:1] == [BOARD_MUNCH]:
            model = (strlist(n['/'].get('model', b'')) or ['-'])[0]
            return {'file': path, 'index': i, 'bytes': len(b), 'sha256': sha(b), 'model': model}, n
    raise SystemExit('no munch (board-id 0x32) overlay in ' + path)


def merge(base, ovl):
    syms = {k: strlist(v)[0] for k, v in base.get('/__symbols__', {}).items()}
    fix = {}
    for label, v in ovl.get('/__fixups__', {}).items():
        for ref in strlist(v) or []:
            fix.setdefault(label, []).append(ref)
    unresolved = sorted(l for l in fix if l not in syms)
    frag_target = {}
    for label, refs in fix.items():
        for r in refs:
            pth, prop, _ = r.rsplit(':', 2)
            if prop == 'target' and re.fullmatch(r'/fragment@[^/]+', pth):
                frag_target[pth] = label
    merged = {k: dict(v) for k, v in base.items()}
    frags = [p for p in ovl if re.fullmatch(r'/fragment@[^/]+', p)]   # blob order = apply order
    dest = {}
    for path in frags:                                   # external targets: target-path or a __fixups__ label
        if 'target-path' in ovl[path]:
            dest[path] = strlist(ovl[path]['target-path'])[0]
        elif path in frag_target and frag_target[path] in syms:
            dest[path] = syms[frag_target[path]]
    ph = {}                                              # local targets: a phandle of a node defined in this overlay
    for p, props in ovl.items():
        v = props.get('phandle') or props.get('linux,phandle')
        if v and len(v) == 4: ph[struct.unpack('>I', v)[0]] = p
    for _ in range(16):
        progress = False
        for path in frags:
            if path in dest or 'target' not in ovl[path]: continue
            src = ph.get(struct.unpack('>I', ovl[path]['target'][:4])[0])
            if not src: continue
            m = re.match(r'(/fragment@[^/]+)/__overlay__(.*)$', src)
            if m and m.group(1) in dest:
                dest[path] = dest[m.group(1)].rstrip('/') + m.group(2) or '/'; progress = True
        if not progress: break
    unresolved_frags = [p for p in frags if p not in dest]
    for path in frags:
        tp = dest.get(path)
        if tp is None: continue
        pre = path + '/__overlay__'
        for p, props in ovl.items():
            if p == pre or p.startswith(pre + '/'):
                dst = (tp.rstrip('/') + p[len(pre):]) or '/'
                tgt = merged.setdefault(dst, {})
                for k, v in props.items():
                    if k not in ('phandle', 'linux,phandle'): tgt[k] = v
    return merged, {'fixupLabels': len(fix), 'unresolvedLabels': unresolved, 'fragments': sum(1 for p in ovl if re.fullmatch(r'/fragment@[^/]+', p)),
                    'unresolvedFragments': unresolved_frags}


def charging_nodes(m):
    out = {}
    for path, props in m.items():
        comp = ' '.join(strlist(props.get('compatible', b'')) or [])
        if CHG_RE.search(path.rsplit('/', 1)[-1]) or CHG_RE.search(comp) or any(CHG_RE.search(k) for k in props):
            st = (strlist(props.get('status', b'okay\0')) or ['okay'])[0]
            out[path] = {'compatible': comp, 'status': st,
                         'props': {k: v for k, v in props.items() if CHG_RE.search(k) or k in ('compatible', 'status') or 'qcom,' in k or 'ti,' in k or 'mi,' in k}}
    return out


def enabled_compatibles(m):
    out = {}
    for path, props in m.items():
        if path.startswith(('/__', '/fragment@')) or '/__' in path: continue
        st = (strlist(props.get('status', b'okay\0')) or ['okay'])[0]
        if st not in ('okay', 'ok'): continue
        for c in strlist(props.get('compatible', b'')) or []:
            out.setdefault(c, []).append(path)
    return out


def main():
    args = sys.argv[1:]
    image = None
    if args[0] == '--image':
        image = open(args[1], 'rb').read(); args = args[2:]
    out = args[0]
    pairs = []
    for a in args[1:]:
        label, rest = a.split('=', 1); bp, dp = rest.split(',', 1); pairs.append((label, bp, dp))
    rep = {'tool': 'q2-dt-audit.py', 'selection': {'baseMsmId': '0x164 0x20001', 'overlayBoardId': '0x32'}, 'pairs': {}, 'diffVsRef': {}}
    merged = {}
    for label, bp, dp in pairs:
        bi, bn = pick_base(bp); oi, on = pick_overlay(dp)
        m, st = merge(bn, on); merged[label] = m
        ch = charging_nodes(m)
        rep['pairs'][label] = {'base': bi, 'overlay': oi, 'baseNodes': len(bn), 'baseSymbols': len(bn.get('/__symbols__', {})),
                               'overlayNodes': len(on), **st, 'applyGate': 'PASS' if not st['unresolvedLabels'] and not st['unresolvedFragments'] else 'FAIL',
                               'mergedNodes': len(m), 'chargingNodes': len(ch)}
    ref = pairs[0][0]
    rc = charging_nodes(merged[ref])
    for label, _, _ in pairs[1:]:
        cc = charging_nodes(merged[label])
        d = {'nodesOnlyInRef': sorted(set(rc) - set(cc)), 'nodesOnlyHere': sorted(set(cc) - set(rc)), 'nodes': {}}
        for path in sorted(set(rc) & set(cc)):
            a, b = rc[path]['props'], cc[path]['props']
            only_r = {k: show(a[k]) for k in sorted(set(a) - set(b))}
            only_h = {k: show(b[k]) for k in sorted(set(b) - set(a))}
            diff = {k: {'ref': show(a[k]), 'here': show(b[k])} for k in sorted(set(a) & set(b)) if a[k] != b[k] and k not in ('phandle',)
                    and not (len(a[k]) == 4 and len(b[k]) == 4 and k.endswith(('-supply', 'parent', 'qcom,battery-data', 'io-channels')))}
            if only_r or only_h or diff or rc[path]['status'] != cc[path]['status']:
                d['nodes'][path] = {'status': [rc[path]['status'], cc[path]['status']], 'onlyInRef': only_r, 'onlyHere': only_h, 'changed': diff}
        d['summary'] = {'commonNodes': len(set(rc) & set(cc)), 'nodesWithDifferences': len(d['nodes']),
                        'propsOnlyInRef': sum(len(v['onlyInRef']) for v in d['nodes'].values()),
                        'propsOnlyHere': sum(len(v['onlyHere']) for v in d['nodes'].values()),
                        'propsChanged': sum(len(v['changed']) for v in d['nodes'].values())}
        rep['diffVsRef'][label] = d
    if image is not None:
        rep['image'] = {'bytes': len(image), 'sha256': sha(image)}
        image_strs = set(image.split(b'\0'))             # every NUL-delimited string of the Image, indexed once
        cov = {}
        for label in merged:
            ec = enabled_compatibles(merged[label])
            # a node is driven if ANY of its compatible strings is in the Image (fallback compatibles count)
            nodes = {}
            for c, paths in ec.items():
                for p_ in paths: nodes.setdefault(p_, []).append(c)
            undriven = {p_: cs for p_, cs in nodes.items() if not any(c.encode() in image_strs for c in cs)}
            cov[label] = {'enabledNodesWithCompatible': len(nodes), 'nodesWithoutBuiltinDriver': len(undriven),
                          'undrivenCompatibles': sorted({cs[0] for cs in undriven.values()})}
        rep['builtinDriverCoverage'] = cov
        for label in merged:
            if label == pairs[0][0]: continue
        for a_ in merged:
            for b_ in merged:
                if a_ != b_:
                    rep.setdefault('undrivenDelta', {})['%s_minus_%s' % (a_, b_)] = sorted(set(cov[a_]['undrivenCompatibles']) - set(cov[b_]['undrivenCompatibles']))
    json.dump(rep, open(out, 'w'), indent=1)
    for label, p in rep['pairs'].items():
        print('%-10s base[%d] %dB syms=%d | overlay[%d] %dB fixups=%d unresolved=%d frags=%d unresolvedFrags=%d | apply=%s | chargingNodes=%d' % (
            label, p['base']['index'], p['base']['bytes'], p['baseSymbols'], p['overlay']['index'], p['overlay']['bytes'], p['fixupLabels'],
            len(p['unresolvedLabels']), p['fragments'], len(p['unresolvedFragments']), p['applyGate'], p['chargingNodes']))
        if p['unresolvedLabels']: print('   unresolved labels:', p['unresolvedLabels'][:40])
    for label, d in rep['diffVsRef'].items():
        print('vs %s -> %s: %s; nodes only in ref %d, only here %d' % (ref, label, d['summary'], len(d['nodesOnlyInRef']), len(d['nodesOnlyHere'])))
    for label, c in rep.get('builtinDriverCoverage', {}).items():
        print('coverage %-18s enabled nodes %d, without built-in driver %d' % (label, c['enabledNodesWithCompatible'], c['nodesWithoutBuiltinDriver']))


main()
