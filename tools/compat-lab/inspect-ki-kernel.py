#!/usr/bin/env python3
"""Read-only static inspection of the KiProject reference boot.img kernel:
embedded IKCONFIG (if any) and strings relevant to BPF support and kernel
version reporting. Parses bytes only; nothing is executed.
Usage: inspect-ki-kernel.py <boot.img> <stock munch config> <out.json> <out ki config>"""
import gzip, hashlib, json, re, struct, sys, zlib
boot, stockp, outp, cfgout = sys.argv[1:5]
d = open(boot, 'rb').read()
assert d[:8] == b'ANDROID!'
ksz = struct.unpack_from('<I', d, 8)[0]
k = d[4096:4096 + ksz]
res = {'bootSha256': hashlib.sha256(d).hexdigest(), 'kernelBytes': ksz, 'kernelSha256': hashlib.sha256(k).hexdigest(),
       'arm64ImageMagic': k[56:60] == b'ARMd'}
cfg = None
i = k.find(b'IKCFG_ST')
if i >= 0:
    j = k.find(b'IKCFG_ED', i)
    try:
        cfg = zlib.decompress(k[i + 8:j], 16 + zlib.MAX_WBITS).decode('utf-8', 'replace')
    except Exception as e:
        res['ikconfigError'] = str(e)
res['hasIkconfig'] = cfg is not None
def parse(t):
    c = {}
    for l in t.splitlines():
        m = re.match(r'(CONFIG_\w+)=(.*)', l)
        if m: c[m.group(1)] = m.group(2)
    return c
if cfg:
    open(cfgout, 'w', encoding='utf-8', newline='\n').write(cfg)
    ki, st = parse(cfg), parse(open(stockp, encoding='utf-8', errors='replace').read())
    res['configCount'] = len(ki)
    keys = sorted(set(ki) | set(st))
    diff = {x: [st.get(x), ki.get(x)] for x in keys if st.get(x) != ki.get(x)}
    res['configDiffCount'] = len(diff)
    pat = re.compile(r'BPF|BTF|KSU|SUSFS|NET_ACT|NET_CLS|NET_SCH|XFRM_MIGRATE|TRACE_GPU|HIDRAW|RD_LZ4|PARANOID|EROFS|DMABUF|UCLAMP|PSI|CGROUP|LTO|CFI|LOCALVERSION|KALLSYMS|SECURITY_SELINUX|MODULE_SIG|FUSE|INCREMENTAL|USERFAULTFD|KPROBE|FTRACE_SYSCALLS|UPROBE')
    res['relevantConfigDiff_stock_vs_ki'] = {x: v for x, v in diff.items() if pat.search(x)}
strs = set(m.group().decode() for m in re.finditer(rb'[\x20-\x7e]{6,}', k))
want = re.compile(r'susfs|spoof|set_uname|fake.?uname|bpf_ringbuf|BPF_MAP_TYPE|bpf_probe_read_kernel|bpf_ktime_get_boot_ns|bpf_skb_.*adjust|bpf_get_netns_cookie|bpf_sk_storage|btf_vmlinux|\b5\.1[05]\.\d+|\b5\.4\.\d+|\b6\.\d+\.\d+-|Linux version', re.I)
hits = sorted(s for s in strs if want.search(s) and len(s) < 160)
res['interestingStringCount'] = len(hits); res['interestingStrings'] = hits[:200]
json.dump(res, open(outp, 'w', encoding='utf-8'), indent=1)
print(json.dumps({k2: v for k2, v in res.items() if k2 not in ('interestingStrings', 'relevantConfigDiff_stock_vs_ki')}, indent=1))
print('\n'.join(hits[:120]))
if cfg:
    for x, v in res['relevantConfigDiff_stock_vs_ki'].items(): print(x, v)
