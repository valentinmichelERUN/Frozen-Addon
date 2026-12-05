# Genere les sprites du Frost Vile a partir de l'Archvile de Brutal Doom (DIAB, DIBR, gore),
# a la maniere du concept de Valentin (C:\Doommod\FrostVile\FRV1A1.png) :
#  - corps et tete passes dans la palette bleu ardoise / blanc bleute du concept ;
#  - bras droit en glace (texture et couleurs du Frost Demon), plus epais, avec des stalactites ;
#  - tibias en jambieres sombres (comme les jambes GKNI du concept), cuisses et pieds bruns ;
#  - la lumiere de feu (jaune/orange) des poses d'attaque devient une lueur cyan glacee ;
#  - le sang reste rouge.
# Les poses de marche A-F de Brutal Doom sont en paires miroir (DIABA2D8...) : comme le bras de
# glace n'est pas symetrique, chaque angle est ecrit dans son propre fichier (FRV1A2, FRV1A8...).
#
# Usage : python3 frost_vile_sprites.py <dossier sprites/Monsters/Archvile de BD> <dossier de sortie>
# Le chunk grAb (decalage) est recalcule et ecrit dans chaque PNG.
import sys, os, struct, zlib, glob, colorsys
import numpy as np
from PIL import Image, ImageFile
from scipy import ndimage as ndi
ImageFile.LOAD_TRUNCATED_IMAGES = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frost_vile_arms import WALK, RIGHT, SAME_AS, GORE_RIGHT

PREFIX = {'DIAB': 'FRV1', 'DIBR': 'FRV2', 'VID2': 'FRV3', 'VID3': 'FRV4',
          'VILP': 'FRV5', 'DIAG': 'FRV6', 'XVIP': 'FRV7', 'PNTG': 'FRVP'}
RIGHT_SIDE = {'1': 'L', '2': 'L', '8': 'L', '4': 'R', '5': 'R', '6': 'R', '3': 'F', '7': 'N'}
RNG = np.random.RandomState(1234)
FIRE_FRAMES = 'GHIJKLMNOPYZ[]'   # poses eclairees par le feu : le rouge y est du feu, pas du sang

# ---------------------------------------------------------------- PNG + grAb
def grab(p):
    d = open(p, 'rb').read(); i = 8
    while i < len(d):
        l, t = struct.unpack('>I4s', d[i:i+8])
        if t == b'grAb': return struct.unpack('>ii', d[i+8:i+16])
        i += 12 + l
    return None

def save(a, g, path):
    Image.fromarray(a.astype(np.uint8), 'RGBA').save(path, optimize=True)
    d = open(path, 'rb').read()
    l = struct.unpack('>I', d[8:12])[0]; end = 8 + 12 + l
    body = b'grAb' + struct.pack('>ii', int(g[0]), int(g[1]))
    chunk = struct.pack('>I', 8) + body + struct.pack('>I', zlib.crc32(body) & 0xffffffff)
    open(path, 'wb').write(d[:end] + chunk + d[end:])

def index(dirs):
    idx = {}
    for d in dirs:
        for p in glob.glob(os.path.join(d, '*.png')):
            n = os.path.basename(p)[:-4]
            pre, rest = n[:4], n[4:]
            for k in range(0, len(rest), 2):
                pr = rest[k:k+2]
                if len(pr) < 2: continue
                key = (pre, pr[0], pr[1])
                if k == 0 or key not in idx: idx[key] = (p, k == 2)
    return idx

