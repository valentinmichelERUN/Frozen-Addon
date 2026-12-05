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
# Usage : python3 frost_vile_sprites.py <dossier sprites/Monsters/Archvile de BD> <dossier de sortie> [dossier brightmaps]
# Avec le 3e argument : brightmaps (yeux cyan + lueur des poses d'attaque) et bloc GLDEFS_frostvile.txt.
# Poses d'attaque : jambes placees depuis l'entrejambe (cuisses brunes, jambieres sombres, genouilleres,
# comme XNIGE1), sans la lumiere du feu. Yeux : docs/tools/frost_vile_eyes.py.
# Le chunk grAb (decalage) est recalcule et ecrit dans chaque PNG.
import sys, os, struct, zlib, glob, colorsys
import numpy as np
from PIL import Image, ImageFile
from scipy import ndimage as ndi
ImageFile.LOAD_TRUNCATED_IMAGES = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frost_vile_arms import WALK, RIGHT, SAME_AS, GORE_RIGHT
from frost_vile_eyes import EYES, WALK_EYES, WALK_HEADBOX, EYES_SAME_AS

PREFIX = {'DIAB': 'FRV1', 'DIBR': 'FRV2', 'VID2': 'FRV3', 'VID3': 'FRV4',
          'VILP': 'FRV5', 'DIAG': 'FRV6', 'XVIP': 'FRV7', 'PNTG': 'FRVP'}
RIGHT_SIDE = {'1': 'L', '2': 'L', '8': 'L', '4': 'R', '5': 'R', '6': 'R', '3': 'F', '7': 'N'}
RNG = np.random.RandomState(1234)
FIRE_FRAMES = 'GHIJKLMNOPYZ[]'
NO_LEG_BOX = {'P4': (22, 88, 37, 98),    # pyramide du sort qui touche le pied arriere
              'O8': (92, 56, 127, 98)}   # boule de feu qui coule jusqu'au sol devant le pied   # poses eclairees par le feu : le rouge y est du feu, pas du sang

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

EYE_HI = (150, 255, 255); EYE_LO = (30, 200, 245)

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
    width = 3.1 + 2.1 * t                      # plus epais vers la main
    arm = M & (((d <= width) & (t > 0.12)) | (dh <= 7.0))
    # epaississement : la glace deborde du bras (pas de l'epaule)
    grow = ~M & (((d <= width + 2.2) & (t > 0.3)) | (dh <= 8.5))
    grow &= ndi.binary_dilation(arm, iterations=3)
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
def runs_of(row):
    xs = np.nonzero(row)[0]
    if len(xs) == 0: return []
    out = [[xs[0], xs[0]]]
    for x in xs[1:]:
        if x <= out[-1][1] + 1: out[-1][1] = x
        else: out.append([x, x])
    return out

def leg_track(M, seed_y, hip):
    """pixels des jambes : segments de la ligne seed_y suivis vers le bas par recouvrement,
    et colonnes de ces segments vers le haut jusqu'a la hanche (exclut boule de feu, pyramides)"""
    keep = np.zeros(M.shape, bool)
    cur = runs_of(M[seed_y])
    if not cur: return keep
    span0, span1 = min(r[0] for r in cur) - 3, max(r[1] for r in cur) + 3
    for y in range(max(0, int(hip)), seed_y):
        keep[y, max(0, span0):span1 + 1] = True
    for y in range(seed_y, M.shape[0]):
        if y > seed_y:
            nxt = [r for r in runs_of(M[y]) if any(r[0] <= c[1] + 1 and r[1] >= c[0] - 1 for c in cur)]
            cur = nxt
        if not cur: break
        for r in cur: keep[y, r[0]:r[1] + 1] = True
    return keep

def leg_component(M, hip):
    """sous la hanche, les jambes sont les pieces (8-connexes) qui touchent la hanche : la boule
    de feu basse et les pyramides du sort, posees au sol, sont des pieces separees"""
    low = M.copy(); h = int(hip); low[:h + 1] = False
    lab, n = ndi.label(low, structure=np.ones((3, 3)))
    if n == 0: return low
    ids = set(lab[h + 1][lab[h + 1] > 0].tolist()) if h + 1 < M.shape[0] else set()
    if not ids:
        sizes = ndi.sum(low, lab, range(1, n + 1)); ids = {1 + int(np.argmax(sizes))}
    return np.isin(lab, list(ids))

def crotch(M, top, bottom):
    """ligne de l'entrejambe : en remontant depuis les genoux, derniere ligne ou les deux jambes
    sont encore separees (deux segments distincts autour du centre du bassin)"""
    y = bottom - 14
    def runs(row):
        xs = np.nonzero(row)[0]
        if len(xs) == 0: return []
        out = [[xs[0], xs[0]]]
        for x in xs[1:]:
            if x <= out[-1][1] + 2: out[-1][1] = x
            else: out.append([x, x])
        return [r for r in out if r[1] - r[0] >= 1]
    if len(runs(M[y])) < 2: return None
    while y > top + (bottom - top) * 0.35 and len(runs(M[y - 1])) >= 2:
        y -= 1
    return y
