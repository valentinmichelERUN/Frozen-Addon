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
NO_EYES = {'TR97B0', 'TR97C0', 'TR97D0'}  # gore sur le haut du corps
FIRE = {'TRO1'}  # boule de feu dans les mains -> glace

def fire_to_ice(T):
    r, g, b = T[..., 0].copy(), T[..., 1].copy(), T[..., 2].copy()
    m = (T[..., 3] > 0) & (r > 120) & (r > 1.25*np.maximum(g, b) + 20)
    T[..., 0][m] = b[m]*0.7; T[..., 2][m] = r[m]
    return m

def blood_mask(T):
    r, g, b = T[..., 0], T[..., 1], T[..., 2]
    blood = (T[..., 3] > 0) & (r > 70) & (r > 2.0*g) & (r > 2.0*b)
    green = (T[..., 3] > 0) & (g > r + 8)   # armure du marine (fatalites)
    return blood | green

def ice_alpha(ta, mode, lying):
    H, W = ta.shape
    if mode == 'limb': return ta.astype(float)
    if mode == 'head': return ta * 0.12
    if mode == 'upper':
        core = dilate(erode(ta))
        limb = np.clip((dist_from(core, ta) - 0.5) / 2.5, 0, 1)
        return blur(np.maximum(limb, 0.3)) * ta
    if lying:  # corps couche : membres geles, le reste a moitie
        core = dilate(erode(ta))
        limb = np.clip((dist_from(core, ta) - 0.5) / 2.5, 0, 1)
        return blur(np.maximum(limb, 0.75)) * ta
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
    ys, xs = np.nonzero(ta)
    lying = name in LYING or mode == 'lying' or (mode == 'body' and (xs.max()-xs.min()) > 1.35*(ys.max()-ys.min()))
    if name[:5] in UPPER: mode = 'upper'
    if eyes and name not in NO_EYES and not lying:
        eyes_to_ice(T, name[5])
    keep = fire_to_ice(T) if name[:4] in FIRE else np.zeros_like(ta)
    a = ice_alpha(ta, mode, lying)
    a[blood_mask(T) | keep] = 0
    ice = base.synth_ice(T[..., :3])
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
    base.build_ramp([os.path.join(tdir, base.troo_for(os.path.basename(f)[:-4]) + '.png') for f in bf], bf)
    for f in sorted(os.listdir(sdir)):
        pre = f[:4]
        if pre not in SETS or not f.endswith('.png'): continue
        new, mode, eyes = SETS[pre]
        newname = new + f[4:-4]
        make(os.path.join(sdir, f), out, newname, mode, eyes)
        print(f[:-4], '->', newname)
