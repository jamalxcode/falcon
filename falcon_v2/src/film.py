"""900 frames of action, shared by the falcon rig, handler, camera and sound."""
import numpy as np
from world import *

TL, TS, TC, TT = 5., 19.4, 23.2, 27.9
G0 = float(height(0.,0.))
PERCH=np.array([-.27,.44,G0+1.655])
LAND=np.array([-.26,.465,G0+1.675])
FACE=np.array([0.,.08,G0+1.655])
screen=np.arange(N)/FPS

def window(x,a,b,c,d):
    return smooth(a,b,x)*(1-smooth(c,d,x))

def move(M,x):
    return np.einsum('nij,nj->ni',M,np.broadcast_to(x,(N,3)))

def blend(a,b,x):
    return a+(b-a)*x[:,None]

# Time is slowed locally at contact. Pay the time back gradually within
# the chase, preserving the exact strike, blink and landing sync points.
dt=np.abs((screen[:-1]+screen[1:])*.5-TS)
loss=.5*(1-smooth(.16,.34,dt))
gain=window(dt,.36,.85,1.85,2.3)
time_scale=1-loss+gain*(loss.sum()/gain.sum())
t=np.r_[0,np.cumsum(time_scale)]/FPS
t[np.abs(t-screen)<1e-8]=screen[np.abs(t-screen)<1e-8]
contact=int(TS*FPS)
cut=t>=TC
def gz(x,y,h): return (x,y,float(height(x,y))+h)
def grad(a): return np.gradient(a,t,axis=0)
def across(a,b): return np.where(cut.reshape((N,)+(1,)*(a.ndim-1)),b,a)
def soften(a,s):
    i=int(TC*FPS)
    return np.concatenate((gauss(a[:i],s),gauss(a[i:],s)))

# Three strides, a freeze with head high, then a running takeoff.
# Integrating *distance*, rather than a timer, drives planted feet.
run=np.interp(t,[0,12.1,13.2,13.55,14.15,14.7,15.6,16.2,17.,18.,19.4,21.,30],
              [300.,300.,300.84,301.14,301.14,301.66,303.55,305.95,312.,326.,350.,375.,510.])
hy=gauss(run,2.4)
hx=22.-2.55*smooth(17.63,18.34,t)+.55*smooth(18.33,19.32,t)
step=(hy-300)*np.pi/.45
hfly=smooth(16.04,16.48,t)
alert=window(t,13.3,13.53,14.12,14.46)
hbeats=np.cumsum(keys(t,[(0,0),(15.7,0),(16.1,5.3),(17.,4.8),(18.4,5.3),(19.4,4.7),(19.85,0),(30,0)])*np.gradient(t))*2*np.pi
hfloor=height(hx,hy)
hz=.408+.013*np.cos(step*2)-.058*window(t,15.84,16.02,16.08,16.27)+.018*alert
aloft=keys(t,[(0,.41),(16.06,.41),(17.,1.14),(17.76,1.97),(18.36,2.1),(19.4,2.7),(30,2.7)])
hz=hz*(1-hfly)+(aloft-.026*np.sin(hbeats)*hfly*(1-smooth(18.94,19.35,t)))*hfly
free=np.stack([hx,hy,hfloor+hz],1)
hv=grad(free)
hf=nrm(gauss(np.where((hfly>.1)[:,None],hv,[0.,1.,0.]),3))
hbank=-.35*window(t,17.53,17.82,17.87,18.12)+.24*window(t,17.9,18.2,18.29,18.56)
free_rot=frame(hf,roll=hbank)
S=free[contact].copy()