def recolor(a, g, arm_pts=None, legs=True, keep_red=True, red_is_glow=False, leg_mode='fixed',
            no_leg_box=None, eyes=None, bm=None):
    out = a.copy()
    M = a[..., 3] > 0
    if not M.any(): return out
    L = lum(a); h, s, v = hsv(a)
    red = (((h < 14) | (h > 340)) & (s > 0.55) & (a[..., 0] > 60)) & M
    if red_is_glow: glow_red, red = red, np.zeros_like(red)
    else: glow_red = np.zeros_like(red)
    lit = np.clip((s - 0.35) / 0.35, 0, 1) * ((h > 28) & (h < 68)) * np.clip((v - 0.45) / 0.3, 0, 1)
    if red_is_glow:
        # pieces detachees du corps (pyramides de flamme au sol) : entierement en lueur
        lab, nl = ndi.label(M, structure=np.ones((3, 3)))
        if nl > 1:
            sizes = ndi.sum(M, lab, range(1, nl + 1))
            detached = M & (lab != 1 + int(np.argmax(sizes)))
            lit = np.where(detached, 1.0, lit)
            if no_leg_box is not None:
                x0, y0, x1, y1 = no_leg_box
                box = np.zeros_like(M); box[y0:y1 + 1, x0:x1 + 1] = True
                lit = np.where(box & M & (s > 0.5), 1.0, lit)
    bl = body_lum(L).astype(int).clip(0, 255)
    col = BODY[bl]
    # jambes
    legm = np.zeros(M.shape, bool)
    if legs:
        ys = np.nonzero(M)[0]; bottom = ys.max(); top = ys.min()
        if bottom - top > 50:
            yy = np.arange(a.shape[0])[:, None] * np.ones((1, a.shape[1]))
            lab8, nl8 = ndi.label(M, structure=np.ones((3, 3)))
            body = lab8 == 1 + int(np.argmax(ndi.sum(M, lab8, range(1, nl8 + 1))))
            cr = crotch(body, top, bottom) if leg_mode == 'crotch' else None
            if cr is not None:
                # poses d'attaque : zones placees depuis l'entrejambe (jambes ecartees, comme XNIGE1)
                hip = cr - 3; knee = cr + int((bottom - cr) * 0.5); ankle = bottom - 4
            else:
                hip, knee, ankle = bottom - 33, bottom - 18, bottom - 4
            thigh = (yy > hip) & (yy <= knee); shin = (yy > knee) & (yy <= ankle); foot = yy > ankle
            pad = (yy > knee - 1) & (yy <= knee + 2)
            legm = (thigh | shin | foot) & body & leg_component(body, hip)
            # au-dela des pieds (boule de feu tenue en bas) : pas de jambe
            fx = np.nonzero(legm[bottom - 9:bottom + 1].any(0))[0]
            if leg_mode == 'crotch' and len(fx):
                xx = np.arange(a.shape[1])[None, :] * np.ones((a.shape[0], 1))
                legm &= (xx >= fx.min() - 3) & (xx <= fx.max() + 3)
            # pyramide de flamme collee a un pied (boite x0, y0, x1, y1 en coordonnees du sprite)
            if no_leg_box is not None:
                x0, y0, x1, y1 = no_leg_box
                legm[y0:y1 + 1, x0:x1 + 1] = False
            thigh &= legm; shin &= legm; foot &= legm; pad &= legm
            # la lumiere du feu n'eclaire plus les jambes : on la retire avant de peindre
            Lg = L * (1 - 0.45 * lit)
            Ll = (Lg * 0.85).astype(int).clip(0, 255)
            col = np.where((thigh | foot)[..., None], LEGSKIN[Ll], col)
            col = np.where(shin[..., None], GREAVE[(Lg * 0.8).astype(int).clip(0, 255)], col)
            # genouilleres plus claires (jambieres de chevalier)
            col = np.where((pad & shin)[..., None] | (pad & (yy > knee))[..., None],
                           GREAVE[(Lg * 0.8 + 45).astype(int).clip(0, 255)], col)
            lit = np.where(legm, 0, lit)
            glow_red = glow_red & ~legm
    if bm is not None and red_is_glow:      # brightmap : lueur glacee (ancienne lumiere du feu)
        bm[...] = np.maximum(bm, (np.clip(lit * 1.3, 0, 1) * 255 * M).astype(int))
        bm[glow_red] = 255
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
    # yeux cyan (2x2 : ligne du haut plus claire)
    for x, y in (eyes or []):
        for dx, dy, c in ((0, 0, EYE_HI), (1, 0, EYE_HI), (0, 1, EYE_LO), (1, 1, EYE_LO)):
            X, Y = x + dx, y + dy
            if 0 <= Y < a.shape[0] and 0 <= X < a.shape[1] and a[Y, X, 3] > 0:
                out[Y, X, :3] = c
                if bm is not None: bm[Y, X] = 255 if dy == 0 else 200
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