def load(path, mirrored):
    a = np.array(Image.open(path).convert('RGBA')).astype(np.int32)
    g = grab(path) or (a.shape[1] // 2, a.shape[0] - 4)
    if mirrored:
        a = a[:, ::-1].copy(); g = (a.shape[1] - g[0], g[1])
    return a, g

# ---------------------------------------------------------------- palettes
def ramp(points):
    xs = np.array([p[0] for p in points], float); cs = np.array([p[1] for p in points], float)
    lut = np.stack([np.interp(np.arange(256), xs, cs[:, k]) for k in range(3)], -1)
    return lut
# corps : rampe relevee sur le concept (bleu nuit -> ardoise -> blanc bleute)
BODY = ramp([(0, (0, 0, 0)), (20, (14, 20, 30)), (40, (26, 40, 64)), (65, (50, 68, 98)),
             (95, (80, 97, 125)), (125, (110, 127, 150)), (155, (134, 158, 190)),
             (185, (163, 192, 222)), (215, (198, 220, 240)), (255, (238, 248, 255))])
# glace du bras (couleurs du Frost Demon / du bras du concept)
ICE = ramp([(0, (4, 16, 44)), (50, (16, 60, 130)), (100, (40, 130, 215)), (150, (95, 195, 248)),
            (200, (165, 228, 255)), (235, (215, 245, 255)), (255, (245, 253, 255))])
# lueur glacee (remplace la lumiere du feu)
GLOW = ramp([(0, (4, 20, 50)), (80, (20, 95, 175)), (150, (75, 185, 245)), (200, (160, 228, 255)),
             (255, (240, 252, 255))])
# jambieres (gris acier bleute) et peau des jambes (brun des jambes GKNI du concept)
GREAVE = ramp([(0, (6, 7, 10)), (60, (24, 27, 34)), (120, (56, 62, 74)), (180, (100, 108, 124)),
               (255, (170, 178, 192))])
LEGSKIN = ramp([(0, (10, 6, 2)), (60, (60, 38, 20)), (120, (118, 82, 48)), (180, (170, 128, 84)),
                (255, (225, 190, 140))])

def lum(a): return np.clip(a[..., :3] @ np.array([0.299, 0.587, 0.114]), 0, 255)

def hsv(a):
    rgb = a[..., :3] / 255.0
    mx = rgb.max(-1); mn = rgb.min(-1); d = mx - mn
    h = np.zeros_like(mx)
    m = d > 1e-6
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    i = m & (mx == r); h[i] = ((g - b)[i] / d[i]) % 6
    i = m & (mx == g); h[i] = (b - r)[i] / d[i] + 2
    i = m & (mx == b); h[i] = (r - g)[i] / d[i] + 4
    h = h * 60
    s = np.where(mx > 0, d / np.maximum(mx, 1e-6), 0)
    return h, s, mx

# histogram matching : la peau de l'Archvile est plus claire que le corps du concept
SRC_Q = np.array([0, 40, 70, 95, 120, 145, 170, 200, 255], float)
TGT_Q = np.array([0, 22, 45, 68, 92, 118, 148, 190, 250], float)
def body_lum(L): return np.interp(L, SRC_Q, TGT_Q)

# ---------------------------------------------------------------- masks
def seg_dist(shape, pts):
    H, W = shape
    yy, xx = np.mgrid[0:H, 0:W]
    best = np.full(shape, 1e9); tpar = np.zeros(shape)
    total = sum(np.hypot(pts[i+1][0]-pts[i][0], pts[i+1][1]-pts[i][1]) for i in range(len(pts)-1)) or 1
    acc = 0
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i+1]
        dx, dy = x1 - x0, y1 - y0; L2 = dx*dx + dy*dy or 1
        t = np.clip(((xx - x0) * dx + (yy - y0) * dy) / L2, 0, 1)
        d = np.hypot(xx - (x0 + t*dx), yy - (y0 + t*dy))
        seg = np.hypot(dx, dy)
        m = d < best
        best[m] = d[m]; tpar[m] = (acc + t[m] * seg) / total
        acc += seg
    return best, tpar

def arm_masks(a, pts):
    """masque du bras existant (pixels a glacer) et masque des pixels ajoutes (epaisseur de glace)"""
    M = a[..., 3] > 0
    d, t = seg_dist(M.shape, pts)
    hx, hy = pts[-1]
    yy, xx = np.mgrid[0:M.shape[0], 0:M.shape[1]]
    dh = np.hypot(xx - hx, yy - hy)
    width = 2.6 + 1.6 * t                      # plus epais vers la main
    arm = M & (((d <= width) & (t > 0.12)) | (dh <= 6.5))
    # epaississement : la glace deborde du bras (pas de l'epaule)
    grow = ~M & (((d <= width + 1.6) & (t > 0.35)) | (dh <= 7.5))
    grow &= ndi.binary_dilation(arm, iterations=2)
    return arm, grow