# Eye trajectory. The cut is always evaluated as two independent splines.
# The quarry jinks first. The falcon reacts and crosses its new line later.
A=[(TL,PERCH),(5.35,PERCH+[-.05,1.3,.0]),(5.8,PERCH+[-.2,4.6,.1]),
   (6.6,(-1,14,G0+4.5)),(8,(3,42,G0+16)),(9.7,(16,86,G0+36)),
   (11.5,(38,132,G0+54)),(13,(46,166,G0+61)),(14.4,(43,196,G0+62)),
   (15.3,(37,226,G0+52)),(16.4,(29,268,G0+24)),(17.22,gz(23.6,301,5.9)),
   (17.73,gz(22.10,314,1.58)),(18.02,gz(21.89,321,2.06)),
   (18.42,gz(20.07,330.1,2.7)),(18.79,gz(19.47,338.25,2.86)),
   (19.,free[np.argmin(abs(t-19.))]+[-.07,-1.67,.42]),
   (TS,S+[0,-.285,.276]),(19.85,S+[-.04,6.23,-.47]),
   (20.5,S+[-1.18,14.4,-.72]),(21.6,S+[-9,25.4,2.2]),
   (22.5,S+[-20.,26.,5.25]),(TC+.3,S+[-28.,15.,8.1])]
B=[(TC-.3,(11,81,G0+9.5)),(24.2,(7.3,60.6,G0+7.65)),
   (25.2,(3.85,41.,G0+4.9)),(26.1,(1.6,22.65,G0+2.15)),
   (26.9,(.2,8.9,G0+1.32)),(27.4,(-.18,3.4,G0+1.54)),
   (27.7,(-.25,1.09,G0+1.64)),(TT,LAND+[0,.055,.006]),
   (28.08,LAND),(28.27,LAND),(30,LAND)]
p1,p2=spline(t,A),spline(t,B)
p1[t<TL]=PERCH
p1=np.where((t<5.2)[:,None],p1,gauss(p1,2.2))
p2=gauss(p2,1.5)
eye=across(p1,p2)
v=across(grad(p1),grad(p2))
acc=across(grad(grad(p1)),grad(grad(p2)))
speed=np.linalg.norm(v,axis=1)
perched=(t<TL)|(t>28.1)
eye+=np.stack([.004*np.sin(t*1.7),.004*np.sin(t*2.3+1),.006*np.sin(t*2.9)],1)*perched[:,None]
eye-=window(t,4.45,4.9,5,5.25)[:,None]*[0,.03,.075]
bf=nrm(np.where(speed[:,None]>1.2,v,np.where(cut[:,None],[0.,-1,0],[0.,1,0])))
bf=nrm(soften(bf,3.0))
right=nrm(np.cross(bf,[0,0,1.]))
lat=(acc*right).sum(1)
bank=np.clip(soften(np.arctan2(lat,9.8)*(speed>4),4.8),-1.02,1.02)
BODY=frame(bf,roll=bank)

# A full silent glide, tight stoop, transient load and two deep recovery strokes.
fold=keys(t,[(0,1),(4.7,1),(5.05,0),(14.1,0),(14.9,.88),(16.78,.94),(17.37,.05),(18.14,0),(27.9,0),(28.2,.1),(28.8,1),(30,1)])
fr=keys(t,[(0,0),(4.9,4.4),(8,4.2),(10,3.4),(14,2.5),(15,0),(17.4,2),(18,4.4),(19.2,3.2),(19.68,4.8),(20.3,4.55),(24,3.6),(25.5,3),(26.8,4.5),(28,5),(28.4,0),(30,0)])
amp=keys(t,[(0,0),(4.8,0),(5.1,1),(8,.8),(9.25,.61),(9.78,0),(11.16,0),(11.7,.44),(12.5,.06),(14,.08),(14.8,0),(17.3,.12),(18,.8),(19,.3),(19.39,.23),(19.65,1.07),(20.17,1.04),(20.55,.82),(22,.89),(23.5,.78),(24.6,.72),(25.2,.33),(26.2,.22),(26.8,.9),(27.9,1),(28.4,0),(30,0)])
phase=np.cumsum(fr*np.gradient(t))*2*np.pi
flare=window(t,26.7,27.4,28.,28.5)
eye[:,2]-=.012*np.sin(phase+.6)*amp*(speed>3)
eye[:,2]-=.095*window(t,TS,TS+.16,TS+.24,TS+.57)
eye[:,0]+=.045*window(t,TS,TS+.13,TS+.19,TS+.55)
# Exact intercept. Correct the hunter's approach to meet the undisturbed
# houbara at contact. No pre-impact interpolation on the prey's position.
back=np.array([0,.02,.084])
reach=keys(t,[(0,0),(18.38,0),(19.15,1),(19.55,1),(20.14,.62),(30,.62)])
feet=np.column_stack([0*t,np.interp(reach,[0,.62,1],[-.12,.192,.305]),
                      np.interp(reach,[0,.62,1],[-.215,-.253,-.191])])
