# Genere les sprites de l'Ice Imp (BZSN) a la maniere du concept de Valentin (1CMPA1) :
# l'imp normal (TROO) garde sa tete et son torse, les bras et le bas du corps sont pris
# dans la glace (sprites BZSN de l'imp gele), avec un fondu de glace sur le torse et les
# yeux passes du rouge au bleu glace.
# Usage : python3 ice_imp_sprites.py <dossier TROO> <dossier BZSN d'origine (avec grAb)> <dossier de sortie>
# Le chunk grAb (decalage du sprite) est recalcule et ecrit dans chaque PNG genere.
import sys, os, struct, zlib
import numpy as np
from PIL import Image, ImageFile
ImageFile.LOAD_TRUNCATED_IMAGES = True  # certains PNG SLADE ont un CRC grAb faux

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

# fichier TROO a utiliser pour chaque sprite BZSN (le set TROO de Brutal Doom croise
# ses miroirs : TROOA2C8 contient la pose A2, etc.)
def troo_for(name):
    f, r = name[4], name[5]
    if r in '05' or r == '1': return f'TROO{f}{r}'
    pair = {'A': 'C', 'B': 'D', 'C': 'A', 'D': 'B'}
    if f in pair: return f'TROO{f}{r}{pair[f]}{10-int(r)}'
    return f'TROO{f}{r}'

def shift(m, dx, dy):
    o = np.zeros_like(m); H, W = m.shape
    o[max(0,dy):H+min(0,dy), max(0,dx):W+min(0,dx)] = m[max(0,-dy):H+min(0,-dy), max(0,-dx):W+min(0,-dx)]
    return o

DISK = [(dx, dy) for dx in range(-10, 11) for dy in range(-10, 11) if dx*dx + dy*dy <= 10]
def erode(m):
    o = m.copy()
    for dx, dy in DISK: o &= shift(m, dx, dy)
    return o
def dilate(m):
    o = m.copy()
    for dx, dy in DISK: o |= shift(m, dx, dy)
    return o
def dist_from(core, inside, n=8):
    d = np.full(core.shape, float(n)); d[core] = 0; cur = core.copy()
    for k in range(1, n):
        nxt = cur.copy()
        for dx, dy in [(1,0),(-1,0),(0,1),(0,-1)]: nxt |= shift(cur, dx, dy)
        nxt &= inside; d[nxt & ~cur] = k; cur = nxt
    return d

def ramp(x, pts):
    xs, ys = zip(*pts); return np.interp(x, xs, ys)

def blur(a):
    k = np.array([1, 2, 1], float) / 4; p = np.pad(a, 1, mode='edge')
    p = (p[:, :-2]*k[0] + p[:, 1:-1]*k[1] + p[:, 2:]*k[2])
    return p[:-2]*k[0] + p[1:-1]*k[1] + p[2:]*k[2]

def eyes_to_ice(T, rot):
    if rot in '45': return  # vu de dos
    a = T[..., 3] > 0; r, g, b = T[..., 0], T[..., 1], T[..., 2]
    red = a & (r > 60) & (g < r*0.35) & (b < r*0.35)
    ys = np.nonzero(a.any(1))[0]; top, h = ys[0], ys[-1] - ys[0]
    red[int(top + h*0.22):] = False
    if not red.any(): return
    y0 = np.nonzero(red.any(1))[0][0]; red[y0+2:] = False
    R = r[red].copy(); G = g[red].copy()
    T[..., 0][red] = G; T[..., 1][red] = (R*0.75).astype(int); T[..., 2][red] = R

# glace "synthetique" : la luminance du TROO est convertie en couleur de glace prise
# sur l'ensemble des sprites BZSN (appariement d'histogrammes), pour les zones que la
# sprite gelee ne couvre pas (poses un peu differentes entre les deux sets)
RAMP = None
def build_ramp(tfiles, bfiles):
    global RAMP
    def px(fs):
        a = np.concatenate([np.array(Image.open(f).convert('RGBA')).reshape(-1, 4) for f in fs])
        return a[a[:, 3] > 0][:, :3].astype(float)
    tp, bp = px(tfiles), px(bfiles)
    tl, bl = tp.mean(1), bp.mean(1)
    q = np.linspace(0, 1, 101)
    tq, bq = np.quantile(tl, q), np.quantile(bl, q**1.4)  # un peu plus sombre : glace plus bleue
    cols = np.zeros((256, 3))
    for L in range(256):
        sel = np.abs(bl - L) < 6
        cols[L] = bp[sel].mean(0) if sel.sum() > 5 else np.nan
    idx = np.arange(256)
    for c in range(3):
        ok = ~np.isnan(cols[:, c]); cols[:, c] = np.interp(idx, idx[ok], cols[ok, c])
    RAMP = (tq, bq, cols)
# glace un peu moins saturee (Valentin, dec. 2026) : melange vers un gris froid
DESAT = 0.45
def desaturate(rgb, k=None):
    k = DESAT if k is None else k
    g = rgb.mean(-1, keepdims=True) * np.array([0.95, 1.0, 1.07])
    return np.clip(rgb*(1-k) + g*k, 0, 255)

def synth_ice(rgb):
    tq, bq, cols = RAMP
    L = np.interp(rgb.mean(-1), tq, bq)
    return cols[np.clip(L, 0, 255).astype(int)]

