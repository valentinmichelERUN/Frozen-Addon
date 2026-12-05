# Detection des yeux rouges de l'imp : petits groupes (2 a 6 px) de rouge vif, entoures
# surtout de peau brune, dans le quart haut de la peau visible. Recolores en bleu glace.
import numpy as np

def brown(T):
    r, g, b = T[..., 0], T[..., 1], T[..., 2]
    return (r > 40) & (r >= g) & (g >= b*0.9) & (r < 1.9*g + 10)

def red_eye_components(T, maxsize=6, minsize=2):
    a = T[..., 3] > 0; r, g, b = T[..., 0], T[..., 1], T[..., 2]
    sk = a & brown(T)
    ys = np.nonzero(sk.any(1))[0]
    if not len(ys): return []
    top = ys[0] + int(0.25*(ys[-1] - ys[0]))
    red = a & (r > 70) & (g < 0.4*r) & (b < 0.4*r)
    H, W = red.shape; seen = np.zeros_like(red); comps = []
    for y in range(min(H, top + 1)):
        for x in range(W):
            if not red[y, x] or seen[y, x]: continue
            st = [(y, x)]; seen[y, x] = True; c = []
            while st:
                cy, cx = st.pop(); c.append((cy, cx))
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        ny, nx = cy+dy, cx+dx
                        if 0 <= ny < H and 0 <= nx < W and red[ny, nx] and not seen[ny, nx]:
                            seen[ny, nx] = True; st.append((ny, nx))
            if not (minsize <= len(c) <= maxsize): continue
            nb = {(cy+dy, cx+dx) for cy, cx in c for dy in (-1, 0, 1) for dx in (-1, 0, 1)
                  if 0 <= cy+dy < H and 0 <= cx+dx < W and not red[cy+dy, cx+dx]}
            if nb and sum(sk[p] for p in nb)/len(nb) >= 0.6 and max(r[p] for p in c) >= 180:
                comps.append(c)
    return comps

def fix_red_eyes(T):
    cs = red_eye_components(T)
    for c in cs:
        for y, x in c:
            R, G = T[y, x, 0], T[y, x, 1]
            T[y, x, 0] = G; T[y, x, 1] = R*0.75; T[y, x, 2] = R
    return len(cs)