target=S+free_rot[contact]@back-BODY[contact]@feet[contact]
eye+=window(t,18.79,TS,TS,19.92)[:,None]*(target-eye[contact])
perchL=1-smooth(4.96,5.06,t)
grips=[]
for offset in (0.,.030):
    grips.append(keys(t,[(0,.84),(4.84,.84),(5.01,.04),(5.36,.74),(18.35,.78),
                  (19.01,.04),(TS+offset,.04),(TS+.095+offset,1),
                  (27.68+2*offset,1),(27.795+2*offset,.11),
                  (27.85+2*offset,.11),(27.979+2*offset,.91),(30,.91)]))
grip=np.mean(grips,axis=0)
cuff=np.tile([-.27,.350,G0+1.285],(N,1))
cuff[:,2]+=keys(t,[(0,0),(26.4,0),(27.65,.04),(27.84,.04),(27.99,-.03),(28.25,0),(30,0)])
eye[:,2]+=(cuff[:,2]-G0-1.285)*smooth(27.66,27.9,t)
# Palm supports the weight before toes open. It carries the bird sideways
# while the first foot finds the mangalah and the second follows.
support=blend(np.array([-.18,.53,G0+1.23]),np.array([-.07,.38,G0+1.15]),smooth(27.8,28.09,t))
support+=smooth(28.09,28.35,t)[:,None]*[.17,0.,-.22]
swing=np.maximum(0,t-TS)
lag=np.exp(-swing*2.6)*np.sin(12*swing)
sway=.22*lag+.055*np.sin(phase*.5)*smooth(TS,TS+.58,t)
pendulum=-.24*lag-.08*smooth(TS,TS+.32,t)
hfwd=nrm(bf+[0,0,1]*pendulum[:,None])
held_rot=frame(hfwd,roll=.72*bank+sway)
mix=smooth(TS,TS+.22,t)[:,None,None]
rot=free_rot+(held_rot-free_rot)*mix
rot=rot+(frame(np.tile([0.,-1.,-.05],(N,1)))-rot)*smooth(27.55,27.81,t)[:,None,None]
hrot=frame(rot[:,:,1],up=rot[:,:,2])
held=eye+move(BODY,feet)-move(hrot,back)
hp=np.where((t>=TS)[:,None],held,free)
hp=blend(hp,support,smooth(27.715,27.8,t))
# The handler lowers his hand outside the view as the falcon blinks.
hp[:,2]-=.56*smooth(28.32,28.48,t)

# Eye and lids. Keep the horizon quieter than the body, retain a short
# corrective look after the escape, and let the field widen with range.
hood=keys(t,[(0,1),(.95,1),(1.75,0),(29.0,0),(29.55,1),(30,1)])
def pulse(c,w=.10,h=.03): return window(t,c-w-h,c-h,c+h,c+w+h)
lid=np.clip(pulse(2.15)+pulse(4.35)+pulse(12.35)+pulse(TC,.13,.05)+pulse(28.35),0,1)
def toward(p): return nrm(p-eye)
fwd=nrm(bf+[0,0,-.1])
track=hp.copy()
track[:,0]+=window(t,17.67,17.99,18.04,18.38)*.83
G=[('f',0),('f',1.9),('l',2.36),('l',2.56),('m',3.38),('m',3.88),('f',4.63),('f',8.6),('b',9.5),('b',10.7),('f',11.6),('p',12.7),('p',19.18),('c',19.47),('c',20.2),('d',20.8),('d',23.06),('w',23.34),('w',27.2),('g',27.5),('g',27.95),('m',28.55),('m',30)]
tg={'f':fwd,'l':nrm(np.broadcast_to([-.75,.66,-.16],(N,3))),'m':toward(FACE+[0,.02,-.01]),
    'b':nrm(bf*.42-right*.86+np.array([0,0,-.36])),'p':toward(track+[0,0,.05]),
    'c':nrm(bf+[0,0,-.69]),'d':nrm(nrm(bf*[1,1,.3])+[0,0,-.23]),
    'w':toward(np.array([-.05,.15,G0+1.4])),'g':toward(cuff+[.03,.015,.05])}
