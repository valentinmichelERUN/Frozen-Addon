# Genere Actors/Monsters/IceImp.dec : copie de l'imp de Brutal Doom et de tous ses acteurs
# de mort / gore (mourants, cadavres, membres...), avec les sprites remplaces par leurs
# versions glacees et les noms d'acteurs prefixes "Ice". Chaque copie herite de l'acteur
# BD d'origine (les tests de classe de BD continuent de marcher).
# Usage : python3 gen_ice_imp_decorate.py <dossier actors/ de BD> <IceImp_header.dec> <NewImp.txt> <sortie.dec> <sprites.json>
import re, glob, sys, json, collections

SPRITES = {  # prefixe BD -> prefixe Ice Imp
    'TROO': 'BZSN', 'TROT': 'BZST', 'TR97': 'BZS9', 'TROH': 'BZSH', 'T6SW': 'BZSW',
    'TR08': 'BZS8', 'TR09': 'BZSL', 'HND4': 'BZHA', 'LEG4': 'BZLG', 'XHE4': 'BZHD',
    'TROS': 'BZSS', 'TRO1': 'BZS1', 'TROA': 'BZSA', 'IZD4': 'BZD4', 'TR06': 'BZS6',
    'TROD': 'BZSD', 'TROG': 'BZSG', 'TRO3': 'BZS3', 'IMPC': 'BZSC', 'TRO4': 'BZS4',
    'IZD1': 'BZD1', 'IZD2': 'BZD2', 'IZD3': 'BZD3', 'BR94': 'BZBR', 'TRO2': 'BZS2',
    'ZL3E': 'BZZL', 'IUSA': 'BZUS', 'ID11': 'BZ11', 'ID17': 'BZ17', 'IPFP': 'BZFP',
}
EXCLUDE = {'vanillaimp', 'monstertargetcheck'}
SPAWNFUNCS = r'(A_SpawnItemEx|A_SpawnItem|A_CustomMissile|A_SpawnProjectile|A_SpawnDebris|A_CustomBulletAttack|A_FireCustomMissile|A_ThrowGrenade|A_DropItem|A_RadiusGive|CheckClass)'

def load(adir):
    src = {}
    for f in glob.glob(adir + '/**/*.*', recursive=True):
        t = open(f, encoding='latin1').read()
        for m in re.finditer(r'(?im)^\s*actor\s+([A-Za-z0-9_]+)', t):
            s = m.start(); n = re.search(r'(?im)^\s*actor\s+', t[m.end():])
            e = m.end() + n.start() if n else len(t)
            src.setdefault(m.group(1).lower(), (m.group(1), t[s:e]))
    return src

def parent_of(text):
    head = re.sub(r'//.*', '', text).split('{')[0]
    m = re.search(r':\s*([A-Za-z0-9_]+)', head)
    return m.group(1) if m else None

def sprites_in(text):
    used = collections.defaultdict(set)
    for m in re.finditer(r'(?m)^\s*"?([A-Z0-9_]{4})"?\s+"?([A-Z\[\]\\#]+)"?\s+-?\d', re.sub(r'//.*', '', text)):
        used[m.group(1)] |= set(m.group(2))
    return used

def closure(src, start='imp'):
    seen, todo = set(), [start]
    while todo:
        a = todo.pop()
        if a in seen or a not in src: continue
        seen.add(a); t = src[a][1]
        for r in re.findall(r'"([A-Za-z0-9_]+)"', re.sub(r'//.*', '', t)):
            if r.lower() in src: todo.append(r.lower())
        p = parent_of(t)
        if p: todo.append(p.lower())
    return seen

def convert(name, text, sel, src, newname=None):
    orig = src[name][0]
    new = newname or 'Ice' + orig
    par = parent_of(text)
    body = text[text.index('{'):]
    if par and par.lower() in sel:
        # parent aussi copie : on herite de sa version glacee (Super:: reste valable)
        out = f'ACTOR {new} : Ice{src[par.lower()][0]}\n' + body
    else:
        # sinon on herite de l'original ; Super:: -> parent de l'original
        out = f'ACTOR {new} : {orig}\n' + body
        out = out.replace('Super::', (par + '::') if par else 'Super::')
    # sprites
    def spr(m):
        pre = m.group(2)
        return m.group(1) + SPRITES.get(pre, pre) + m.group(3)
    out = re.sub(r'(?m)^(\s*"?)([A-Z0-9_]{4})("?\s+"?[A-Z\[\]\\#]+"?\s+-?\d)', spr, out)
    # acteurs references
    def ref2(m):
        n = m.group(3)
        if n.lower() in sel:
            n = 'IceImp' if n.lower() == 'imp' else 'Ice' + src[n.lower()][0]
        return m.group(1) + m.group(2) + n + m.group(4)
    out = re.sub(SPAWNFUNCS + r'(\s*\(\s*")([A-Za-z0-9_]+)(")', ref2, out)
    return out

