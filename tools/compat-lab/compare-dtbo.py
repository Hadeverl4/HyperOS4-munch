#!/usr/bin/env python3
"""Compare the stock munch dtbo.img entries with a built overlay dtbo (flattened
device tree parsed in pure Python; nothing executed). Reports board identity
and the set of node names / property names so structural drift is visible.
Usage: compare-dtbo.py <stock dtbo.img> <built overlay.dtbo> <out.json>"""
import hashlib, json, struct, sys

def parse(b):
    magic, total, off_struct, off_str, _, ver, _, _, sz_str, sz_struct = struct.unpack_from('>10I', b, 0)
    assert magic == 0xd00dfeed
    strs = b[off_str:off_str + sz_str]
    p = off_struct; path = []; nodes = set(); props = {}
    while True:
        tok = struct.unpack_from('>I', b, p)[0]; p += 4
        if tok == 1:
            e = b.index(b'\0', p); name = b[p:e].decode('ascii', 'replace'); p = (e + 4) & ~3
            path.append(name); nodes.add('/'.join(path))
        elif tok == 2: path.pop()
        elif tok == 3:
            ln, no = struct.unpack_from('>II', b, p); p += 8
            name = strs[no:strs.index(b'\0', no)].decode()
            props.setdefault(name, []).append(('/'.join(path), b[p:p + ln])); p = (p + ln + 3) & ~3
        elif tok == 4: continue
        elif tok == 9: break
        else: raise ValueError('bad token')
    return nodes, props

def summary(b):
    nodes, props = parse(b)
    def vals(n, as_str=True):
        out = []
        for path, v in props.get(n, []):
            out.append(v.rstrip(b'\0').decode('ascii', 'replace') if as_str else list(struct.unpack('>%dI' % (len(v) // 4), v[:len(v) // 4 * 4])))
        return out
    leaf = {n.rsplit('/', 1)[-1].split('@')[0] for n in nodes}
    return {'sha256': hashlib.sha256(b).hexdigest(), 'bytes': len(b), 'model': vals('model')[:2], 'compatibleRoot': [v for p, v in props.get('compatible', []) if p in ('', '/')][:1] and props['compatible'][0][1].replace(b'\0', b' ').decode('ascii', 'replace').strip(),
            'boardId': vals('qcom,board-id', False)[:1], 'msmId': vals('qcom,msm-id', False)[:1], 'nodes': len(nodes), 'propNames': len(props),
            'panels': sorted(x for x in leaf if x.startswith('qcom,mdss_dsi_')), '_leaf': leaf, '_props': set(props)}

d = open(sys.argv[1], 'rb').read()
magic, total, hsz, esz, cnt, eoff = struct.unpack_from('>IIIIII', d, 0)
assert magic == 0xd7b7ab1e
built = summary(open(sys.argv[2], 'rb').read())
entries = []
for i in range(cnt):
    size, off = struct.unpack_from('>II', d, eoff + i * esz)
    s = summary(d[off:off + size]); s['index'] = i; entries.append(s)
def score(s): return len(s['_leaf'] & built['_leaf']) / max(1, len(s['_leaf'] | built['_leaf']))
best = max(entries, key=score)
res = {'stockEntries': [{k: v for k, v in e.items() if not k.startswith('_')} for e in entries],
       'built': {k: v for k, v in built.items() if not k.startswith('_')},
       'closestStockEntry': best['index'], 'nodeNameJaccard': round(score(best), 4),
       'nodeNamesOnlyInStock': sorted(best['_leaf'] - built['_leaf'])[:150], 'nodeNamesOnlyInBuilt': sorted(built['_leaf'] - best['_leaf'])[:150],
       'propNamesOnlyInStock': sorted(best['_props'] - built['_props'])[:150], 'propNamesOnlyInBuilt': sorted(built['_props'] - best['_props'])[:150]}
json.dump(res, open(sys.argv[3], 'w'), indent=1)
print('stock entries', cnt, '| distinct models:', sorted({str(e['model']) for e in entries})[:8])
print('built:', built['model'], built['boardId'], built['msmId'], 'nodes', built['nodes'], 'panels', built['panels'])
print('closest stock entry', best['index'], best['model'], best['boardId'], 'nodes', best['nodes'], 'panels', best['panels'], 'jaccard', res['nodeNameJaccard'])
for k in ('nodeNamesOnlyInStock', 'nodeNamesOnlyInBuilt', 'propNamesOnlyInStock', 'propNamesOnlyInBuilt'):
    print(k, len(res[k]), ' '.join(res[k][:45]))
