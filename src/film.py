"""The performance: 30 s of falcon eye path, gaze, wings, feet, hood, blinks, and the houbara's flight."""
import numpy as np
from world import *
t=np.arange(N)/FPS; G0=float(height(0.,0.))
PERCH=np.array([-.27,.44,G0+1.655]); LAND=np.array([-.26,.465,G0+1.675]); FACE=np.array([0.,.08,G0+1.655])
TL,TS,TC,TT=5.0,19.4,23.2,27.9            # launch, strike, blink cut, touch-down
gz=lambda x,y,h:(x,y,float(height(x,y))+h)
# ---- houbara
hp=spline(t,[(0,gz(22,300,.42)),(12,gz(22,300,.42)),(14.5,gz(22,302.5,.42)),(16.2,gz(22,306,.42)),(17.0,gz(22,312,1.0)),(18.,gz(21.5,326,2.1)),(19.4,gz(20,350,2.7)),(20.4,gz(19,366,3)),(30,gz(19,500,3))]); hp=gauss(hp,3)
hv=np.gradient(hp,1/FPS,axis=0)
hf=nrm(gauss(np.where(np.linalg.norm(hv,axis=1,keepdims=True)>.4,hv,[0.,1,0]),4))
HOUB_FLY=smooth(16.0,16.5,t)
# ---- falcon eye
S=hp[int(TS*FPS)]
A=[(TL,PERCH),(5.35,PERCH+[-.05,1.3,.0]),(5.8,PERCH+[-.2,4.6,.1]),(6.6,(-1,14,G0+4.5)),(8,(3,42,G0+16)),(9.7,(16,86,G0+36)),(11.5,(38,132,G0+54)),(13,(46,166,G0+61)),(14.4,(43,196,G0+62)),(15.3,(37,226,G0+52)),(16.4,(29,268,G0+24)),(17.3,(23.5,303,float(height(23,303))+5.5)),(18.2,(21.6,325.5,float(height(21,325))+3.0)),(19.0,hp[570]+[0,-2.1,.35]),(TS,S+[0,-.42,.30]),(20.0,S+[-.3,8.5,-.75]),(20.7,S+[-2.2,17.5,-.9]),(21.6,S+[-9,27,2.2]),(22.5,S+[-21,29,6.5]),(TC+.3,S+[-31,20,10])]
B=[(TC-.3,(12,106,G0+9.5)),(24.2,(9,79,G0+7.5)),(25.2,(4.5,49,G0+3.6)),(26.1,(1.6,25,G0+1.5)),(26.9,(.2,9.2,G0+1.15)),(27.4,(-.18,3.4,G0+1.28)),(27.7,(-.25,1.45,G0+1.55)),(TT,LAND+[0,.12,.05]),(28.15,LAND),(30,LAND)]
p1,p2=spline(t,A),spline(t,B)
p1[t<TL]=PERCH; p1=np.where((t<5.2)[:,None],p1,gauss(p1,2.2)); p1[t<TL]=PERCH; p2=gauss(p2,1.5); p2[t>28.3]=LAND
cut=t>=TC; eye=np.where(cut[:,None],p2,p1); v=np.where(cut[:,None],np.gradient(p2,1/FPS,axis=0),np.gradient(p1,1/FPS,axis=0)); acc=np.where(cut[:,None],np.gradient(np.gradient(p2,1/FPS,axis=0),1/FPS,axis=0),np.gradient(np.gradient(p1,1/FPS,axis=0),1/FPS,axis=0))
perched=(t<TL)|(t>28.1)
eye+= (np.stack([.004*np.sin(t*1.7),.004*np.sin(t*2.3+1),.006*np.sin(t*2.9)],1))*perched[:,None]
eye[:,2]-= .075*smooth(4.45,4.9,t)*(1-smooth(5,5.25,t)); eye[:,1]-=.03*smooth(4.45,4.9,t)*(1-smooth(5,5.25,t))
speed=np.linalg.norm(v,axis=1)
bf=np.where(speed[:,None]>1.2,v,np.where(cut[:,None],[0.,-1,0],[0.,1,0])); bf=nrm(bf)
bf1,bf2=nrm(gauss(np.where(cut[:,None],bf[int(TC*FPS)-1],bf),4)),nrm(gauss(np.where(cut[:,None],bf,bf[int(TC*FPS)]),4)); bf=np.where(cut[:,None],bf2,bf1)
right=nrm(np.cross(bf,[0,0,1.])); lat=(acc*right).sum(1); bank=np.arctan2(lat,9.8)*(speed>4)
g=lambda a,s:np.where(cut,gauss(np.where(cut,a,a[int(TC*FPS)]),s),gauss(np.where(cut,a[int(TC*FPS)-1],a),s))
bank=np.clip(g(bank,7),-1.1,1.1)
BODY=frame(bf,roll=bank)
# ---- wings: flap phase, amplitude, fold
fold=keys(t,[(0,1),(4.7,1),(5.05,0),(14.1,0),(14.9,.88),(16.9,.92),(17.5,.12),(27.9,0),(28.2,.1),(28.8,1),(30,1)])
fr=keys(t,[(0,0),(4.9,4.4),(8,4.2),(10,3.4),(14,2.5),(15,0),(17.4,2),(18,4.4),(19.2,3.2),(20,4.8),(24,3.6),(25.5,3),(26.8,4.5),(28,5),(28.4,0),(30,0)])
amp=keys(t,[(0,0),(4.8,0),(5.1,1),(8,.8),(9.4,.7),(10.2,.12),(11.2,.12),(12,.35),(12.6,.08),(14,.1),(14.8,0),(17.3,.1),(18,.8),(19,.35),(19.8,1),(22,.9),(23.5,.7),(24.6,.65),(25.2,.1),(26.2,.12),(26.8,.9),(27.9,1),(28.4,0),(30,0)])
phase=np.cumsum(fr)/FPS*2*np.pi; flare=smooth(26.7,27.4,t)*(1-smooth(28.0,28.5,t)); spread=np.clip(1-fold,0,1)
eye[:,2]-= .022*np.sin(phase+.6)*amp*(speed>3)
# ---- feet: 0 tucked, 1 thrown forward; grip 0 open, 1 closed
reach=keys(t,[(0,0),(18.4,0),(19.15,1),(19.55,1),(20.4,.62),(26.6,.62),(27.4,1),(28.0,1),(30,1)])
grip=keys(t,[(0,.75),(18.3,.8),(19.0,.05),(19.33,.05),(19.45,1),(30,1)])
perchL=keys(t,[(0,1),(4.95,1),(5.0,0),(30,0)])
# ---- hood: 1 = on; blink lids
hood=keys(t,[(0,1),(.95,1),(1.75,0),(29.0,0),(29.55,1),(30,1)])
def pulse(c,w=.10,h=.03): return smooth(c-w-h,c-h,t)*(1-smooth(c+h,c+w+h,t))
lid=np.clip(pulse(2.15)+pulse(4.35)+pulse(12.35)+pulse(17.2,.07,.0)*.0+pulse(TC,.13,.05)+pulse(28.35),0,1)
# ---- gaze
def toward(p): return nrm(p-eye)
fwd=nrm(bf+np.where(perched,-.10,-.10)[:,None]*[0,0,1.])
G=[('f',0),('f',1.9),('l',2.45),('l',2.75),('m',3.35),('m',3.95),('f',4.5),('f',8.6),('b',9.5),('b',10.6),('f',11.6),('p',12.7),('p',19.2),('c',19.55),('c',20.1),('d',20.7),('d',23.1),('w',23.3),('w',27.2),('g',27.5),('g',27.95),('m',28.55),('m',30)]
tg={'f':fwd,'l':nrm(np.broadcast_to([-.75,.66,-.16],(N,3))),'m':toward(FACE+[0,.02,-.01]),'b':nrm(bf*.8+np.array([-.45,-.25,-.45])),'p':toward(hp+[0,0,.05]),'c':nrm(bf+[0,0,-.55]),'d':nrm(nrm(bf*[1,1,.3])+[0,0,-.46]),'w':toward(np.array([-.05,.15,G0+1.40])),'g':toward(np.array([-.255,.30,G0+1.33]))}
T=np.array([k[1] for k in G]); i=np.clip(np.searchsorted(T,t,'right')-1,0,len(T)-2); u=np.clip((t-T[i])/(T[i+1]-T[i]),0,1); u=u*u*u*(u*(u*6-15)+10)
ga=np.stack([tg[G[a][0]][n] for n,a in enumerate(i)]); gb=np.stack([tg[G[a+1][0]][n] for n,a in enumerate(i)]); gaze=nrm(ga*(1-u[:,None])+gb*u[:,None])
gaze=nrm(np.where(cut[:,None],gauss(np.where(cut[:,None],gaze,gaze[int(TC*FPS)]),1.5),gauss(np.where(cut[:,None],gaze[int(TC*FPS)-1],gaze),1.5)))
shake=keys(t,[(0,0),(14.6,0),(16.8,.005),(17.4,.007),(18.2,.002),(19.35,.002),(19.45,.022),(20.1,.003),(21,0),(30,0)])
rng=np.random.default_rng(4); jit=gauss(rng.normal(size=(N,3)),1.)*2; gaze=nrm(gaze+jit*shake[:,None])
roll=bank*(.62-.27*smooth(20.3,21.,t)*(t<TC))+jit[:,0]*shake*1.2; HEAD=frame(gaze,roll=roll)
half=keys(t,[(0,56),(12.55,58),(13.3,1.25),(13.95,1.15),(14.45,50),(15.2,58),(16.8,66),(18.2,58),(30,56)])   # half horizontal field, degrees
R=dict(t=t,eye=eye,v=v,speed=speed,body=BODY,head=HEAD,half=half,fold=fold,phase=phase,amp=amp,flare=flare,reach=reach,grip=grip,perchL=perchL,hood=hood,lid=lid,hp=hp,hf=hf,hfly=HOUB_FLY,cut=cut,bank=bank,shake=shake,fr=fr)
if __name__=='__main__':
    clr=eye[:,2]-height(eye[:,0],eye[:,1])
    for k in range(0,N,30): print(f'{t[k]:5.1f} eye {eye[k].round(1)} clr {clr[k]:.1f} v {speed[k]:.0f} bank {np.degrees(bank[k]):.0f} half {half[k]:.0f} gaze {gaze[k].round(2)}')
    print('min clearance in flight',clr[(t>6)&(t<27)].min(), t[(t>6)&(t<27)][clr[(t>6)&(t<27)].argmin()])
