"""blender -b --factory-startup -P face.py : sculpts the falconer's face from smooth-blended shapes; writes build/face.npz
Head space: metres, origin between the eyes, y forward, z up."""
import sys,os; HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
import numpy as np
from world import nrm,smooth,vnoise
V=lambda *a:np.array(a,float)
def sph(p,c,r): return np.linalg.norm(p-c,axis=-1)-r
def ell(p,c,r): r=V(*r); q=(p-c)/r; k=np.linalg.norm(q,axis=-1); return k*(k-1)/(np.linalg.norm(q/r,axis=-1)+1e-9)
def cap(p,a,b,ra,rb): a,b=V(*a),V(*b); d=b-a; h=np.clip(((p-a)@d)/(d@d),0,1); return np.linalg.norm(p-a-h[...,None]*d,axis=-1)-(ra+(rb-ra)*h)
def un(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1); return b*(1-h)+a*h-k*h*(1-h)
def cut(a,b,k): return -un(-a,b,k)
EYE=V(.0315,.0655,0.)
def lids(X,Z):
    """elevation limits of the eye opening at azimuth X (radians from straight ahead, + = outer corner)"""
    s=np.clip(1-(np.abs(X-.03)/.86)**2.2,0,1); return .343*s**.72+.035*X,-.255*s**.82+.035*X
def head(p):
    q=p.copy(); q[...,0]=np.abs(q[...,0])                       # symmetric, then a little asymmetry below
    d=ell(q,V(0,-.018,.030),(.074,.094,.090)); d=un(d,ell(q,V(0,.012,-.038),(.061,.067,.083)),.03)
    d=un(d,cap(q,(.053,-.012,-.052),(.047,.012,-.080),.014,.013),.022); d=un(d,cap(q,(.047,.012,-.080),(.016,.062,-.106),.012,.013),.020); d=un(d,ell(q,V(0,.069,-.107),(.019,.013,.013)),.014)
    d=un(d,ell(q,V(.045,.044,-.026),(.0205,.023,.018)),.018)     # cheekbones
    d=un(d,cap(q,(.008,.0785,.0185),(.030,.0755,.0215),.0085,.0085),.012); d=un(d,cap(q,(.030,.0755,.0215),(.049,.055,.0155),.0085,.007),.012)   # brow
    d=cut(d,ell(q,V(.0315,.0905,-.0005),(.018,.0145,.0135)),.012)   # sockets
    d=cut(d,ell(q,V(.036,.093,-.047),(.013,.017,.023)),.021)          # hollow of the cheek
    d=un(d,cap(q,(0,.0800,.010),(0,.0950,-.014),.0062,.0068),.011); d=un(d,cap(q,(0,.0950,-.014),(0,.1040,-.0335),.0068,.0088),.006); d=un(d,ell(q,V(.0112,.0935,-.0375),(.0062,.0092,.0068)),.0055); d=un(d,cap(q,(0,.100,-.040),(0,.088,-.0445),.0045,.004),.004)
    d=cut(d,ell(q,V(.0062,.0965,-.0445),(.0032,.0058,.0040)),.002)
    d=un(d,ell(q,V(0,.0665,-.064),(.027,.0215,.021)),.014)           # muzzle
    d=cut(d,cap(q,(.0165,.0915,-.043),(.0285,.0825,-.060),.0014,.0014),.0075)     # smile line
    d=cut(d,cap(q,(0,.0915,-.0475),(0,.0925,-.0555),.0016,.0020),.004)
    d=un(d,cap(q,(.0035,.0862,-.0605),(.024,.0755,-.0652),.0042,.0014),.0035); d=un(d,cap(q,(0,.0850,-.0715),(.0215,.0755,-.0672),.0056,.0014),.0035)
    d=cut(d,cap(q,(0,.0925,-.0655),(.0262,.0790,-.0655),.0009,.0007),.0022); d=cut(d,ell(q,V(0,.0890,-.0835),(.013,.0055,.0045)),.007)
    e=q-EYE; r=np.linalg.norm(e,axis=-1)+1e-9; ball=r-.01345; d=un(d,ball,.0055)       # lids wrapped round the eyeball
    az=np.arctan2(e[...,0],e[...,1]); el=np.arcsin(np.clip(e[...,2]/r,-1,1)); up,lo=lids(az,el)
    d=np.where(e[...,1]>.004,cut(d,np.maximum(np.maximum(el-up,lo-el)*.0125,r-.0175),.0009),d)
    f=np.abs(el-(up+.26))*.0135; d=d+.0011*np.exp(-(f/.0011)**2)*(np.abs(az)<.9)*(e[...,1]>.003)*np.exp(-((r-.0135)/.003)**2)      # crease
    f=np.abs(el-(lo-.38-.15*np.abs(az)))*.0135; d=d+.0007*np.exp(-(f/.0016)**2)*(e[...,1]>.003)*np.exp(-((r-.0135)/.004)**2)
    d=un(d,cap(q,(0,-.016,-.085),(0,-.012,-.25),.051,.057),.022); d=un(d,cap(q,(.050,-.035,-.045),(.012,.008,-.205),.0105,.0085),.016); d=un(d,ell(q,V(0,.0185,-.150),(.009,.0095,.013)),.012)   # neck
    return d
def trace(c,D,far=.17,n=46,F=head):
    t=np.full(D.shape[:-1],far)
    for _ in range(n): t=np.maximum(t-.75*F(c+D*t[...,None]),.002)
    return c+D*t[...,None]
