#!/usr/bin/env python3
"""Boot animation for munch with the "Xiaomi HyperixOS" wordmark (owner request 2026-11-25), dependency-free.

Base: the stock munch bootanimation.zip (1080x2400, five frames, three progress dots at the bottom).
In every frame the old wordmark area ("Powered by" + "Xiaomi HyperOS") is blacked out and the new wordmark is
drawn from the vector made by build-munch-overlays-v4.py (white letters, blue "OS"); the dots are untouched.
Usage: make-bootanimation-hyperix.py <stock bootanimation.zip> <xiaomi_os_logo.xml> <out.zip> [<preview.png>]
"""
import io, os, re, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pngmini

src, vec, out = sys.argv[1:4]
preview = sys.argv[4] if len(sys.argv) > 4 else None
LOGO_W = 840          # px on a 1080 px wide screen (the pudding file, scaled 1:1 onto munch, was 948 px of 1220 and got cropped)
LOGO_TOP_FRAC = 0.4447  # top of the wordmark as a fraction of the screen height, as in the pudding file
SS = 4                # supersampling per axis
NUM = r'[-+]?(?:\d*\.\d+|\d+\.?)'


def flatten(d):
    """absolute M L H V C Z -> list of closed polygons [(x, y), ...]"""
    polys = []; cur = None; x = y = 0.0
    toks = re.findall(r'[MLHVCZ]|' + NUM, d); i = 0; cmd = None
    while i < len(toks):
        if toks[i].isalpha():
            cmd = toks[i]; i += 1
            if cmd == 'Z': continue
        if cmd == 'M':
            x, y = float(toks[i]), float(toks[i + 1]); i += 2; cur = [(x, y)]; polys.append(cur); cmd = 'L'
        elif cmd == 'L':
            x, y = float(toks[i]), float(toks[i + 1]); i += 2; cur.append((x, y))
        elif cmd == 'H':
            x = float(toks[i]); i += 1; cur.append((x, y))
        elif cmd == 'V':
            y = float(toks[i]); i += 1; cur.append((x, y))
        elif cmd == 'C':
            x1, y1, x2, y2, x3, y3 = (float(t) for t in toks[i:i + 6]); i += 6
            for k in range(1, 17):
                t = k / 16.0; u = 1 - t
                cur.append((u * u * u * x + 3 * u * u * t * x1 + 3 * u * t * t * x2 + t * t * t * x3,
                            u * u * u * y + 3 * u * u * t * y1 + 3 * u * t * t * y2 + t * t * t * y3))
            x, y = x3, y3
        else:
            raise ValueError('unsupported command')
    return polys


def coverage(polys, scale, w, h):
    """non-zero winding fill, SSxSS supersampling -> rows of coverage 0..255"""
    edges = []
    for p in polys:
        q = [(a * scale * SS, b * scale * SS) for a, b in p]
        for (x0, y0), (x1, y1) in zip(q, q[1:] + q[:1]):
            if y0 != y1: edges.append((x0, y0, x1, y1) if y0 < y1 else (x1, y1, x0, y0)) if False else edges.append((x0, y0, x1, y1))
    acc = [[0] * w for _ in range(h)]
    for sy in range(h * SS):
        yc = sy + 0.5; xs = []
        for x0, y0, x1, y1 in edges:
            if (y0 <= yc < y1) or (y1 <= yc < y0):
                xs.append((x0 + (yc - y0) * (x1 - x0) / (y1 - y0), 1 if y1 > y0 else -1))
        if not xs: continue
        xs.sort(); wind = 0; row = acc[sy // SS]
        for (xa, da), (xb, _) in zip(xs, xs[1:]):
            wind += da
            if wind:
                a = max(0, int(xa + 0.5)); b = min(w * SS, int(xb + 0.5))
                for sx in range(a, b): row[sx // SS] += 1
    full = SS * SS
    return [[min(255, v * 255 // full) for v in r] for r in acc]


s = open(vec, encoding='utf-8').read()
vw = float(re.search(r'viewportWidth="([\d.]+)"', s).group(1)); vh = float(re.search(r'viewportHeight="([\d.]+)"', s).group(1))
paths = re.findall(r'<path android:fillColor="#(\w{8})" android:pathData="([^"]+)"', s)
if len(paths) != 2: sys.exit('expected two paths (letters, OS)')
scale = LOGO_W / vw; lw = LOGO_W; lh = int(vh * scale + 1)
layers = [((255, 255, 255), coverage(flatten(paths[0][1]), scale, lw, lh)),
          ((int(paths[1][0][2:4], 16), int(paths[1][0][4:6], 16), int(paths[1][0][6:8], 16)), coverage(flatten(paths[1][1]), scale, lw, lh))]

z = zipfile.ZipFile(src); names = sorted(n for n in z.namelist() if n.endswith('.png'))
desc = z.read('desc.txt')
zo = zipfile.ZipFile(out, 'w', zipfile.ZIP_STORED)
zo.writestr(zipfile.ZipInfo('desc.txt', (2009, 1, 1, 0, 0, 0)), desc)
tmp = out + '.frame.png'
for n in names:
    open(tmp, 'wb').write(z.read(n))
    w, h, ch, rows = pngmini.read(tmp)
    if (w, h) != (1080, 2400): sys.exit('unexpected frame size')
    # old wordmark block = every lit row above the dots (dots are the last, small lit block)
    lit = [y for y, r in enumerate(rows) if max(r) > 8]
    gap = max(range(1, len(lit)), key=lambda k: lit[k] - lit[k - 1])
    for y in range(lit[0] - 4, lit[gap - 1] + 5): rows[y] = bytearray(w * ch)
    top = int(h * LOGO_TOP_FRAC); left = (w - lw) // 2
    if top + lh >= lit[gap] - 40: sys.exit('wordmark would touch the dots')
    for color, cov in layers:
        for yy in range(lh):
            r = rows[top + yy]; c = cov[yy]
            for xx in range(lw):
                a = c[xx]
                if a:
                    o = (left + xx) * ch
                    for k in range(3): r[o + k] = (r[o + k] * (255 - a) + color[k] * a) // 255
    pngmini.write(tmp, w, h, ch, rows)
    zo.writestr(zipfile.ZipInfo(n, (2009, 1, 1, 0, 0, 0)), open(tmp, 'rb').read())
    if preview and n == names[0]:
        crop = [r[60 * ch:(w - 60) * ch] for r in rows[top - 60:top + lh + 60]]
        pngmini.write(preview, w - 120, len(crop), ch, crop)
        full_small = [bytearray(b''.join(bytes(r[x * ch:x * ch + ch]) for x in range(0, w, 4))) for r in rows[::4]]
        pngmini.write(preview.replace('.png', '-full.png'), w // 4, len(full_small), ch, full_small)
os.remove(tmp); zo.close()
print('frames', len(names), 'wordmark %dx%d at (%d,%d)' % (lw, lh, (1080 - lw) // 2, int(2400 * LOGO_TOP_FRAC)), 'bytes', os.path.getsize(out))
