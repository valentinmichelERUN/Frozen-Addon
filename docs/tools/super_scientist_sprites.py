# Genere les sprites du super scientifique allie (Sprites/Monsters/SuperScientist) a partir
# de ceux du scientifique d'origine : lunettes en bleu clair, seringue bleu clair lumineux,
# et fumee de teleportation d'origine (TELP) en bleu clair (XSTP).
# Meme methode que red_scientist_sprites.py.
# Usage : python3 docs/tools/super_scientist_sprites.py (chemins en dur, depuis /home/user/Frozen-Addon)
import glob, os
from PIL import Image
src='/home/user/Frozen-Addon/Sprites/Monsters/Scientist'
dst='/home/user/Frozen-Addon/Sprites/Monsters/SuperScientist'
os.makedirs(dst, exist_ok=True)
MAP={'SZTW':'XSSW','SZF1':'XSSF','SZTP':'XSSP','SZZH':'XSSH','SZT1':'XSST'}
FRAMES={'SZTW':'ABCD','SZF1':'ABCDEF','SZTP':'A','SZZH':'ABCDEFG','SZT1':'AF'}
def lum(p): return (p[0]+p[1]+p[2])/3
def headbox(im):
    px=im.load(); W,H=im.size
    ytop=next(y for y in range(H) if any(px[x,y][3] for x in range(W)))
    cols=[x for x in range(W) for y in range(ytop,ytop+3) if px[x,y][3]]
    return ytop,min(cols)-2,max(cols)+2
def redeyes(im, box, maxsat=60):
    px=im.load(); W,H=im.size
    ytop,x0,x1=box; n=0
    for y in range(ytop+3,ytop+9):
        for x in range(max(0,x0),min(W,x1+1)):
            p=px[x,y]
            if p[3]==0: continue
            L=lum(p); sat=max(p[:3])-min(p[:3])
            if L<55 and sat<maxsat:
                k=max(0,1-L/55)
                px[x,y]=(int(90+60*k), int(190+60*k), 255, p[3]); n+=1
    return n
for pre,new in MAP.items():
    for f in sorted(glob.glob(f'{src}/{pre}*.png')):
        name=os.path.basename(f)
        fr=name[4]
        if fr not in FRAMES[pre]: continue
        im=Image.open(f).convert('RGBA')
        rot=name[5]
        n=0
        if rot not in '45':  # vu de dos : pas d'yeux
            if pre=='SZF1' and fr in 'CDEF' and rot!='1':
                bname=name[:4]+'B'+name[5:].replace(fr,'B')
                yt,x0,x1=headbox(Image.open(f'{src}/{bname}').convert('RGBA'))
                n=redeyes(im, (yt,x0-6,x1+6), 256)
            elif pre=='SZF1' and fr in 'CDEF':
                # eclair : la lueur bleue cache les lunettes ; on reprend les pixels
                # des lunettes de la frame B (meme cadre)
                cname=name[:4]+'B'+name[5:].replace(fr,'B')
                c=Image.open(f'{src}/{cname}').convert('RGBA'); c0=c.copy()
                redeyes(c, headbox(c))
                pc,p0,pi=c.load(),c0.load(),im.load()
                for y in range(im.height):
                    for x in range(im.width):
                        if pc[x,y]!=p0[x,y] and pi[x,y][3]:
                            pi[x,y]=pc[x,y]; n+=1
            else:
                n=redeyes(im, headbox(im))
        if pre=='SZZH':  # seringue : liquide bleu fonce -> bleu clair lumineux (la chemise n'est pas touchee)
            pz=im.load()
            for y in range(im.height):
                for x in range(im.width):
                    r,g,b,a=pz[x,y]
                    if a and b-r>110: pz[x,y]=(min(255,int(b*0.55)+40),min(255,int(b*0.9)+30),255,a)
        im.save(f'{dst}/{new+name[4:]}'); print(new+name[4:],n)
for f in sorted(glob.glob('/home/user/Frozen-Addon/Sprites/Effects/TELP*.png')):
    im=Image.open(f).convert('RGBA'); px=im.load()
    for y in range(im.height):
        for x in range(im.width):
            r,g,b,a=px[x,y]
            if a==0: continue
            L=max(r,g,b)
            px[x,y]=(int(L*0.45), int(L*0.85), min(255,int(L*1.08)), a)
    im.save(f'{dst}/XSTP'+os.path.basename(f)[4:])

# copier le chunk grAb (decalage du sprite) de l'original, que PIL ne garde pas
import struct, zlib
def grab(path):
    d=open(path,'rb').read(); i=8
    while i<len(d):
        l=struct.unpack('>I',d[i:i+4])[0]; t=d[i+4:i+8]
        if t==b'grAb': return d[i:i+12+l]
        i+=12+l
def inject(path, chunk):
    d=open(path,'rb').read()
    l=struct.unpack('>I',d[8:12])[0]; end=8+12+l  # after IHDR
    open(path,'wb').write(d[:end]+chunk+d[end:])
REV={v:k for k,v in MAP.items()}
for f in glob.glob(f'{dst}/*.png'):
    n=os.path.basename(f)
    orig = f'{src}/{REV[n[:4]]}{n[4:]}' if n[:4] in REV else f'/home/user/Frozen-Addon/Sprites/Effects/TELP{n[4:]}'
    g=grab(orig)
    if g and not grab(f): inject(f,g)
    elif not g: print('no grAb', orig)
