"""Terrain heights, shared constants and small maths helpers (numpy only)."""
import numpy as np
FPS=30; N=900
SUN_AZ,SUN_EL=np.radians(202),np.radians(14)   # azimuth from +y towards +x
SUN=np.array([np.sin(SUN_AZ)*np.cos(SUN_EL),np.cos(SUN_AZ)*np.cos(SUN_EL),np.sin(SUN_EL)])
def _h(i,j,s):
    n=(i.astype(np.int64)*374761393+j.astype(np.int64)*668265263+s*982451653)&0xffffffff
    n=((n^(n>>13))*1274126177)&0xffffffff; return ((n^(n>>16))&0xffff)/65535.
def vnoise(x,y,s=0):
    i,j=np.floor(x),np.floor(y); u,v=x-i,y-j; u=u*u*u*(u*(u*6-15)+10); v=v*v*v*(v*(v*6-15)+10)
    return ((_h(i,j,s)*(1-u)+_h(i+1,j,s)*u)*(1-v)+(_h(i,j+1,s)*(1-u)+_h(i+1,j+1,s)*u)*v)*2-1
def smooth(a,b,x): t=np.clip((np.asarray(x,float)-a)/(b-a),0,1); return t*t*(3-2*t)
def dune(p,sharp=.70):
    """asymmetric wave: long windward rise, short slip face, crisp crest"""
    p=p-np.floor(p); up=np.clip(p/sharp,0,1); dn=np.clip((1-p)/(1-sharp),0,1)
    return np.where(p<sharp,up*up*(1.6-.6*up),dn*dn*(1.9-.9*dn))
def height(x,y):
    x=np.asarray(x,float); y=np.asarray(y,float)
    wx=38*vnoise(x/140,y/170,1)+9*vnoise(x/45,y/50,2); wy=30*vnoise(x/160,y/150,3)
    r=np.hypot(x-20,y-180); far=smooth(350,1500,r)
    a1=.55+.45*vnoise(x/210,y/230,4)
    h=15*a1*dune((x+.35*y+wx)/150+.1)+4.5*(.5+.5*vnoise(x/90,y/80,6))*dune((x-.2*y+wy*.6)/47+.3)
    h+=far*60*(.5+.5*vnoise(x/600,y/600,7))*dune((x+.3*y+3*wx)/520)+5*vnoise(x/260,y/260,8)
    # gravel flat where the chase happens
    d=np.hypot((x-22)/55,(y-370)/130); f=1-smooth(.55,1.25,d); h=h*(1-f)+f*(1.0+.5*vnoise(x/30,y/30,9)+.12*vnoise(x/5,y/5,10))
    # firm crest under the falconer's feet
    r=np.hypot(x*1.25,y*.8+.0*x); f=np.exp(-(r/34)**2); h=h*(1-f)+f*8.0; f=1-smooth(1.2,7,np.hypot(x,y)); return h*(1-f)+f*(7.6-.012*(x*x+y*y))
def nrm(v): v=np.asarray(v,float); return v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-12)
def gauss(a,s):
    k=np.arange(-int(4*s)-1,int(4*s)+2); w=np.exp(-.5*(k/s)**2); w/=w.sum(); a=np.asarray(a,float); p=len(k)//2
    b=np.pad(a,[(p,p)]+[(0,0)]*(a.ndim-1),'edge'); return np.apply_along_axis(lambda c:np.convolve(c,w,'valid'),0,b)
def keys(t,ks,ease=True):
    """piecewise interpolation of (time,value...) keys"""
    T=np.array([k[0] for k in ks],float); V=np.array([k[1] for k in ks],float); t=np.asarray(t,float)
    i=np.clip(np.searchsorted(T,t,'right')-1,0,len(T)-2); u=np.clip((t-T[i])/(T[i+1]-T[i]),0,1)
    if ease: u=u*u*(3-2*u)
    u=u.reshape(u.shape+(1,)*(V.ndim-1)); return V[i]*(1-u)+V[i+1]*u
def spline(t,ks):
    """cubic Hermite with finite-difference tangents limited to be monotone-ish"""
    T=np.array([k[0] for k in ks],float); V=np.array([k[1] for k in ks],float); d=np.diff(V,axis=0)/np.diff(T)[:,None]
    m=np.vstack([d[:1],(d[:-1]*np.diff(T)[1:,None]+d[1:]*np.diff(T)[:-1,None])/(T[2:]-T[:-2])[:,None],d[-1:]])
    i=np.clip(np.searchsorted(T,t,'right')-1,0,len(T)-2); L=(T[i+1]-T[i])[:,None]; u=((t-T[i])[:,None]/L).clip(0,1)
    return V[i]*(2*u**3-3*u**2+1)+m[i]*L*(u**3-2*u*u+u)+V[i+1]*(3*u*u-2*u**3)+m[i+1]*L*(u**3-u*u)
def frame(f,up=(0,0,1),roll=0.):
    """n x 3 x 3 with columns right, forward, up"""
    f=nrm(f); r=nrm(np.cross(f,np.broadcast_to(up,f.shape))); u=np.cross(r,f); c,s=np.cos(roll)[...,None],np.sin(roll)[...,None]
    return np.stack([r*c-u*s,f,u*c+r*s],-1)