def main():
    adir, header, newimp, outp, spjson = sys.argv[1:6]
    src = load(adir)
    impspr = set(SPRITES)
    sel = {a for a in closure(src) if a not in EXCLUDE and set(sprites_in(src[a][1])) & impspr}
    sel.add('imp')
    parts = ['// GENERE par docs/tools/gen_ice_imp_decorate.py a partir de Brutal Doom 22 (test6).',
             '// Ne pas editer a la main : modifier le script ou IceImp_header.dec et regenerer.', '']
    used = collections.defaultdict(set)
    for a in sorted(sel, key=lambda a: (a != 'imp', a)):
        t = src[a][1]
        for k, v in sprites_in(t).items():
            if k in SPRITES: used[k] |= v
        if a == 'imp':
            parts.append(build_iceimp(t, header, newimp, sel, src))
        else:
            parts.append(convert(a, t, sel, src))
    open(outp, 'w').write('\n'.join(parts))
    json.dump({k: ''.join(sorted(v - set('#[]\\'))) for k, v in used.items()}, open(spjson, 'w'), indent=1)
    print(len(sel), 'acteurs ;', {k: ''.join(sorted(v)) for k, v in used.items()})

def build_iceimp(t, header, newimp, sel, src):
    c = convert('imp', t, sel, src, newname='IceImp')
    # proprietes de l'Ice Imp (fichier d'en-tete) a la place de celles de l'imp BD
    hdr = open(header).read()
    props = hdr[hdr.index('{') + 1: hdr.index('States') if 'States' in hdr else hdr.rindex('}')]
    c = c.replace('ACTOR IceImp : Imp\n{', 'ACTOR IceImp : NewImp\n{', 1)
    c = re.sub(r'(?m)^\s*(SpawnID|Game)\s.*\n', '', c, count=2)
    i = c.index('\tStates')
    c = c[:i] + '\t//--- proprietes de l\'Ice Imp (prioritaires sur celles de l\'imp BD au-dessus)' + props + '\n' + c[i:]
    # tir : boule de glace au lieu de la boule de feu
    # pose tenue BZSN G pendant la rafale, pulsation discrete de la lueur sur la main (BZS1 F faible, G moyenne, H forte)
    volley = ('\t\tBZSN G 4 A_FaceTarget\n'
              '\t\tTNT1 AAA 0 A_CustomMissile ("FreezerTrailSparksSmall", 34, 15, random (0, 40), 2, random (0, 160))\n'
              '\t\tBZS1 FFGGHHGG 2 A_CustomMissile ("FreezeCloud4", 72)\n'
              '\t\tBZS1 GG 0 A_CustomMissile ("IceShardSmall", 32)\n'
              '\t\tTNT1 AAA 0 A_CustomMissile ("FreezerTrailSparksSmall", 34, 15, random (0, 40), 2, random (0, 160))\n'
              '\t\tBZS1 FFGGHHGG 2 A_CustomMissile ("FreezeCloud4", 72)\n'
              '\t\tBZS1 F 2 A_CustomMissile ("IceShardSmall", 32)\n'
              '\t\tBZSN G 4\n')
    c, n = re.subn(r'(?mi)^\s*BZSN G 6 A_CustomMissile\s*\(\s*"FireBall_(SlaughterFest)?".*\n', lambda m: volley, c)
    print('tirs remplaces :', n)
    c = re.sub(r'"SmallFlameTrails"', '"FreezerTrailSparksSmall"', c)
    # etats ajoutes par le patch NewImp du mod (foudre, possession du scientifique...)
    n = open(newimp).read()
    st = n[n.index('States'):]; st = st[st.index('{') + 1:]
    keep = []
    for block in re.split(r'(?m)^(?=\s*[A-Za-z0-9_.]+:\s*$)', st[:st.index('\n}')]):
        lab = re.match(r'\s*([A-Za-z0-9_.]+):', block)
        if not lab: continue
        if lab.group(1).lower() in ('pain.lightning', 'nostun', 'possession', 'death.deathexplosioncard'):
            keep.append(block)
    extra = '\n'.join(keep).replace('Goto Super::Pain', 'Goto Pain')
    # NewImp envoie Death.Lightning vers Super::Death.plasma (mort plasma de l'imp BD, sprites
    # d'imp normal) : l'Ice Imp le redirige vers sa propre mort plasma.
    extra += '\n\tDeath.Lightning:\n\t\tGoto Death.Plasma\n'
    extra = re.sub(r'(?m)^\s*}\s*$', '', extra)
    extra = re.sub(r'(?m)^(\s*)TROO(\s)', r'\1BZSN\2', extra)
    i = c.index('States'); j = c.index('{', i) + 1
    c = c[:j] + '\n' + extra + '\n' + c[j:]
    return c

if __name__ == '__main__':
    main()
