# -*- coding: utf-8 -*-
import numpy as np, os, math
from PIL import Image, ImageDraw, ImageFilter
OUT='/home/rhea/Downloads/ydpd-projekt/projekt-rip/textures/'
CAND='/tmp/opencode/cand/'
rng=np.random.default_rng(3)

def pnoise(n,sx,sy=None,seed=None):
    if sy is None: sy=sx
    r=np.random.default_rng(seed); w=r.normal(size=(n,n)); F=np.fft.fft2(w)
    fy=np.fft.fftfreq(n)[:,None]; fx=np.fft.fftfreq(n)[None,:]
    H=np.exp(-2*np.pi**2*((fx*sx)**2+(fy*sy)**2))
    o=np.real(np.fft.ifft2(F*H)); return (o-o.mean())/(o.std()+1e-9)

def resize(arr, size):
    a=np.clip(arr,0,255).astype(np.uint8)
    return Image.fromarray(a).resize((size,size),Image.LANCZOS)

# ---------- 1) roof shingles from ambientCG WoodSiding012 (CC0) ----------
im=Image.open(CAND+'WoodSiding012/WoodSiding012_2K-JPG_Color.jpg').convert('RGB')
a=np.array(im).astype(float)            # mean ~ (68,62,49), 8 courses per tile
mean=a.reshape(-1,3).mean(0)
target=np.array([124,113,93],float)     # grey-brown weathered shingles (dle fotek)
gain=target/mean
a=a*gain
# slightly lower contrast, tiny warm/grey mix
a=target+(a-target)*0.92
# add gentle large-scale variation (tileable) so the tile isn't uniform
a+=pnoise(2048,260,seed=101)[...,None]*3.5
out=resize(a,1024)
out.save(OUT+'03-sindel-v2.jpg',quality=90,subsampling=0)
print('03-sindel-v2', np.array(out).reshape(-1,3).mean(0).round(1))

# alternative from WoodSiding010 (lighter, more moss)
im=Image.open(CAND+'WoodSiding010/WoodSiding010_2K-JPG_Color.jpg').convert('RGB')
a=np.array(im).astype(float); mean=a.reshape(-1,3).mean(0)
a=a*(np.array([126,116,97],float)/mean); a=np.array([126,116,97],float)+(a-np.array([126,116,97],float))*0.9
resize(a,1024).save(OUT+'03-sindel-v2-alt-010.jpg',quality=90,subsampling=0)

# ---------- 2) smooth plaster (bila omitka) from ambientCG Plaster007 (CC0) ----------
im=Image.open(CAND+'Plaster007/Plaster007_2K-JPG_Color.jpg').convert('RGB')
a=np.array(im).astype(float); mean=a.reshape(-1,3).mean(0)
tgt=np.array([226,219,203],float)       # ivory, not pure white
d=(a-mean)
# compress contrast, keep subtle trowel/patina texture; slightly warm tint
a=tgt + d*0.55 + np.array([1.5,0.5,-2.0],float)
# add very soft large-scale mottling
a+=pnoise(2048,180,seed=102)[...,None]*2.2
out=resize(a,1024)
out.save(OUT+'02-omitka-hladka-v2.jpg',quality=90,subsampling=0)
print('02-omitka-hladka-v2', np.array(out).reshape(-1,3).mean(0).round(1))

# ---------- 3) full-door texture (Poly Haven green_metal_rust, CC0 + drawn detail) ----------
W,H=1024,1888                         # door 1.14 x 2.10 m  (899 px/m)
S=2                                    # supersample
WW,HH=W*S,H*S
src=Image.open(CAND+'ph_green_metal_rust_2k.jpg').convert('RGB').resize((WW,HH),Image.LANCZOS)
sa=np.array(src).astype(float)
L=sa.mean(axis=2); L=(L-L.mean())/(L.std()+1e-9)
# patina base: dark blue-green metal (like photo 08), texture from scan + patches
base=np.array([56,68,63],float)
img=base[None,None,:] + L[...,None]*4.5
# tileable-ish patina blotches at door scale
n=1024
p1=np.array(Image.fromarray(pnoise(n,45,seed=103)).resize((WW,HH),Image.BICUBIC))
p2=np.array(Image.fromarray(pnoise(n,14,seed=104)).resize((WW,HH),Image.BICUBIC))
p3=np.array(Image.fromarray(pnoise(n,2.0,seed=105)).resize((WW,HH),Image.BICUBIC))
img+=p1[...,None]*6.0+p2[...,None]*3.5+p3[...,None]*2.5
# rusty/brownish patches (subtle)
rust=np.clip((p1-0.9)*0.8,0,1)[...,None]*0.25
img=img*(1-rust)+np.array([84,72,54],float)*rust
img=np.clip(img,0,255).astype(np.uint8)
im=Image.fromarray(img,'RGB'); d=ImageDraw.Draw(im,'RGBA')
def px(m): return m*899*S          # metres -> px (width & height same scale)
def Y(m): return HH - px(m)        # y from bottom
# outer frame
fw=px(0.045)
d.rectangle([0,0,fw,HH],fill=(22,26,25,255)); d.rectangle([WW-fw,0,WW,HH],fill=(22,26,25,255))
d.rectangle([0,0,WW,fw],fill=(24,28,27,255)); d.rectangle([0,HH-fw,WW,HH],fill=(36,42,40,255))
d.line([fw,0,fw,HH],fill=(84,96,90,120),width=int(S*2)); d.line([WW-fw,0,WW-fw,HH],fill=(84,96,90,120),width=int(S*2))
# centre seam between leaves
cx=WW//2
d.rectangle([cx-S*3,0,cx+S*3,HH],fill=(14,17,17,255))
d.line([cx-S*3,0,cx-S*3,HH],fill=(88,102,96,110),width=S*2)
# rivet rows (heights above bottom in m)
rows=[0.13,0.84,1.40,1.955]
def rivet(x,y,r):
    d.ellipse([x-r,y-r,x+r,y+r],fill=(17,20,20,255))
    d.ellipse([x-r*0.72,y-r*0.72,x+r*0.55,y+r*0.55],fill=(52,60,57,255))
    d.ellipse([x-r*0.70,y-r*0.70,x-r*0.15,y-r*0.15],fill=(126,140,132,150))
