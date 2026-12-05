# Lueur de la main pendant la rafale de glace de l'Ice Imp : a partir de la pose tenue
# BZSN G, 3 intensites discretes d'une lueur cyan sur la main qui tire seulement
# -> BZS1 F (faible), G (moyenne), H (forte). Le grAb est conserve.
# Usage : python3 ice_imp_glow_frames.py <dossier des sprites Ice Imp>
import sys, os
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ice_imp_sprites import grab, write_grab

# centre de la main qui tire (x, y) dans chaque fichier BZSN G, rayon de la lueur
HANDS = {'1': (3, 25), '2G8': (4, 18), '3G7': (3, 16), '4G6': (4, 18), '5': (4, 25)}
RADIUS = 5.0
CYAN = np.array([120, 235, 255], float)
LEVELS = {'F': 0.22, 'G': 0.38, 'H': 0.55}   # force du melange vers le cyan au centre

def glow(T, cx, cy, k):
    H, W = T.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]
    fall = np.clip(1 - np.hypot(xx - cx, yy - cy) / RADIUS, 0, 1) ** 1.5
    a = T[..., 3] > 0
    out = T.copy()
    w = (fall * k)[..., None]
    out[..., :3] = np.where(a[..., None], T[..., :3] * (1 - w) + CYAN * w, T[..., :3])
    # halo tres leger autour de la main (pixels transparents proches)
    halo = (~a) & (fall > 0.35)
    out[..., :3][halo] = CYAN
    out[..., 3][halo] = np.clip(fall[halo] * k * 160, 0, 255)
    return out

if __name__ == '__main__':
    d = sys.argv[1]
    for rot, (cx, cy) in HANDS.items():
        src = os.path.join(d, f'BZSNG{rot}.png')
        T = np.array(Image.open(src).convert('RGBA')).astype(float)
        g = grab(src)
        for f, k in LEVELS.items():
            name = 'BZS1' + f + rot[0] + (f + rot[2] if len(rot) == 3 else '')
            p = os.path.join(d, name + '.png')
            Image.fromarray(np.round(glow(T, cx, cy, k)).astype(np.uint8)).save(p)
            if g: write_grab(p, *g)
            print(p, g)
