# Frames tenues pendant la rafale de glace de l'Ice Imp : a partir de la frame de charge
# BZS1 B (boule cyan dans la main), 3 intensites de lueur -> BZS1 C (faible), D (normale),
# E (forte, avec un anneau de lumiere). Le grAb est conserve.
# Usage : python3 ice_imp_glow_frames.py <dossier des sprites Ice Imp>
import sys, os, glob
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ice_imp_sprites import grab, write_grab, shift

def largest_blob(m):
    H, W = m.shape; seen = np.zeros_like(m); best = []
    for y in range(H):
        for x in range(W):
            if m[y, x] and not seen[y, x]:
                st = [(y, x)]; seen[y, x] = True; c = []
                while st:
                    cy, cx = st.pop(); c.append((cy, cx))
                    for dy in (-1, 0, 1):
                        for dx in (-1, 0, 1):
                            ny, nx = cy+dy, cx+dx
                            if 0 <= ny < H and 0 <= nx < W and m[ny, nx] and not seen[ny, nx]:
                                seen[ny, nx] = True; st.append((ny, nx))
                if len(c) > len(best): best = c
    out = np.zeros_like(m)
    for y, x in best: out[y, x] = True
    return out

def variants(T):
    a = T[..., 3] > 0; r, g, b = T[..., 0], T[..., 1], T[..., 2]
    cyan = a & (b > 190) & (g > 140) & (r < 0.75*b)
    core = largest_blob(cyan)  # la boule seulement (pas les reflets de glace du corps)
    ring = np.zeros_like(core)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            ring |= shift(core, dx, dy)
    ring &= ~core
    out = {}
    low = T.copy(); low[..., :3][core] = low[..., :3][core]*0.45 + np.array([10, 40, 60])*0.55
    out['C'] = low
    out['D'] = T.copy()
    hi = T.copy()
    L = np.maximum(b, 1)[core]
    hi[..., 0][core] = np.minimum(255, 140 + L*0.45); hi[..., 1][core] = 250; hi[..., 2][core] = 255
    hi[..., 0][ring] = np.where(a[ring], hi[..., 0][ring]*0.4 + 60*0.6, 60)
    hi[..., 1][ring] = np.where(a[ring], hi[..., 1][ring]*0.4 + 190*0.6, 190)
    hi[..., 2][ring] = np.where(a[ring], hi[..., 2][ring]*0.4 + 255*0.6, 255)
    hi[..., 3][ring] = 255
    out['E'] = hi
    return out, core.sum()

if __name__ == '__main__':
    d = sys.argv[1]
    for f in sorted(glob.glob(os.path.join(d, 'BZS1B*.png'))):
        T = np.array(Image.open(f).convert('RGBA')).astype(float)
        vs, n = variants(T); g = grab(f)
        base = os.path.basename(f)[:-4]
        for k, v in vs.items():
            name = base[:4] + k + base[5:]
            if len(name) > 6: name = name[:6] + k + name[7:]
            p = os.path.join(d, name + '.png')
            Image.fromarray(np.clip(v, 0, 255).astype(np.uint8)).save(p)
            if g: write_grab(p, *g)
        print(base, 'coeur', n, 'px')
