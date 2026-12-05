# Yeux cyan du Frost Vile : coin haut-gauche de chaque oeil (2x2 pixels), coordonnees dans le
# sprite source de Brutal Doom (DIAB), releves a la main sur des grilles agrandies.
# Marche (A-F) : yeux de la pose A par angle, retrouves dans chaque sprite par recherche de la tete.
WALK_EYES = {'1': [(10, 32), (15, 32)], '2': [(21, 33), (25, 33)], '3': [(56, 33)]}
WALK_HEADBOX = {'1': (6, 26, 21, 40), '2': (16, 27, 32, 41), '3': (45, 28, 61, 42)}
# Attaque / douleur, angles ou le visage se voit (G, H, I, Y-] : tete renversee, pas d'yeux visibles)
EYES = {
    'J1': [(30, 34), (35, 34)], 'J2': [(47, 33), (50, 33)], 'J3': [(49, 33)], 'J7': [(9, 33)],
    'J8': [(56, 34), (59, 34)],
    'K1': [(26, 8), (31, 8)], 'K2': [(10, 39), (13, 39)], 'K3': [(9, 38)], 'K7': [(56, 8)],
    'K8': [(68, 10), (71, 9)],
    'N1': [(32, 36), (37, 36)], 'N2': [(75, 36), (78, 37)], 'N3': [(57, 36)], 'N7': [(66, 37)],
    'N8': [(68, 38), (71, 38)],
    'P1': [(34, 44), (39, 44)], 'P2': [(75, 46), (78, 46)], 'P3': [(57, 45)], 'P7': [(66, 46)],
    'P8': [(68, 47), (71, 46)],
    'Q1': [(35, 32), (40, 32)], 'Q2': [(48, 33), (51, 33)], 'Q7': [(2, 33)], 'Q8': [(49, 33), (52, 33)],
}
EYES_SAME_AS = {'L': 'K', 'M': 'K', 'O': 'N'}