def make(tpath, bpath, out, name):
    T = np.array(Image.open(tpath).convert('RGBA')).astype(float)
    B = np.array(Image.open(bpath).convert('RGBA')).astype(float)
    tg, bg = grab(tpath), grab(bpath)
    eyes_to_ice(T, name[5])
    # canevas commun, BZSN place par ses decalages puis recale (+-3 px) sur la silhouette
    best = None
    for ddx in range(-10, 11):
        for ddy in range(-10, 11):
            dx, dy = tg[0]-bg[0]+ddx, tg[1]-bg[1]+ddy
            x0, y0 = min(0, dx), min(0, dy)
            W = max(T.shape[1], dx+B.shape[1]) - x0; H = max(T.shape[0], dy+B.shape[0]) - y0
            ta = np.zeros((H, W), bool); ba = np.zeros((H, W), bool)
            ta[-y0:-y0+T.shape[0], -x0:-x0+T.shape[1]] = T[..., 3] > 0
            ba[dy-y0:dy-y0+B.shape[0], dx-x0:dx-x0+B.shape[1]] = B[..., 3] > 0
            iou = (ta & ba).sum() / (ta | ba).sum() - 0.004*(abs(ddx)+abs(ddy))
            if best is None or iou > best[0]: best = (iou, dx, dy, x0, y0, W, H)
    iou, dx, dy, x0, y0, W, H = best
    Tc = np.zeros((H, W, 4)); Tc[-y0:-y0+T.shape[0], -x0:-x0+T.shape[1]] = T
    Bc = np.zeros((H, W, 4)); Bc[dy-y0:dy-y0+B.shape[0], dx-x0:dx-x0+B.shape[1]] = B
    ta, ba = Tc[..., 3] > 0, Bc[..., 3] > 0
    if iou < 0.6:  # pose trop differente : glace synthetique seulement
        ba = np.zeros_like(ba)
    # pas de glace detachee du corps : seulement a 2 px max de l'imp
    near = ta.copy()
    for _ in range(2):
        near = near | shift(near, 1, 0) | shift(near, -1, 0) | shift(near, 0, 1) | shift(near, 0, -1)
    for k in range(1, 7):  # les stalactites pendent sous les bras
        near |= shift(ta, 0, k)
    ba &= near
    ice = desaturate(np.where(ba[..., None], Bc[..., :3], synth_ice(Tc[..., :3])))
    S = ta | ba
    ys = np.nonzero(ta.any(1))[0]; top, h = ys[0], ys[-1] - ys[0]
    yn = (np.arange(H)[:, None] - top) / h * np.ones((1, W))
    # bras / membres fins : ce qui reste hors du "noyau" (tete + torse) apres ouverture
    core = dilate(erode(S))
    limb = np.clip((dist_from(core, S) - 0.5) / 2.5, 0, 1) * ramp(yn, [(0.30, 0), (0.40, 1)])
    # bras : ce qui depasse sur les cotes de la largeur du torse (estimee par la tete)
    head = ta & (yn > 0.04) & (yn < 0.16)
    hcols = np.nonzero(head.any(0))[0]; hw = 0.5 * (hcols[-1] - hcols[0] + 1) * 1.1
    zone = ta & (yn > 0.30) & (yn < 0.60)
    cx = np.nonzero(zone)[1].mean()
    lat = np.clip((np.abs(np.arange(W)[None, :] - cx) - hw) / 2.5, 0, 1) * ramp(yn, [(0.28, 0), (0.38, 1)])
    limb = np.maximum(limb, lat)
    vert = ramp(yn, [(0.28, 0), (0.40, 0.15), (0.52, 0.30), (0.62, 0.6), (0.70, 1.0)])
    a = blur(np.maximum(limb, vert)) * S
    a = np.where(ba & ~ta, (a >= 0.5).astype(float), a)  # glace qui depasse : nette
    O = Tc.copy()
    O[..., :3][ta] = Tc[..., :3][ta]*(1-a[ta, None]) + ice[ta]*a[ta, None]
    only_b = ba & ~ta & (a >= 0.5)
    O[only_b] = Bc[only_b]
    O[..., :3][only_b] = ice[only_b]
    O[..., 3] = np.where(ta | only_b, 255, 0)
    # recadrer
    yy, xx = np.nonzero(O[..., 3])
    cx0, cy0 = xx.min(), yy.min()
    O = O[cy0:yy.max()+1, cx0:xx.max()+1]
    p = os.path.join(out, name + '.png')
    Image.fromarray(np.clip(O, 0, 255).astype(np.uint8)).save(p)
    write_grab(p, tg[0] - x0 - cx0, tg[1] - y0 - cy0)
    return iou, (dx - (tg[0]-bg[0]), dy - (tg[1]-bg[1]))

if __name__ == '__main__':
    tdir, bdir, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
    bf = [os.path.join(bdir, f) for f in os.listdir(bdir) if f.startswith('BZSN')]
    build_ramp([os.path.join(tdir, troo_for(os.path.basename(f)[:-4]) + '.png') for f in bf], bf)
    for f in sorted(os.listdir(bdir)):
        if not f.startswith('BZSN') or not f.endswith('.png'): continue
        name = f[:-4]; t = os.path.join(tdir, troo_for(name) + '.png')
        if not os.path.exists(t): print('pas de TROO pour', name, t); continue
        iou, d = make(t, os.path.join(bdir, f), out, name)
        print(name, '<-', troo_for(name), 'iou %.2f' % iou, 'recalage', d)
