# png2dds.py <ein.png> <aus.dds>: 32-Bit-PNG (nicht verschachtelt) in DXT5 mit Mipmaps, nur Standardbibliothek
import struct, sys, zlib
def lies(p):
    d = open(p, 'rb').read(); i = 8; idat = b''
    while i < len(d):
        n, t = struct.unpack('>I4s', d[i:i+8]); c = d[i+8:i+8+n]; i += 12 + n
        if t == b'IHDR': w, h, bit, art = struct.unpack('>IIBB', c[:10])
        if t == b'IDAT': idat += c
    assert bit == 8 and art == 6, 'nur RGBA 8 Bit'
    r = zlib.decompress(idat); z = w * 4; vor = bytearray(z); b = []
    for y in range(h):
        f = r[y * (z + 1)]; a = bytearray(r[y * (z + 1) + 1:(y + 1) * (z + 1)])
        for x in range(z):
            l = a[x-4] if x > 3 else 0; o = vor[x]; lo = vor[x-4] if x > 3 else 0
            if f == 1: a[x] = (a[x] + l) & 255
            elif f == 2: a[x] = (a[x] + o) & 255
            elif f == 3: a[x] = (a[x] + (l + o) // 2) & 255
            elif f == 4:
                p0 = l + o - lo; pa, pb, pc = abs(p0 - l), abs(p0 - o), abs(p0 - lo)
                a[x] = (a[x] + (l if pa <= pb and pa <= pc else o if pb <= pc else lo)) & 255
        vor = a; b.append([tuple(a[x:x+4]) for x in range(0, z, 4)])
    return w, h, b
def halb(b):
    h, w = max(1, len(b) // 2), max(1, len(b[0]) // 2); aus = []
    for y in range(h):
        zeile = []
        for x in range(w):
            q = [b[min(2*y+j, len(b)-1)][min(2*x+i, len(b[0])-1)] for j in (0, 1) for i in (0, 1)]
            s = sum(p[3] for p in q); al = (s + 2) // 4
            zeile.append(tuple((sum(p[k] * p[3] for p in q) // s) if s else sum(p[k] for p in q) // 4 for k in range(3)) + (al,))
        aus.append(zeile)
    return aus
def f565(c): return ((c[0]*31+127)//255) << 11 | ((c[1]*63+127)//255) << 5 | ((c[2]*31+127)//255)
def rgb(v): return ((v >> 11)*255//31, ((v >> 5) & 63)*255//63, (v & 31)*255//31)
def block(b, bx, by):
    px = [b[min(by+j, len(b)-1)][min(bx+i, len(b[0])-1)] for j in range(4) for i in range(4)]
    st = [255, 0] + [((7-k)*255)//7 for k in range(1, 7)]; bits = 0
    for i, p in enumerate(px): bits |= min(range(8), key=lambda k: abs(st[k]-p[3])) << (3*i)
    sicht = [p for p in px if p[3] > 0] or px
    hell = lambda p: p[0]*3 + p[1]*6 + p[2]
    c0, c1 = f565(max(sicht, key=hell)), f565(min(sicht, key=hell))
    if c0 < c1: c0, c1 = c1, c0
    A, B = rgb(c0), rgb(c1); pal = [A, B, tuple((2*A[k]+B[k])//3 for k in range(3)), tuple((A[k]+2*B[k])//3 for k in range(3))]; ci = 0
    for i, p in enumerate(px): ci |= min(range(4), key=lambda k: sum((pal[k][m]-p[m])**2 for m in range(3))) << (2*i)
    return bytes([255, 0]) + bits.to_bytes(6, 'little') + struct.pack('<HHI', c0, c1, ci)
w, h, b = lies(sys.argv[1]); st = [b]
while len(st[-1]) > 4 and len(st[-1][0]) > 4: st.append(halb(st[-1]))
data = b''.join(block(s, x, y) for s in st for y in range(0, len(s), 4) for x in range(0, len(s[0]), 4))
k = b'DDS ' + struct.pack('<II', 124, 0x1|0x2|0x4|0x1000|0x20000|0x80000) + struct.pack('<III', h, w, (w//4)*(h//4)*16) + struct.pack('<II', 0, len(st)) + b'\0'*44
k += struct.pack('<II', 32, 0x4) + b'DXT5' + struct.pack('<5I', 0, 0, 0, 0, 0) + struct.pack('<I', 0x1000|0x8|0x400000) + struct.pack('<4I', 0, 0, 0, 0)
open(sys.argv[2], 'wb').write(k + data); print(sys.argv[2], w, h, len(st), 'Stufen')
