# Sprites de mort / gore / saut de l'Ice Imp, a partir des sprites de l'imp de Brutal Doom.
# Pas d'equivalent gele pour ces sprites : la glace est "synthetique" (luminance de l'imp
# convertie en couleurs de glace prises sur le set BZSN), avec la meme repartition que
# le concept : bras et bas du corps geles, fondu sur le torse, tete intacte. Le sang
# rouge n'est jamais gele (Ice Imp = sang glace + sang rouge).
# Usage : python3 ice_imp_gore_sprites.py <sprites BD (TROT, TR97...)> <dossier TROO> <dossier BZSN avec grAb> <sortie>
import sys, os
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ice_imp_sprites as base
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ice_imp_eyes import fix_red_eyes
from ice_imp_sprites import grab, write_grab, dilate, erode, dist_from, ramp, blur, eyes_to_ice

# prefixe BD -> (prefixe Ice Imp, mode, yeux a recolorer). Modes : body (corps entier,
# repartition du concept), upper (moitie haute : bras geles, torse leger), limb (membre
# entierement gele), head (tete : a peine givree), lying (corps couche).
SETS = {
    'TROO': ('BZSN', 'body', False), 'TROT': ('BZST', 'body', True), 'TR97': ('BZS9', 'body', True),
    'TROH': ('BZSH', 'body', False), 'T6SW': ('BZSW', 'body', False), 'TR08': ('BZS8', 'body', True),
    'TR09': ('BZSL', 'body', True), 'HND4': ('BZHA', 'limb', False), 'LEG4': ('BZLG', 'limb', False),
    'XHE4': ('BZHD', 'head', False), 'TROS': ('BZSS', 'body', True), 'TRO1': ('BZS1', 'body', False),
    'TROA': ('BZSA', 'body', True), 'IZD4': ('BZD4', 'body', False), 'TR06': ('BZS6', 'body', False),
    'TROD': ('BZSD', 'body', True), 'TROG': ('BZSG', 'upper', False), 'TRO3': ('BZS3', 'body', False),
    'IMPC': ('BZSC', 'body', False), 'TRO4': ('BZS4', 'body', False), 'IZD1': ('BZD1', 'body', False),
    'IZD2': ('BZD2', 'body', False), 'IZD3': ('BZD3', 'body', False), 'BR94': ('BZBR', 'lying', False),
    'TRO2': ('BZS2', 'body', False), 'ZL3E': ('BZZL', 'body', True), 'IUSA': ('BZUS', 'body', True),
    'ID11': ('BZ11', 'body', False), 'ID17': ('BZ17', 'body', False), 'IPFP': ('BZFP', 'body', False),
}
UPPER = {'HND4' + c for c in 'IJKLMNOPQ'}   # moitie haute de l'imp qui vole
LYING = {'T6SWG0', 'TR08E0', 'TR08G0', 'TR09E0', 'TR97E0', 'TROHE0', 'TROOY0'}
NOT_LYING = {'IZD4K0', 'IZD4L0', 'IZD4M0'}  # assis jambes ecartees : la tete resterait gelee
NO_EYES = {'TR97B0', 'TR97C0', 'TR97D0'}  # gore sur le haut du corps
FIRE = {'TRO1'}  # boule de feu dans les mains -> glace

BROWN = None  # couleur moyenne de la peau de l'imp par luminance (sprites TROO)
def build_brown(tfiles):
    global BROWN
    px = np.concatenate([np.array(Image.open(f).convert('RGBA')).reshape(-1, 4) for f in tfiles])
    px = px[px[:, 3] > 0][:, :3].astype(float)
    r, g, b = px.T
    px = px[(r > 30) & (r >= g) & (g >= b) & (r < 1.9*g + 10)]
    L = px.mean(1); cols = np.zeros((256, 3)); idx = np.arange(256)
    for v in range(256):
        sel = np.abs(L - v) < 6
        cols[v] = px[sel].mean(0) if sel.sum() > 5 else np.nan
    for c in range(3):
        ok = ~np.isnan(cols[:, c]); cols[:, c] = np.interp(idx, idx[ok], cols[ok, c])
    BROWN = cols

def fire_to_ice(T, rot='1'):
    """Boule de feu dans les mains -> petite lueur cyan. Le halo (pixels translucides)
    est retire, la peau eclairee en orange redevient brune, le coeur devient cyan."""
    a = T[..., 3] > 0
    T[..., 3][T[..., 3] < 250] = 0
    a = T[..., 3] > 0
    r, g, b = T[..., 0].copy(), T[..., 1].copy(), T[..., 2].copy()
    L = np.maximum(np.maximum(r, g), b)
    core = a & (L >= 215) & (g > 110) & (r > 1.1*b + 30)
    grey = a & (np.abs(r - g) < 18) & (np.abs(g - b) < 18)        # piques
    ys = np.nonzero(a.any(1))[0]; top = ys[0] + int(0.25*(ys[-1] - ys[0]))
    mouth = a & (r > 100) & (g < 0.3*r) & (np.arange(T.shape[0])[:, None] <= top) & (rot not in '456')
    skin = a & ~core & ~grey & ~mouth
    lum = np.clip(T[..., :3].mean(-1) * 0.9, 0, 255).astype(int)
    T[..., :3][skin] = BROWN[lum[skin]]
    T[..., 0][core] = L[core]*0.55; T[..., 1][core] = L[core]*0.95; T[..., 2][core] = L[core]
    return core

def blood_mask(T):
    """Sang et chairs (rouge pur ou rose, sans la dominante jaune de la peau brune),
    y compris le sang sombre des flaques : jamais gele."""
    r, g, b = T[..., 0], T[..., 1], T[..., 2]
    return (T[..., 3] > 0) & (r >= 20) & (g < 0.62*r) & ((g - b) < 0.18*r)