if __name__=='__main__':
    # rays towards the centre of the head; denser over the face
    n=265; a=np.linspace(-1,1,n); a=np.pi*(.32*a+.68*a**3); e=np.linspace(-1,1,n); e=np.interp(e,[-1,-.72,.62,1],np.radians([-62,-46,36,86])); A,E=np.meshgrid(a,e,indexing='ij'); D=np.stack([np.sin(A)*np.cos(E),np.cos(A)*np.cos(E),np.sin(E)],-1); C=V(0,.012,-.03); P=trace(C,D,.19)
    P[...,0]+=.0009*np.sin(P[...,2]*40)*np.clip(P[...,1]/.08,0,1)                       # nobody is perfectly symmetric
    x,y,z=P[...,0],P[...,1],P[...,2]; X=np.abs(x)
    lipz=-.0655; mw=np.clip(1-(X/.0255)**2.2,0,1); lip=smooth(0,1,1-np.abs(z-lipz-.0004)/(.0088*mw**.6+.0004))*(y>.06)*(X<.0255)
    beard=smooth(-.036,-.062,z+.42*(X-.030)*(X<.045)-.35*(X-.045).clip(0)-.0*y)*smooth(-.140,-.118,z-.35*(y-.05).clip(None,0))*(y>-.035); beard=np.maximum(beard,.85*np.exp(-((z+.0525-.10*X)/.0052)**2)*smooth(.030,.022,X)*(y>.06)*smooth(.001,.004,X)); beard=beard*(1-lip)*(1-.85*np.exp(-((z+.078)/.005)**2)*(X>.007)*(X<.022)); beard*=.75+.25*vnoise(x*160,z*160,3); beard=np.clip(beard,0,1)
    dark=np.exp(-(((X-.0315)/.019)**2+((z+.004)/.014)**2))*(y>.05); red=np.exp(-((X/.016)**2+((z+.034)/.014)**2))*(y>.08)+.7*np.exp(-(((X-.044)/.016)**2+((z+.028)/.014)**2))
    # hair roots: stubble, brows; direction and length per hair
    r=np.random.default_rng(8); f=P.reshape(-1,3); N_=np.cross(np.gradient(P,axis=0),np.gradient(P,axis=1)); N_=nrm(N_); N_*=np.sign((N_*D).sum(-1,keepdims=True)); ar=np.linalg.norm(np.cross(np.gradient(P,axis=0),np.gradient(P,axis=1)),axis=-1)
    def pick(w,k): w=(w*ar).ravel(); i=r.choice(len(w),k,p=w/w.sum()); return i
    i=pick(beard**1.5,6800); jit=r.normal(size=(len(i),3))*.0005; hp=f[i]+jit*[1,.2,1]; hd=nrm(N_.reshape(-1,3)[i]*.75+V(0,0,-.75)+r.normal(size=(len(i),3))*.25); hl=r.uniform(.0025,.0058,len(i)) * (1+.32*smooth(-.075,-.11,hp[:,2]))
    s=X; bz=.0225+.0050*np.sin(np.clip((X-.012)/.040,0,1)*2.3)-.0045*smooth(.038,.054,X); w=np.exp(-((z-bz)/(.0036*(1-.45*smooth(.03,.054,X))))**4)*smooth(.0085,.014,X)*smooth(.056,.047,X)*(y>.03)
    j=pick(w,1300); sg=np.sign(f[j,0]); u=np.clip((np.abs(f[j,0])-.012)/.04,0,1); bd=nrm(np.stack([sg*(.45+.6*u),0*u,.75-1.15*u],1)+N_.reshape(-1,3)[j]*.28+r.normal(size=(len(j),3))*.10); bl=r.uniform(.004,.0078,len(j))
    # upper and lower lashes from the lid edge
    lp,ld,ll=[],[],[]
    for sgn in (-1,1):
        for up,k in ((1,95),(0,45)):
            az=r.uniform(-.72,.80,k); el=lids(az,0)[0 if up else 1]; d=np.stack([sgn*np.sin(az)*np.cos(el),np.cos(az)*np.cos(el),np.sin(el)],1); lp.append(EYE*[sgn,1,1]+d*.0139); ld.append(nrm(np.stack([sgn*np.sin(az)*.9,np.cos(az),np.full(k,.35 if up else -.45)],1)+r.normal(size=(k,3))*.08)); ll.append(np.full(k,.0052 if up else .0028)*r.uniform(.7,1.1,k))
    # A slight rise at the corners of the mouth. Carry the stubble along.
    def smile(pts):
        x,y,z=pts[...,0],pts[...,1],pts[...,2]
        falloff = np.exp(-((np.abs(x)-.024)/.011)**2 - ((z+.065)/.015)**2)
        z += (.0015+.0005*np.sign(x))*falloff*smooth(.05,.07,y)
    smile(P)
    smile(hp)
    # Low-amplitude, non-repeating creases just under the eye corners.
    crow = np.exp(-((X-.048)/.009)**2 - ((z+.004)/.011)**2)*smooth(.038,.06,y)
    y -= .00034*crow*(.5+.5*np.cos(1700*(z+.34*X)))**3
    np.savez_compressed(HERE+'/../build/face.npz',P=P.astype(np.float32),mask=np.stack([beard,lip,np.clip(dark,0,1)+0*red],-1).astype(np.float32),red=red.astype(np.float32),sp=hp,sd=hd,sl=hl,bp=f[j]+N_.reshape(-1,3)[j]*.0002,bd=bd,bl=bl,lp=np.vstack(lp),ld=np.vstack(ld),ll=np.concatenate(ll)); print('@@ face',P.shape,P.min((0,1)).round(3),P.max((0,1)).round(3))
