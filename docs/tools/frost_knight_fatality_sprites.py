# Sprites des fatalities du Frost Knight (FKF1, FKF2, FKF3), a partir de celles du
# Hell Knight de Brutal Doom (HKF1, HKF2, HKF3 : sprites/Fatality/Fatality_HellKnight).
# Ces sprites montrent le marine ET le Hell Knight. Le marine reste tel quel (pixels
# identiques) ; seul le Hell Knight est recolore comme le Frost Knight :
#  - peau / fourrure / jambes -> gris de meme luminance (releve sur KRBR vs BOS2 :
#    le Frost Knight est un Hell Knight desature, jambes un peu plus sombres) ;
#  - sang vert -> sang rouge (le Frost Knight saigne rouge) ;
#  - boule de feu verte dans la main (HKF3) -> petite lueur cyan.
# Les decalages (grAb) des originaux sont recopies.
# Usage : python3 frost_knight_fatality_sprites.py <dossier HKF*.png> <sortie>
import sys, os, glob, struct, zlib
from collections import deque
import numpy as np
from PIL import Image

def grab(path):
    d = open(path, 'rb').read(); i = 8
    while i < len(d):
        l = struct.unpack('>I', d[i:i+4])[0]; t = d[i+4:i+8]
        if t == b'grAb': return struct.unpack('>ii', d[i+8:i+16])
        i += 12 + l
    return None

def write_grab(path, x, y):
    d = open(path, 'rb').read()
    l = struct.unpack('>I', d[8:12])[0]; end = 8 + 12 + l
    body = b'grAb' + struct.pack('>ii', x, y)
    chunk = struct.pack('>I', 8) + body + struct.pack('>I', zlib.crc32(body) & 0xffffffff)
    open(path, 'wb').write(d[:end] + chunk + d[end:])

# Luminance Hell Knight -> luminance Frost Knight (mediane, sprites KRBR A/E/F/G 1)
LUT_IN = [0, 8, 24, 40, 56, 72, 88, 104, 120, 136, 152, 168, 184, 200, 255]
LUT_OUT = [12, 19, 29, 26, 35, 49, 61, 92, 110, 130, 149, 163, 187, 209, 235]

def rng(a, lo, hi): return (a >= lo) & (a <= hi)

def components(mask):
    """Composantes 8-connexes : (labels, tailles)."""
    H, W = mask.shape; lab = np.full((H, W), -1, int); sizes = []
    for y0, x0 in zip(*np.nonzero(mask)):
        if lab[y0, x0] >= 0: continue
        n = len(sizes); q = deque([(y0, x0)]); lab[y0, x0] = n; s = 0
        while q:
            y, x = q.popleft(); s += 1
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    yy, xx = y+dy, x+dx
                    if 0 <= yy < H and 0 <= xx < W and mask[yy, xx] and lab[yy, xx] < 0:
                        lab[yy, xx] = n; q.append((yy, xx))
        sizes.append(s)
    return lab, sizes

def geodesic_label(opaque, seeds):
    """Chaque pixel opaque prend l'etiquette de la graine la plus proche (en restant
    dans la silhouette). seeds : tableau int, -1 = pas de graine."""
    H, W = opaque.shape; lab = seeds.copy(); q = deque(zip(*np.nonzero(seeds >= 0)))
    while q:
        y, x = q.popleft()
        for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            yy, xx = y+dy, x+dx
            if 0 <= yy < H and 0 <= xx < W and opaque[yy, xx] and lab[yy, xx] < 0:
                lab[yy, xx] = lab[y, x]; q.append((yy, xx))
    return lab

MARINE, KNIGHT = 0, 1

def grow(m, n):
    o = m.copy()
    for _ in range(n):
        p = o.copy()
        p[1:] |= o[:-1]; p[:-1] |= o[1:]; p[:, 1:] |= o[:, :-1]; p[:, :-1] |= o[:, 1:]
        o = p
    return o

