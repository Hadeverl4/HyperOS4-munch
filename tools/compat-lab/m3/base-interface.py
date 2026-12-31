#!/usr/bin/env python3
"""Milestone 3 / P6 (read-only): extract the "munch base" interface that any upper ROM (system/system_ext/product/mi_ext) must
satisfy: vendor VINTF (target level, HAL instances with versions), framework compatibility matrices the vendor requires,
VNDK version, vendor SELinux policy version, vendor/odm build props the framework reads, kernel version + key configs,
logical partition sizes in super.
Container hyperos4-apk:local --network none:
  /v/vendor.img (base vendor)  /o/odm_a.img (base odm, optional)  /k (kernel build dir with config, build-info.txt)  /out
"""
import json, os, re, subprocess, sys
import xml.etree.ElementTree as ET


def extract(img, d):
    os.makedirs(d, exist_ok=True)
    r = subprocess.run(['fsck.erofs', '--extract=' + d, img], capture_output=True, text=True)
    return r.returncode == 0


V = '/tmp/v'; extract('/v/vendor.img', V)
O = '/tmp/o'; has_odm = os.path.isfile('/o/odm_a.img') and extract('/o/odm_a.img', O)
rep = {'status': 'READ_ONLY_INTERFACE_V1'}


def manifests(root):
    hals = []; levels = set(); kernel_req = []
    for dp, _, fns in os.walk(os.path.join(root, 'etc/vintf')):
        for f in sorted(fns):
            if not f.endswith('.xml'): continue
            p = os.path.join(dp, f)
            try: t = ET.parse(p).getroot()
            except ET.ParseError: continue
            if t.tag == 'manifest':
                if t.get('target-level'): levels.add(t.get('target-level'))
                for h in t.findall('hal'):
                    name = (h.findtext('name') or '').strip(); fmt = h.get('format', 'hidl')
                    vers = [v.text.strip() for v in h.findall('version') if v.text]
                    insts = ['%s/%s' % ((i.findtext('name') or '').strip(), (i.findtext('instance') or '').strip()) for i in h.findall('interface')]
                    insts += [(f.text or '').strip() for f in h.findall('fqname')]
                    hals.append({'format': fmt, 'name': name, 'versions': vers, 'instances': sorted(set(insts)), 'file': os.path.relpath(p, root)})
    return sorted(levels), hals


def matrix(root):
    out = []
    for dp, _, fns in os.walk(os.path.join(root, 'etc/vintf')):
        for f in sorted(fns):
            if not f.endswith('.xml'): continue
            try: t = ET.parse(os.path.join(dp, f)).getroot()
            except ET.ParseError: continue
            if t.tag == 'compatibility-matrix':
                for h in t.findall('hal'):
                    out.append({'name': (h.findtext('name') or '').strip(), 'format': h.get('format', 'hidl'), 'optional': h.get('optional'),
                                'versions': [v.text.strip() for v in h.findall('version') if v.text], 'file': f})
    return out


lv, hals = manifests(V)
rep['vendorTargetLevel'] = lv
rep['vendorHals'] = hals
rep['vendorHalCount'] = len(hals)
rep['vendorFrameworkMatrix'] = matrix(V)
if has_odm:
    ol, oh = manifests(O); rep['odmHals'] = oh
props = {}
for f in ('build.prop', 'default.prop', 'etc/build.prop'):
    p = os.path.join(V, f)
    if os.path.isfile(p):
        for l in open(p, errors='replace'):
            if '=' in l and not l.startswith('#'):
                k, v = l.strip().split('=', 1); props[k] = v
keep = r'^(ro\.vndk\.version|ro\.board\.(api_level|first_api_level|platform)|ro\.product\.(first_api_level|vendor\.device|board)|ro\.vendor\.build\.(fingerprint|version\.sdk|security_patch)|ro\.hardware|ro\.boot|ro\.treble|ro\.vendor\.api_level|ro\.surface_flinger|ro\.hardware\.)'
rep['vendorProps'] = {k: v for k, v in sorted(props.items()) if re.match(keep, k)}
for f in ('etc/selinux/plat_sepolicy_vers.txt', 'etc/selinux/vendor_sepolicy.cil.version'):
    p = os.path.join(V, f)
    if os.path.isfile(p): rep[f.split('/')[-1]] = open(p).read().strip()
rep['vendorSepolicyFiles'] = sorted(os.listdir(os.path.join(V, 'etc/selinux'))) if os.path.isdir(os.path.join(V, 'etc/selinux')) else []
cfg = {}
if os.path.isfile('/k/config'):
    for l in open('/k/config'):
        m = re.match(r'(CONFIG_[A-Z0-9_]+)=(.*)', l.strip())
        if m: cfg[m.group(1)] = m.group(2)
info = dict(l.strip().split('=', 1) for l in open('/k/build-info.txt') if '=' in l) if os.path.isfile('/k/build-info.txt') else {}
want = ['CONFIG_ANDROID_BINDERFS', 'CONFIG_ANDROID_BINDER_IPC', 'CONFIG_BPF_SYSCALL', 'CONFIG_CGROUP_BPF', 'CONFIG_BPF_JIT', 'CONFIG_BPFLOADER_UNAME_OVERRIDE',
        'CONFIG_BPFLOADER_UNAME_RELEASE', 'CONFIG_PSI', 'CONFIG_F2FS_FS_COMPRESSION', 'CONFIG_FS_ENCRYPTION', 'CONFIG_FS_VERITY', 'CONFIG_USERFAULTFD',
        'CONFIG_MEMFD_ASHMEM_SHIM', 'CONFIG_DEVTMPFS', 'CONFIG_CGROUP_PIDS', 'CONFIG_IKCONFIG_PROC', 'CONFIG_SECURITY_SELINUX', 'CONFIG_MODVERSIONS']
rep['kernel'] = {'release': info.get('kernelrelease'), 'imageSha256': info.get('image_sha256'), 'configs': {k: cfg.get(k, 'n') for k in want}}
json.dump(rep, open('/out/munch-base-interface-v1.json', 'w'), indent=1)
print(json.dumps({k: (v if not isinstance(v, list) else len(v)) for k, v in rep.items() if k not in ('vendorProps', 'kernel')}, indent=1))
print(json.dumps(rep['vendorProps'], indent=1)); print(json.dumps(rep['kernel'], indent=1))