def icicles(shape, region, n=6):
    """stalactites qui pendent sous la glace"""
    out = np.zeros(shape, bool); tip = np.zeros(shape, bool)
    ys, xs = np.nonzero(region)
    if len(xs) == 0: return out, tip
    cols = sorted(set(xs))
    picks = RNG.choice(cols, size=min(n, len(cols)), replace=False)
    for x in picks:
        y = ys[xs == x].max()
        L = RNG.randint(2, 6)
        for k in range(1, L + 1):
            if y + k < shape[0]: out[y + k, x] = True
        if y + L < shape[0]: tip[y + L, x] = True
    return out, tip

# ---------------------------------------------------------------- recolor
def recolor(a, g, arm_pts=None, legs=True, keep_red=True, red_is_glow=False):
    out = a.copy()
    M = a[..., 3] > 0
    if not M.any(): return out
    L = lum(a); h, s, v = hsv(a)
    red = (((h < 14) | (h > 340)) & (s > 0.55) & (a[..., 0] > 60)) & M
    if red_is_glow: glow_red, red = red, np.zeros_like(red)
    else: glow_red = np.zeros_like(red)
    lit = np.clip((s - 0.35) / 0.35, 0, 1) * ((h > 28) & (h < 68)) * np.clip((v - 0.45) / 0.3, 0, 1)
    bl = body_lum(L).astype(int).clip(0, 255)
    col = BODY[bl]
    # jambes
    if legs:
        ys = np.nonzero(M)[0]; bottom = ys.max(); top = ys.min()
        if bottom - top > 60:
            yy = np.arange(a.shape[0])[:, None] * np.ones((1, a.shape[1]))
            hip, knee, ankle = bottom - 33, bottom - 18, bottom - 4
            thigh = (yy > hip) & (yy <= knee); shin = (yy > knee) & (yy <= ankle); foot = yy > ankle
            Ll = (L * 0.85).astype(int).clip(0, 255)
            col = np.where((thigh | foot)[..., None], LEGSKIN[Ll], col)
            col = np.where(shin[..., None], GREAVE[(L * 0.8).astype(int).clip(0, 255)], col)
    gcol = GLOW[np.clip(L * 1.05, 0, 255).astype(int)]
    col = col * (1 - lit[..., None] * 0.7) + gcol * (lit[..., None] * 0.7)
    col = np.where(glow_red[..., None], GLOW[np.clip(L * 1.6 + 40, 0, 255).astype(int)], col)
    out[..., :3] = np.where(M[..., None], col, a[..., :3])
    if keep_red:
        out[red, :3] = a[red, :3]
    # bras de glace
    if arm_pts is not None:
        arm, grow = arm_masks(a, arm_pts)
        arm &= ~red
        il = np.clip(L * 1.15 + 35, 0, 255)
        noise = RNG.randint(-18, 19, size=L.shape)
        ice = ICE[np.clip(il + noise, 0, 255).astype(int)]
        out[arm, :3] = ice[arm]
        # pixels ajoutes : glace plus claire au coeur, bord fonce
        gd = ndi.distance_transform_edt(~(arm | grow))
        border = grow & ~ndi.binary_erosion(arm | grow)
        gl = np.clip(170 + RNG.randint(-35, 30, size=L.shape), 0, 255).astype(int)
        out[grow, :3] = ICE[gl][grow]
        out[border, :3] = ICE[np.full(L.shape, 70)][border]
        out[grow, 3] = 255
        # reflets blancs
        spark = (arm | grow) & (RNG.rand(*L.shape) < 0.06)
        out[spark, :3] = (235, 250, 255)
        # stalactites sous l'avant-bras et la main
        under = (arm | grow)
        lower = under & ~np.roll(under, -1, axis=0)  # bas de chaque colonne
        d, t = seg_dist(L.shape, arm_pts)
        lower &= (t > 0.4)
        ic, tip = icicles(L.shape, lower, n=5)
        ic &= ~M
        out[ic, :3] = (120, 205, 250); out[ic, 3] = 255
        tp = tip & ic
        out[tp, :3] = (220, 245, 255)
    return out

