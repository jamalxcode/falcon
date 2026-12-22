"""blender -b --factory-startup -P audio.py -- OUT.wav : synthesises the soundtrack from the baked performance"""
import sys,os,wave; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from film import R,TL,TS,TC,TT; from world import *
SR=48000; n=SR*30; t=np.arange(n)/SR; rng=np.random.default_rng(3); up=lambda a:np.interp(t,R['t'],a); out=np.zeros((n,2))
def band(lo,hi,seed,tilt=0.):
    """stationary noise between two frequencies, unit level"""
    r=np.random.default_rng(seed); F=np.fft.rfft(r.normal(size=n)); f=np.fft.rfftfreq(n,1/SR); F*=1/np.sqrt(1+(lo/np.maximum(f,1))**6)/np.sqrt(1+(f/hi)**6)*np.maximum(f,20.)**tilt; x=np.fft.irfft(F,n); return x/x.std()
def slow(seed,fc): x=band(.02,fc,seed); return x
def add(x,g,pan=0.): out[:,0]+=x*g*np.sqrt(.5*(1-pan)); out[:,1]+=x*g*np.sqrt(.5*(1+pan))
def hit(at,sig,g,pan=0.):
    i=int(at*SR); m=min(len(sig),n-i)
    if m>0: out[i:i+m,0]+=sig[:m]*g*np.sqrt(.5*(1-pan)); out[i:i+m,1]+=sig[:m]*g*np.sqrt(.5*(1+pan))
hood=up(R['hood']); openn=1-.93*smooth(.02,.8,hood); v=up(gauss(R['speed'],3)); air=np.clip(v/50,0,1.2); cut=up(np.where(np.abs(R['t']-TC)<.06,.35,1))
# desert air and the wind of flight: brighter and louder with airspeed
for ch,p in ((0,-.7),(1,.7)):
    gust=1+.35*slow(20+ch,.5); add(band(90,420,1+ch,-.4),0,p); add(band(120,600,3+ch,-.4)*gust*openn,.020,p); add(band(700,2200,5+ch,-.5)*gust*openn,.006,p)
    turb=1+.30*slow(30+ch,7.); add(band(60,350,7+ch,-.5)*turb*cut,1,p) if False else None
    add(band(50,300,9+ch,-.4)*air**1.5*turb*cut,.17,p); add(band(300,1400,11+ch,-.5)*air**1.8*turb*cut,.17,p); add(band(1400,6500,13+ch,-.4)*air**2.6*turb*cut,.11,p)
    w=band(850,1050,15+ch); add(w*air**4*(1+.4*slow(40+ch,2.)),.020,p)          # thin whistle in the dive
# muffled world under the hood, and a heartbeat
add(band(40,160,50,-.3)*(1-openn),.035)
for k in np.arange(.15,1.3,.21): q=np.arange(int(.16*SR))/SR; hit(k,np.sin(2*np.pi*(58-90*q)*q)*np.exp(-q*28)*(1-np.exp(-q*400)),.16*(1 if k<1 else .5))
# wingbeats: a soft pressure thump and a rush of feathers on each downstroke
ph,am=R['phase'],R['amp']; pt=up(ph); c=np.floor((pt-.5)/(2*np.pi)); beats=np.nonzero(np.diff(c)>0)[0]/SR; fe=band(350,3800,60,-.5); fl=band(60,190,61)
for b in beats:
    a=np.interp(b,R['t'],am)
    if a<.09 or b<4.9 or b>28.4: continue
    L=int(.17*SR); q=np.arange(L)/L; e=np.sin(np.pi*q**.7)**2; i=rng.integers(0,n-L)
    for p in (-.55,.55): hit(b+rng.normal()*.003,fe[i:i+L]*e*(.8+.2*np.sin(q*70)),.080*a,p)
    hit(b,fl[i:i+L]*e,.13*a)
