#!/usr/bin/env python3
"""HyperOS4-munch kernel v6: expose the Xiaomi display parameter interface that the stock MIUI/HyperOS
displayfeature HAL uses (/sys/class/drm/card0-DSI-1/disp_param), on top of the LineageOS sm8250 display code
that already implements the backend (dsi_display_set_disp_param -> dsi_panel_set_disp_param: dimming, HBM, FOD...).

Own implementation (GPL-2.0, same licence as the files it changes), modelled on the attribute interface of
Xiaomi's munch-s-oss drm_sysfs.c (store: hex u32; show: last value "0x%08X"). Differences from Xiaomi:
  - only DSI connectors accept writes (Xiaomi casts any connector's bridge to a DSI bridge),
  - show returns the last parameter kept by the existing g_param in dsi_display_mi.c via a new getter.
Usage: apply-disp-param.py <kernel source root>   (idempotent; exits non-zero if an anchor is missing)
"""
import sys, os

root = sys.argv[1]
MARK = 'HyperOS4-munch disp_param'


def patch(rel, edits):
    p = os.path.join(root, rel)
    s = open(p, encoding='utf-8', errors='surrogateescape').read()
    if MARK in s:
        print('already patched', rel); return
    for anchor, new, where in edits:
        if s.count(anchor) != 1:
            sys.exit('anchor not unique/missing in %s: %r (count %d)' % (rel, anchor[:60], s.count(anchor)))
        s = s.replace(anchor, new + anchor if where == 'before' else anchor + new, 1)
    open(p, 'w', encoding='utf-8', errors='surrogateescape').write(s)
    print('patched', rel)


# 1. getter next to the existing setter (keeps the last value written)
patch('techpack/display/msm/dsi/dsi_display_mi.c', [(
    'int dsi_display_hbm_set_disp_param(struct drm_connector *connector,',
    '/* %s: last value for the sysfs show handler */\n'
    'int dsi_display_get_disp_param(struct drm_connector *connector, u32 *param_type)\n'
    '{\n'
    '\tif (!param_type)\n'
    '\t\treturn -EINVAL;\n'
    '\t*param_type = (u32)atomic64_read(&g_param);\n'
    '\treturn 0;\n'
    '}\n\n' % MARK, 'before')])

# 1b. prototype next to the existing hbm declaration (avoids -Wmissing-prototypes under -Werror)
patch('techpack/display/msm/dsi/dsi_display.h', [(
    'int dsi_display_hbm_set_disp_param(struct drm_connector *connector,',
    '/* %s */\nint dsi_display_get_disp_param(struct drm_connector *connector, u32 *param_type);\n' % MARK, 'before')])

# 2. sysfs attribute on the DRM connector device
patch('drivers/gpu/drm/drm_sysfs.c', [
    ('static DEVICE_ATTR_RW(status);',
     '/* %s: Xiaomi displayfeature interface (backend in techpack/display dsi_display_mi.c) */\n'
     'extern int dsi_display_set_disp_param(struct drm_connector *connector, u32 param_type);\n'
     'extern int dsi_display_get_disp_param(struct drm_connector *connector, u32 *param_type);\n'
     '\n'
     'static ssize_t disp_param_store(struct device *device,\n'
     '\t\t\t\tstruct device_attribute *attr,\n'
     '\t\t\t\tconst char *buf, size_t count)\n'
     '{\n'
     '\tstruct drm_connector *connector = to_drm_connector(device);\n'
     '\tchar tmp[24];\n'
     '\tsize_t n = min(count, sizeof(tmp) - 1);\n'
     '\tu32 param;\n'
     '\tint ret;\n'
     '\n'
     '\tif (connector->connector_type != DRM_MODE_CONNECTOR_DSI)\n'
     '\t\treturn -EINVAL;\n'
     '\tmemcpy(tmp, buf, n);\n'
     '\ttmp[n] = 0;\n'
     '\tret = kstrtouint(strim(tmp), 16, &param);\n'
     '\tif (ret)\n'
     '\t\treturn -EINVAL;\n'
     '\tret = dsi_display_set_disp_param(connector, param);\n'
     '\treturn ret ? ret : count;\n'
     '}\n'
     '\n'
     'static ssize_t disp_param_show(struct device *device,\n'
     '\t\t\t       struct device_attribute *attr, char *buf)\n'
     '{\n'
     '\tstruct drm_connector *connector = to_drm_connector(device);\n'
     '\tu32 param = 0;\n'
     '\n'
     '\tdsi_display_get_disp_param(connector, &param);\n'
     '\treturn snprintf(buf, PAGE_SIZE, "0x%%08X\\n", param);\n'
     '}\n'
     'static DEVICE_ATTR_RW(disp_param);\n\n' % MARK, 'before'),
    ('\t&dev_attr_modes.attr,\n', '\t&dev_attr_disp_param.attr,\n', 'after'),
])