def rivet_row(ym, x0, x1, yoff=0.0, spacing=0.105, r=0.023):
    n=int(round((x1-x0)/spacing)); 
    for i in range(n+1):
        x=x0+(x1-x0)*i/n
        rivet(px(x), Y(ym+yoff), px(r))
for ym in rows:
    rivet_row(ym, 0.075, 0.525)     # left leaf
    rivet_row(ym, 0.615, 1.065)     # right leaf
# framing bands (subtle darker horizontal strips under each rivet row)
for ym in rows:
    y=Y(ym); h=px(0.055)
    d.rectangle([fw, y-h, WW-fw, y+h], fill=(30,36,35,70))
    d.line([fw,y+h,fw+0,fw],fill=None) if False else None
# subtle vertical plank/panel joints on leaves
for xm in [0.20,0.385,0.755,0.94]:
    d.line([px(xm),px(0.06),px(xm),HH-px(0.06)],fill=(24,30,29,120),width=S*2)
# hinges on left edge (two strap hinges)
for ym in [0.42,1.68]:
    x0=px(0.045); x1=px(0.16); y=Y(ym)
    d.rounded_rectangle([x0-s*0 if False else 0, y-px(0.035), px(0.17), y+px(0.035)],radius=px(0.02),fill=(20,24,23,255))
    d.ellipse([px(0.10), y-px(0.028), px(0.10)+px(0.056), y+px(0.028)],fill=(64,72,68,255))
    d.ellipse([px(0.118), y-px(0.010), px(0.118)+px(0.02), y+px(0.010)],fill=(120,132,124,200))
# ring handle on right leaf near seam, height ~1.06 m
hx=px(0.60+0.085); hy=Y(1.06)
# rosette
rr=px(0.065)
d.ellipse([hx-rr,hy-rr,hx+rr,hy+rr],fill=(24,28,27,255))
d.ellipse([hx-rr*0.7,hy-rr*0.7,hx+rr*0.6,hy+rr*0.6],fill=(58,66,62,255))
d.ellipse([hx-rr*0.68,hy-rr*0.68,hx-rr*0.1,hy-rr*0.1],fill=(122,136,128,150))
# ring (hanging below pivot)
R=px(0.115); th=px(0.017)
bbox=[hx-R, hy-R, hx+R, hy+R]
d.ellipse(bbox,outline=(18,22,21,255),width=int(th*2.6))
d.ellipse([hx-R*0.985,hy-R*0.985,hx+R*0.985,hy+R*0.985],outline=(74,86,80,230),width=int(th*1.1))
d.arc([hx-R*0.93,hy-R*0.93,hx+R*0.93,hy+R*0.93],200,250,fill=(150,164,154,170),width=int(th*0.8))
# small lever handle + key plate on left leaf (left side), height ~1.02 m
kx=px(0.115); ky=Y(1.03)
d.rounded_rectangle([kx-px(0.035),ky-px(0.085),kx+px(0.035),ky+px(0.085)],radius=px(0.015),fill=(22,26,25,255))
d.ellipse([kx-px(0.012),ky+px(0.02),kx+px(0.012),ky+px(0.06)],fill=(8,10,10,255))  # keyhole
lx=kx+px(0.022)
d.rounded_rectangle([lx-px(0.014),ky-px(0.015),lx+px(0.115),ky+px(0.015)],radius=px(0.014),fill=(30,36,34,255))
d.rounded_rectangle([lx-px(0.012),ky-px(0.012),lx+px(0.108),ky+px(0.002)],radius=px(0.006),fill=(86,98,92,160))
# subtle overall top-lighting gradient + edge grime
grad=np.linspace(1.06,0.93,HH)[:,None,None]
arr=np.array(im).astype(float)*grad
# grime near bottom
gb=np.clip((np.arange(HH)[:,None]-HH*0.86)/(HH*0.14),0,1)[...,None]*0.35
arr=arr*(1-gb)+ (arr*0.55)*gb
out=Image.fromarray(np.clip(arr,0,255).astype(np.uint8)).resize((W,H),Image.LANCZOS)
out.save(OUT+'04-dvere-kov-v2.jpg',quality=90,subsampling=0)
print('04-dvere-kov-v2', out.size)