# houbara wings, growing as the falcon closes
d=np.linalg.norm(R['hp']-R['eye'],axis=1)
for b in np.arange(16.3,TS+.5,.2):
    L=int(.12*SR); e=np.sin(np.pi*(np.arange(L)/L)**.6)**2; i=rng.integers(0,n-L); hit(b,(fe[i:i+L]+.8*fl[i:i+L])*e,.16/(1+.35*np.interp(b,R['t'],d) if b<TS else 1.2),.1)
# bells on the falcon's legs
def bell(f,g,at,p):
    L=int(.9*SR); q=np.arange(L)/SR; x=sum(a*np.sin(2*np.pi*f*r*q+k)*np.exp(-q*dc) for k,(r,a,dc) in enumerate([(1,1,7),(1.506,.6,10),(2.02,.45,14),(2.77,.3,19),(3.9,.2,30)])); hit(at,x*(1-np.exp(-q*3000)),g*float(np.interp(at,t,openn)),p)
def jingle(at,k,g,spread=.12):
    for j in range(k): s=rng.integers(2); bell((3150,3620)[s]*(1+rng.normal()*.004),g*rng.uniform(.4,1),at+abs(rng.normal())*spread,(-.25,.25)[s])
for at,k,g in ((.55,2,.02),(1.35,3,.022),(2.6,2,.012),(3.1,2,.012),(4.55,4,.022),(4.98,7,.034),(TS-.35,4,.02),(TS+.02,9,.036),(27.35,4,.024),(TT-.02,9,.036),(28.3,4,.018),(28.9,2,.012)): jingle(at,k,g)
for b in beats:
    if 5<b<28 and np.interp(b,R['t'],am)>.4: jingle(b,1,.008,.03)
# leather hood drawn off and put back
le=band(900,5200,70,-.4); cr=band(180,900,71,-.3)
for a,b,g in ((.92,1.65,.045),(29.05,29.6,.045)):
    q=np.clip((t-a)/(b-a),0,1); e=np.sin(np.pi*q)**1.5; add((le*(.6+.4*slow(72,14.))+1.3*cr)*e*np.clip(slow(73,18.)*.5+.7,0,2),g)
# push-off, strike, and landing
def thump(at,f,dec,g): L=int(.45*SR); q=np.arange(L)/SR; hit(at,np.sin(2*np.pi*(f*q+f*.5*(1-np.exp(-q*30))/30))*np.exp(-q*dec)*(1-np.exp(-q*900)),g)
def rustle(at,L,g,x,k=5.): m=int(L*SR); q=np.arange(m)/m; i=rng.integers(0,n-m); hit(at,x[i:i+m]*np.exp(-q*k)*(1-np.exp(-q*160)),g)
thump(4.99,75,18,.20); rustle(4.95,.35,.06,cr); thump(TS,62,11,.55); thump(TS+.015,140,26,.30); rustle(TS-.005,.22,.24,fe,7); rustle(TS+.05,.9,.10,fe,4); rustle(TS+.12,1.1,.05,le,3); thump(TT,80,20,.26); rustle(TT-.02,.4,.08,cr); rustle(TT+.05,.5,.05,fe)
for k in range(6): rustle(28.05+k*.09,.12,.03*(1-k/7),fe)
# finish: gentle room, fades, limiter
f=np.fft.rfftfreq(n,1/SR); ir=rng.normal(size=(n,2))*(np.exp(-t*5.5)*(t<1.6))[:,None]; w=np.stack([np.fft.irfft(np.fft.rfft(out[:,k])*np.fft.rfft(ir[:,k])/np.sqrt(1+(f/3500)**4),n) for k in (0,1)],1); out+=w*(.05*out.std()/(w.std()+1e-9))
out*=(smooth(0,.25,t)*(1-smooth(29.55,29.98,t)))[:,None]; out=np.tanh(out*1.55)*.89; print('@@ peak',np.abs(out).max().round(3),'rms by 3 s',[float(np.sqrt((out[k*SR:(k+3)*SR]**2).mean()).round(3)) for k in range(0,30,3)],'beats',len(beats))
wv=wave.open(sys.argv[-1],'wb'); wv.setnchannels(2); wv.setsampwidth(2); wv.setframerate(SR); wv.writeframes((out*32767).astype('<i2').tobytes()); wv.close()