T=np.array([k[1] for k in G])
i=np.clip(np.searchsorted(T,t,'right')-1,0,len(T)-2)
u=np.clip((t-T[i])/(T[i+1]-T[i]),0,1)
u=np.where(t<5,u*u*(3-2*u),u*u*u*(u*(u*6-15)+10))
ga=np.stack([tg[G[a][0]][n] for n,a in enumerate(i)])
gb=np.stack([tg[G[a+1][0]][n] for n,a in enumerate(i)])
# Interpolate the short arc on the viewing sphere. A normalized linear mix
# runs through zero near a half turn and can spin the view in a single frame.
def gaze_arc(a,b,w):
    start=np.arctan2(a[:,0],a[:,1])
    end=np.arctan2(b[:,0],b[:,1])
    az=start+w*((end-start+np.pi)%(2*np.pi)-np.pi)
    el=np.arcsin(np.clip(a[:,2],-1,1))*(1-w)+np.arcsin(np.clip(b[:,2],-1,1))*w
    return np.stack([np.sin(az)*np.cos(el),np.cos(az)*np.cos(el),np.sin(el)],1)
gaze=nrm(soften(gaze_arc(ga,gb,u),1.7))
shake=keys(t,[(0,0),(14.6,0),(16.8,.002),(17.4,.004),(18.2,.001),(19.35,.001),(19.45,.012),(20.1,.002),(21,0),(30,0)])
rng=np.random.default_rng(4)
jit=gauss(rng.normal(size=(N,3)),1.2)*2
gaze=nrm(gaze+jit*shake[:,None])
roll=soften(bank,3)*(.39-.16*smooth(20.3,21.,t)*(t<TC))+jit[:,0]*shake
HEAD=frame(gaze,roll=roll)
distance=np.linalg.norm(hp-eye,axis=1)
# Smooth magnification in log space. Keep the bird visible until takeoff,
# opening to full peripheral vision on the last approach.
half=np.exp(keys(t,[(0,np.log(56)),(12.48,np.log(57)),(13.29,np.log(1.32)),
                    (14.04,np.log(1.32)),(14.91,np.log(4.25)),(30,np.log(4.25))]))
half+=smooth(14.4,14.95,t)*6*(1-smooth(45,115,distance))
half+=smooth(16.05,17.51,t)*44
half=half+(56-half)*smooth(17.48,18.21,t)
half-=window(t,25.6,26.4,26.72,27.32)*7

R=dict(t=screen,time=t,eye=eye,v=v,speed=speed,body=BODY,head=HEAD,half=half,fold=fold,
       phase=phase,amp=amp,flare=flare,reach=reach,grip=grip,grips=grips,perchL=perchL,
       hood=hood,lid=lid,hp=hp,hf=hf,hfly=hfly,cut=cut,bank=bank,shake=shake,fr=fr,
       hrot=hrot,hbeats=hbeats,step=step,alert=alert,feet=feet,cuff=cuff,support=support)
if __name__=='__main__':
    clr=eye[:,2]-height(eye[:,0],eye[:,1])
    assert np.allclose(held[contact],free[contact])
    assert np.allclose(t[[150,582,696,837]],[TL,TS,TC,TT])
    for k in range(0,N,15):
        print(f'{screen[k]:5.1f} time {t[k]:.2f} eye {eye[k].round(2)} clr {clr[k]:.1f} v {speed[k]:.0f} bank {np.degrees(bank[k]):.0f} half {half[k]:.0f} gaze {gaze[k].round(2)}')