BM_NAME = {'[': 'W', ']': 'X'}   # noms de lump sans crochets

def save_bm(bm, a, path):
    g = np.clip(bm, 0, 255).astype(np.uint8)
    Image.fromarray(np.stack([g, g, g, np.full_like(g, 255)], -1), 'RGBA').convert('RGB').save(path, optimize=True)

def template_eyes(idx, fr, r, a):
    """marche : la tete de la pose A (meme angle) est cherchee dans le sprite, yeux recopies"""
    rr = {'1': '1', '2': '2', '3': '3', '7': '3', '8': '2'}.get(r)
    if rr is None: return None
    ta, _ = load(*idx[('DIAB', 'A', rr)])
    x0, y0, x1, y1 = WALK_HEADBOX[rr]
    t = ta[y0:y1, x0:x1]
    e = [(x - x0, y - y0) for x, y in WALK_EYES[rr]]
    if r in '78':
        t = t[:, ::-1]; e = [(t.shape[1] - 2 - x, y) for x, y in e]
    h, w = t.shape[:2]
    tal = (t[..., 3] > 0).astype(float); tl = lum(t) / 255.
    M = a[..., 3] > 0; ys = np.nonzero(M)[0]; top, bot = ys.min(), ys.max()
    al = M.astype(float); L = lum(a) / 255.
    best = (1e9, 0, 0)
    for y in range(max(0, top - 2), min(a.shape[0] - h, top + int((bot - top) * 0.55))):
        for x in range(0, a.shape[1] - w):
            pa = al[y:y+h, x:x+w]; m = tal * pa
            if m.sum() < tal.sum() * 0.6: continue
            d1 = L[y:y+h, x:x+w][m > 0]; d2 = tl[m > 0]
            d1 = (d1 - d1.mean()) / (d1.std() + 1e-3); d2 = (d2 - d2.mean()) / (d2.std() + 1e-3)
            sc = ((d1 - d2) ** 2).mean() + 3 * np.abs(pa - tal).mean()
            if sc < best[0]: best = (sc, x, y)
    return [(best[1] + x, best[2] + y) for x, y in e]

def find_eyes(idx, fr, r, a, g):
    if fr in 'ABCDEF': return template_eyes(idx, fr, r, a)
    key = EYES_SAME_AS.get(fr, fr)
    pts = EYES.get(key + r)
    if not pts: return None
    if key != fr:   # meme pose, autre fichier : on recale par le decalage
        _, g2 = load(*idx[('DIAB', key, r)])
        pts = [(x - g2[0] + g[0], y - g2[1] + g[1]) for x, y in pts]
    return pts

def parse(s): return [tuple(int(v) for v in p.split(',')) for p in s.split()]

def main():
    src, out = sys.argv[1], sys.argv[2]
    bmout = sys.argv[3] if len(sys.argv) > 3 else None
    os.makedirs(out, exist_ok=True)
    if bmout: os.makedirs(bmout, exist_ok=True)
    bms = []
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
            eyes = find_eyes(idx, fr, r, a, g)
            bm = np.zeros(a.shape[:2], int)
            res = recolor(a, g, pts, red_is_glow=fr in FIRE_FRAMES,
                          leg_mode='crotch' if fr in FIRE_FRAMES + 'Q' else 'fixed',
                          no_leg_box=NO_LEG_BOX.get(fr + r), eyes=eyes, bm=bm)
            save(res, g, os.path.join(out, 'FRV1%s%s.png' % (fr, r))); n += 1
            if bm.any() and bmout:
                save_bm(bm, a, os.path.join(bmout, 'BFV%s%s.png' % (BM_NAME.get(fr, fr), r)))
                bms.append(('FRV1%s%s' % (fr, r), 'BFV%s%s' % (BM_NAME.get(fr, fr), r)))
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
    if bmout:
        # bloc GLDEFS a coller (DisableFullBright : les poses BRIGHT n'eclairent que la lueur et les yeux)
        with open(os.path.join(bmout, 'GLDEFS_frostvile.txt'), 'w') as f:
            for spr, bmn in bms:
                f.write('BrightMap Sprite "%s"\n{\n    Map "Brightmaps/FrostVile/%s.png"\n\tDisableFullBright\n}\n' % (spr, bmn))
        print(len(bms), 'brightmaps dans', bmout)

if __name__ == '__main__':
    main()