def ice_limb(a):
    out = a.copy(); M = a[..., 3] > 0
    L = lum(a); h, s, v = hsv(a)
    red = (((h < 14) | (h > 340)) & (s > 0.55) & (a[..., 0] > 60)) & M
    il = np.clip(L * 1.15 + 35 + RNG.randint(-18, 19, size=L.shape), 0, 255).astype(int)
    m = M & ~red
    out[m, :3] = ICE[il][m]
    spark = m & (RNG.rand(*L.shape) < 0.06); out[spark, :3] = (235, 250, 255)
    return out

def leg_limb(a):
    out = a.copy(); M = a[..., 3] > 0
    L = lum(a); h, s, v = hsv(a)
    red = (((h < 14) | (h > 340)) & (s > 0.55) & (a[..., 0] > 60)) & M
    m = M & ~red
    out[m, :3] = GREAVE[(L * 0.8).astype(int).clip(0, 255)][m]
    return out

# ---------------------------------------------------------------- arm points
def walk_points(fr, r, src_key, mirrored, W):
    """fr: lettre finale, r: rotation finale, src_key ex 'A2' (annotation), mirrored: source miroir"""
    ann = WALK[src_key]
    side = RIGHT_SIDE[r]
    if side in 'LR':
        k = side if not mirrored else ('R' if side == 'L' else 'L')
    else:
        k = side
    pts = ann[k]
    if mirrored: pts = [(W - 1 - x, y) for x, y in pts]
    return pts

def parse(s): return [tuple(int(v) for v in p.split(',')) for p in s.split()]

def main():
    src, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    idx = index([src, os.path.join(src, 'GORE'), os.path.join(src, 'Burns')])
    n = 0
    # ---- DIAB : marche, attaque, douleur, et DIBR X (soin)
    for fr in 'ABCDEFGHIJKLMNOPQYZ[]':
        for r in '12345678':
            p, mir = idx[('DIAB', fr, r)]
            a, g = load(p, mir)
            if fr in 'ABCDEF':
                base = os.path.basename(p)[4:6]   # pose dessinee dans le fichier (A-C)
                pts = walk_points(fr, r, base, mir, a.shape[1])
            else:
                key = SAME_AS.get(fr, fr)
                pts = parse(RIGHT[key][int(r) - 1])
                if key != fr:   # meme pose, autre fichier : on recale par le decalage
                    _, g2 = load(*idx[('DIAB', key, r)])
                    pts = [(x - g2[0] + g[0], y - g2[1] + g[1]) for x, y in pts]
            res = recolor(a, g, pts, red_is_glow=fr in FIRE_FRAMES)
            save(res, g, os.path.join(out, 'FRV1%s%s.png' % (fr, r))); n += 1
    for r in '12345678':
        a, g = load(*idx[('DIBR', 'X', r)])
        res = recolor(a, g, parse(RIGHT['X'][int(r) - 1]), red_is_glow=True)
        save(res, g, os.path.join(out, 'FRV2X%s.png' % r)); n += 1
    # ---- gore (une seule rotation)
    gore = sorted(set(k for k in idx if k[2] == '0'))
    for pre, fr, r in gore:
        if pre not in PREFIX: continue
        a, g = load(*idx[(pre, fr, r)])
        name = PREFIX[pre] + fr + '0'
        pts = GORE_RIGHT.get(pre + fr)
        if pre == 'DIAG' and fr in 'ABCDEFGHR':     # bras arrache = le bras de glace
            res = ice_limb(a)
        elif pre == 'DIAG':                         # jambe arrachee (I-Q)
            res = leg_limb(a)
        elif pre == 'PNTG':
            res = recolor(a, g, None, legs=False, keep_red=False, red_is_glow=True)
        else:
            res = recolor(a, g, parse(pts) if pts else None, legs=(pre in ('DIAB', 'VID2', 'VID3')))
        save(res, g, os.path.join(out, name + '.png')); n += 1
    print(n, 'sprites ecrits dans', out)

if __name__ == '__main__':
    main()
