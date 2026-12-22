"""blender -b --factory-startup -P post.py -- EXRDIR OUTDIR [quality] : exposure, sun glare, eyelids, tone curve, grain -> JPEG frames"""
import sys,os,glob; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, OpenImageIO as oiio
from film import R; from world import *
def blur(a,s):
    """wide blur through a small copy"""
    k=max(1,int(s/2)); h,w=a.shape[:2]; H,W=h//k*k,w//k*k; b=a[:H,:W].reshape(H//k,k,W//k,k,3).mean((1,3)); b=gauss(gauss(b,s/k).transpose(1,0,2),s/k).transpose(1,0,2); y=np.clip((np.arange(h)+.5)/k-.5,0,b.shape[0]-1); x=np.clip((np.arange(w)+.5)/k-.5,0,b.shape[1]-1); i=np.minimum(y.astype(int),b.shape[0]-2).clip(0); j=np.minimum(x.astype(int),b.shape[1]-2).clip(0); u=(y-i)[:,None,None]; v=(x-j)[None,:,None]; return (b[i][:,j]*(1-v)+b[i][:,j+1]*v)*(1-u)+(b[i+1][:,j]*(1-v)+b[i+1][:,j+1]*v)*u
def tone(x):
    x=np.maximum(x,0)@np.array([[.90,.05,.05],[.07,.88,.05],[.05,.09,.86]]).T; y=(x*(2.51*x+.03))/(x*(2.43*x+.59)+.14); y=np.clip(y,0,1); g=np.where(y<=.0031308,12.92*y,1.055*y**(1/2.4)-.055); return g
a=sys.argv[sys.argv.index('--')+1:]; os.makedirs(a[1],exist_ok=True); Q=int(a[2]) if len(a)>2 else 95
for p in sorted(glob.glob(a[0]+'/f*.exr')):
    i=int(os.path.basename(p)[1:5]); o=f'{a[1]}/p{i:04d}.jpg'
    if os.path.exists(o): continue
    im=np.nan_to_num(oiio.ImageBuf(p).get_pixels(oiio.FLOAT)[...,:3]).astype(float); h,w=im.shape[:2]; s=w/1920; L=np.minimum(im,40.); hot=np.maximum(L-1.6,0); L=L+.10*blur(hot,9*s+1)+.07*blur(hot,45*s+2)+.035*blur(hot,170*s+4)+.03*(blur(np.minimum(L,3),14*s+1)-np.minimum(L,3))
    Y,X=np.mgrid[0:h,0:w]; x=(X+.5)/w*2-1; y=(Y+.5)/h*2-1; L=L*(1-.30*np.clip((x*x+.75*y*y)/1.6,0,1)**1.5)[...,None]*.92
    l=R['lid'][i]; 
    if l>0: e=1.35*(1-l)-.25*x*x*(1-l*.3)-(.12*l); c=1-smooth(-.10,.10,np.abs(y+.10*l)-e); L=L*(c[...,None]*np.array([1,.96,.9])+(1-c[...,None])*np.array([.020,.006,.002]))
    r=np.random.default_rng(i); g=tone(L); g=g+gauss(r.normal(size=(h,w)),.6)[...,None]*.012*(1-.6*g); b=oiio.ImageBuf((np.clip(g,0,1)*255+.5).astype(np.uint8).copy()); b.specmod().attribute('Compression',f'jpeg:{Q}'); b.write(o)