def convert(src, dst):
    im = Image.open(src); name = os.path.basename(src)
    idx = np.array(im); t = im.info.get('transparency')
    rgba = np.array(im.convert('RGBA')).astype(float)
    opaque = rgba[..., 3] > 0
    if t is not None: opaque &= idx != t
    green = opaque & rng(idx, 112, 127)

    # Armure du marine = plus grande zone verte, puis les zones vertes d'au moins 25 px
    # a moins de 4 px de l'armure deja trouvee (torse et jambes separes par la ceinture).
    lab, sizes = components(green)
    marine_g = np.zeros_like(green); fire = np.zeros_like(green); gblood = np.zeros_like(green)
    if sizes and max(sizes) >= 60:   # sinon pas de marine (cadavres, chevalier seul)
        marine_g |= lab == int(np.argmax(sizes))
        changed = True
        while changed:
            changed = False; near = grow(marine_g, 4)
            for n, s in enumerate(sizes):
                m = lab == n
                if s >= 25 and not (m & marine_g).any() and (m & near).any():
                    marine_g |= m; changed = True
    for n, s in enumerate(sizes):
        m = lab == n
        if (m & marine_g).any(): continue
        if name.startswith('HKF3') and s >= 10: fire |= m   # boule de feu (main)
        else: gblood |= m                                   # eclaboussures = sang
    # Bottes du marine (olive 152-159) collees a son armure : graine marine aussi
    olab, osz = components(opaque & rng(idx, 152, 159))
    near = grow(marine_g, 2); boots = np.zeros_like(green)
    for n in range(len(osz)):
        m = olab == n
        if (m & near).any(): boots |= m
    # Graines : marine = son armure ; chevalier = peau orange / brune (48-79, 144-151)
    seeds = np.full(idx.shape, -1, int)
    seeds[marine_g | boots] = MARINE
    seeds[opaque & (rng(idx, 48, 79) | rng(idx, 144, 151)) & ~marine_g] = KNIGHT
    if (seeds == MARINE).sum() == 0:
        seeds[opaque & (seeds < 0) & ~gblood & ~fire] = KNIGHT   # corps au sol seul
    who = geodesic_label(opaque, seeds)

    out = rgba.copy()
    r, g, b = rgba[..., 0], rgba[..., 1], rgba[..., 2]
    L = (0.3*r + 0.59*g + 0.11*b)
    # Sang vert : olive sombre (1-12 hors bruns 1-2), olive 152-159 cote chevalier,
    # eclaboussures vertes, et vert du chevalier qui n'est pas la boule de feu.
    olive = opaque & rng(idx, 9, 12)
    blood = olive | gblood | (opaque & rng(idx, 152, 159) & (who == KNIGHT) & ~boots) \
        | (green & ~marine_g & ~fire & (who == KNIGHT))
    knight = opaque & (who == KNIGHT) & ~blood & ~fire & ~marine_g & ~boots
    # chevalier -> gris
    gl = np.interp(L, LUT_IN, LUT_OUT)
    for c in range(3): out[..., c][knight] = gl[knight]
    # sang -> rouge sombre (meme luminance perceptible que le sang rouge de BD)
    rl = np.clip(L * 2.6 + 18, 40, 200)
    out[..., 0][blood] = rl[blood]; out[..., 1][blood] = rl[blood]*0.1; out[..., 2][blood] = rl[blood]*0.08
    # boule de feu -> lueur cyan (sans halo trop sature)
    M = np.maximum(np.maximum(r, g), b)
    out[..., 0][fire] = M[fire]*0.55; out[..., 1][fire] = M[fire]*0.92; out[..., 2][fire] = M[fire]
    out[..., 3][~opaque] = 0
    o = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), 'RGBA')
    o.save(dst)
    gr = grab(src)
    if gr: write_grab(dst, *gr)

def main(src_dir, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    files = sorted(glob.glob(os.path.join(src_dir, 'HKF*.png')))
    for f in files:
        n = os.path.basename(f)
        convert(f, os.path.join(out_dir, 'FKF' + n[3:]))
    print(len(files), 'sprites')

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