def count3(m):
    n = np.zeros(m.shape, int)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            n += base.shift(m, dx, dy)
    return n

def non_imp_mask(T):
    """Ce qui n'est pas l'imp : marine des fatalites (armure verte, casque, peau, bottes),
    os et piques gris. La peau de l'imp est nettement plus rouge que verte (r > 1.25 g)."""
    a = T[..., 3] > 0; r, g, b = T[..., 0], T[..., 1], T[..., 2]
    L = np.maximum(np.maximum(r, g), b)
    green = a & (g > r + 8)
    dull = a & (L > 40) & ((r < 1.25*g) | ((r < 1.4*g) & (g < 1.45*b)))   # + peau rose du marine
    dull &= count3(dull | green) >= 5     # zones pleines seulement (pas les reflets isoles de l'imp)
    return green | dull

def ice_alpha(ta, mode, lying):
    H, W = ta.shape
    if mode == 'limb': return ta.astype(float)
    if mode == 'head': return ta * 0.12
    if mode == 'upper':
        core = dilate(erode(ta))
        limb = np.clip((dist_from(core, ta) - 0.5) / 2.5, 0, 1)
        return blur(np.maximum(limb, 0.3)) * ta
    if lying:  # corps couche : membres fins geles, le reste garde la peau (legerement givre)
        core = dilate(erode(ta))
        limb = np.clip((dist_from(core, ta) - 0.5) / 2.5, 0, 1)
        return blur(np.maximum(limb, 0.2)) * ta
    ys = np.nonzero(ta.any(1))[0]; top, h = ys[0], ys[-1] - ys[0]
    yn = (np.arange(H)[:, None] - top) / h * np.ones((1, W))
    core = dilate(erode(ta))
    limb = np.clip((dist_from(core, ta) - 0.5) / 2.5, 0, 1) * ramp(yn, [(0.30, 0), (0.40, 1)])
    head = ta & (yn > 0.04) & (yn < 0.16)
    hc = np.nonzero(head.any(0))[0]
    if len(hc):
        hw = 0.5 * (hc[-1] - hc[0] + 1) * 1.1
        cx = np.nonzero(ta & (yn > 0.30) & (yn < 0.60))[1].mean()
        lat = np.clip((np.abs(np.arange(W)[None, :] - cx) - hw) / 2.5, 0, 1) * ramp(yn, [(0.28, 0), (0.38, 1)])
        limb = np.maximum(limb, lat)
    vert = ramp(yn, [(0.28, 0), (0.40, 0.15), (0.52, 0.30), (0.62, 0.6), (0.70, 1.0)])
    return blur(np.maximum(limb, vert)) * ta

def make(src, out, newname, mode, eyes):
    T = np.array(Image.open(src).convert('RGBA')).astype(float)
    name = os.path.basename(src)[:-4]
    ta = T[..., 3] > 0
    non = non_imp_mask(T)
    body = ta & ~non                      # silhouette de l'imp seul (sans le marine)
    ys, xs = np.nonzero(body if body.sum() > 20 else ta)
    lying = name in LYING or mode == 'lying' or (mode == 'body' and (xs.max()-xs.min()) > 1.35*(ys.max()-ys.min()))
    lying = lying and name not in NOT_LYING
    if name[:5] in UPPER: mode = 'upper'
    if eyes and name not in NO_EYES and not lying:
        eyes_to_ice(T, name[5])
    keep = fire_to_ice(T, name[5]) if name[:4] in FIRE else np.zeros_like(ta)
    ta = T[..., 3] > 0; body &= ta
    if not lying:
        fix_red_eyes(T)  # yeux rouges restants (petits points rouge vif entoures de peau)
    a = ice_alpha(body if body.sum() > 20 else ta, mode, lying)
    a[blood_mask(T) | keep | non] = 0
    ice = base.desaturate(base.synth_ice(T[..., :3]))
    O = T.copy()
    O[..., :3][ta] = T[..., :3][ta]*(1-a[ta, None]) + ice[ta]*a[ta, None]
    p = os.path.join(out, newname + '.png')
    Image.fromarray(np.clip(O, 0, 255).astype(np.uint8)).save(p)
    g = grab(src)
    if g: write_grab(p, *g)
    else: print('pas de grAb :', src)

if __name__ == '__main__':
    sdir, tdir, bdir, out = sys.argv[1:5]; os.makedirs(out, exist_ok=True)
    bf = [os.path.join(bdir, f) for f in os.listdir(bdir) if f.startswith('BZSN')]
    tf = [os.path.join(tdir, base.troo_for(os.path.basename(f)[:-4]) + '.png') for f in bf]
    base.build_ramp(tf, bf)
    build_brown(tf)
    for f in sorted(os.listdir(sdir)):
        pre = f[:4]
        if pre not in SETS or not f.endswith('.png'): continue
        new, mode, eyes = SETS[pre]
        newname = new + f[4:-4]
        make(os.path.join(sdir, f), out, newname, mode, eyes)
        print(f[:-4], '->', newname)
    # mort "classique" (TROO I-M) : meme traitement que le gore (sang rouge garde, corps
    # couche avec la peau), remplace la version tiree du set gele (flaque de glace)
    for fr in 'IJKLM':
        make(os.path.join(tdir, f'TROO{fr}0.png'), out, f'BZSN{fr}0', 'body', False)
        print(f'TROO{fr}0 -> BZSN{fr}0')
    # IMPC E n'existe pas dans Brutal Doom : copie de la jambe arrachee BZSL D0
    import shutil
    shutil.copy(os.path.join(out, 'BZSLD0.png'), os.path.join(out, 'BZSCE0.png'))
