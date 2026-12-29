"""heic2png.py IN.heic OUT.png — a minimal HEIF reader: the primary item (a grid of HEVC tiles, or one HEVC image), each tile decoded
by ffmpeg's HEVC decoder, stitched, cropped to the grid size, rotated/mirrored as irot/imir say."""
import sys, struct, subprocess, io
import numpy as np
from PIL import Image

data = open(sys.argv[1], "rb").read()

def boxes(b, off, end):
    while off < end:
        size, typ = struct.unpack(">I4s", b[off:off + 8]); hdr = 8
        if size == 1: size = struct.unpack(">Q", b[off + 8:off + 16])[0]; hdr = 16
        elif size == 0: size = end - off
        yield typ.decode("latin1"), off + hdr, off + size
        off += size

def find(b, off, end, name):
    for t, s, e in boxes(b, off, end):
        if t == name: return s, e

top = {t: (s, e) for t, s, e in boxes(data, 0, len(data))}
ms, me = top["meta"]; ms += 4                                  # full box
meta = {t: (s, e) for t, s, e in boxes(data, ms, me)}

def uint(b, o, n): return int.from_bytes(b[o:o + n], "big") if n else 0

s, e = meta["pitm"]; ver = data[s]; primary = uint(data, s + 4, 2 if ver == 0 else 4)
# iinf
s, e = meta["iinf"]; ver = data[s]; o = s + 4 + (2 if ver == 0 else 4); types = {}
for t, bs, be in boxes(data, o, e):
    v = data[bs]; p = bs + 4
    iid = uint(data, p, 2 if v < 3 else 4); p += 2 if v < 3 else 4; p += 2
    types[iid] = data[p:p + 4].decode("latin1")
# iloc
s, e = meta["iloc"]; ver = data[s]; p = s + 4
osz, lsz = data[p] >> 4, data[p] & 15; bsz = data[p + 1] >> 4; isz = data[p + 1] & 15 if ver in (1, 2) else 0; p += 2
n = uint(data, p, 2 if ver < 2 else 4); p += 2 if ver < 2 else 4; loc = {}
for _ in range(n):
    iid = uint(data, p, 2 if ver < 2 else 4); p += 2 if ver < 2 else 4
    cm = (uint(data, p, 2) & 15) if ver in (1, 2) else 0
    if ver in (1, 2): p += 2
    p += 2; base = uint(data, p, bsz); p += bsz; ec = uint(data, p, 2); p += 2; ext = []
    for _ in range(ec):
        p += isz; eo = uint(data, p, osz); p += osz; el = uint(data, p, lsz); p += lsz; ext.append((base + eo, el))
    if cm == 1: ext = [(meta["idat"][0] + o, l) for o, l in ext]          # in the meta's idat box
    loc[iid] = ext
def item(iid): return b"".join(data[o:o + l] for o, l in loc[iid])
# iref dimg
refs = {}
if "iref" in meta:
    s, e = meta["iref"]; ver = data[s]
    for t, bs, be in boxes(data, s + 4, e):
        w = 2 if ver == 0 else 4; fr = uint(data, bs, w); c = uint(data, bs + w, 2)
        refs.setdefault(t, {})[fr] = [uint(data, bs + w + 2 + i * w, w) for i in range(c)]
# iprp
s, e = meta["iprp"]; ipco = find(data, s, e, "ipco"); ipma = find(data, s, e, "ipma")
props = [(t, bs, be) for t, bs, be in boxes(data, ipco[0], ipco[1])]
assoc = {}; p = ipma[0]; ver = data[p]; flags = uint(data, p + 1, 3); p += 4; n = uint(data, p, 4); p += 4
for _ in range(n):
    iid = uint(data, p, 2 if ver < 1 else 4); p += 2 if ver < 1 else 4; c = data[p]; p += 1; L = []
    for _ in range(c):
        if flags & 1: v = uint(data, p, 2) & 0x7FFF; p += 2
        else: v = data[p] & 0x7F; p += 1
        L.append(v)
    assoc[iid] = L
def prop(iid, name):
    for k in assoc.get(iid, []):
        if k and props[k - 1][0] == name: return props[k - 1]

def hvcc_nals(bs, be):
    b = data[bs:be]; p = 22; na = b[p]; p += 1; out = b""
    for _ in range(na):
        p += 1; cnt = uint(b, p, 2); p += 2
        for _ in range(cnt):
            l = uint(b, p, 2); p += 2; out += b"\0\0\0\1" + b[p:p + l]; p += l
    return out

def decode(iid):
    _, bs, be = prop(iid, "hvcC"); raw = item(iid); p = 0; nal = hvcc_nals(bs, be)
    while p < len(raw):
        l = uint(raw, p, 4); p += 4; nal += b"\0\0\0\1" + raw[p:p + l]; p += l
    png = subprocess.run(["ffmpeg", "-v", "error", "-f", "hevc", "-i", "-", "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"],
                         input=nal, capture_output=True, check=True).stdout
    return Image.open(io.BytesIO(png)).convert("RGB")

if types[primary] == "grid":
    g = item(primary); rows, cols = g[2] + 1, g[3] + 1; big = g[1] & 1
    W = uint(g, 4, 4 if big else 2); H = uint(g, 4 + (4 if big else 2), 4 if big else 2)
    tiles = [decode(t) for t in refs["dimg"][primary]]; tw, th = tiles[0].size
    im = Image.new("RGB", (cols * tw, rows * th))
    for i, t in enumerate(tiles): im.paste(t, ((i % cols) * tw, (i // cols) * th))
    im = im.crop((0, 0, W, H))
else:
    im = decode(primary)
r = prop(primary, "irot")
if r: im = im.rotate(90 * (data[r[1]] & 3), expand=True)
m = prop(primary, "imir")
if m: im = im.transpose(Image.FLIP_TOP_BOTTOM if (data[m[1]] & 1) == 0 else Image.FLIP_LEFT_RIGHT)
im.save(sys.argv[2]); print(sys.argv[2], im.size)
