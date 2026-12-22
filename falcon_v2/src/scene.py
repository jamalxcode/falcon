"""Procedural dune field, materials and scene assembly for Falcon v2."""
import sys,os; HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
from bl import *; from world import *; from film import R,G0,TS,TC,TL
from mathutils import Vector
rs=np.random.default_rng(11); T_=R['t']; sm=smooth
I3=np.broadcast_to(np.eye(3),(N,3,3))
mv=lambda M,v:np.einsum('nij,nj->ni',M,np.broadcast_to(np.asarray(v,float),(N,3)))
def axes(x,z):
    """rotation with columns x, z cross x, z"""
    x=nrm(x); y=nrm(np.cross(z,x)); return np.stack([x,y,np.cross(x,y)],-1)
# ------------------------------------------------------------------ materials
HAZE=(.50,.36,.255)
def haze(n,sh,L=2600.):
    d=n.n('ShaderNodeCameraData').outputs['View Distance']; f=n.m('SUBTRACT',1.,n.m('EXPONENT',n.m('MULTIPLY',d,-1/L)))
    inc=n.n('ShaderNodeNewGeometry').outputs['Incoming']; s=n.n('ShaderNodeVectorMath',{0:inc,1:tuple(-SUN)},operation='DOT_PRODUCT').outputs['Value']; w=n.m('POWER',n.m('MAXIMUM',s,0.),9.)
    e=n.n('ShaderNodeEmission',{0:n.mix(w,HAZE,(.95,.62,.35)),1:1.}); return n.n('ShaderNodeMixShader',{0:f,1:sh,2:e.outputs[0]}).outputs[0]
def m_sand():
    m,n=mat('sand'); P=n.n('ShaderNodeNewGeometry').outputs['Position']; d=n.n('ShaderNodeCameraData').outputs['View Distance']; x,y,z=n.xyz(P)
    big=n.noise(P,.05,4); mid=n.noise(P,1.3,4); c=n.mix(n.rng(big,.3,.7),(.52,.285,.135),(.63,.385,.20)); c=n.mix(n.m('MULTIPLY',n.rng(mid,.42,.7),.35),c,(.42,.215,.10))
    grain=n.n('ShaderNodeTexWhiteNoise',{'Vector':n.n('ShaderNodeVectorMath',{0:P,1:(900.,900.,900.)},operation='MULTIPLY').outputs[0]}).outputs[0]; near=n.rng(d,.5,6,1,0); c=n.mix(n.m('MULTIPLY',near,.35),c,n.mix(grain,(.30,.15,.07),(.80,.55,.33)))
    warp=n.scl(n.noise(P,.30,2),(2.0,0,0)); q=n.n('ShaderNodeVectorMath',{0:P,1:warp}).outputs[0]
    def rip(sc,dst): return n.n('ShaderNodeTexWave',{'Vector':q,'Scale':sc,'Distortion':dst,'Detail':2.,'Detail Scale':1.4},wave_type='BANDS',bands_direction='X',wave_profile='SIN').outputs['Fac']
    r1=n.m('MULTIPLY',rip(2.4,1.5),n.rng(d,18,70,1,0)); r2=n.m('MULTIPLY',rip(.30,1.6),n.rng(d,60,420,1,.1)); fl=n.attr('col'); k=n.xyz(fl)[0]
    b=n.bump(r2,.075,.5); b=n.bump(r1,n.m('MULTIPLY',.014,n.rng(n.noise(P,.22,3),.30,.62,.25,1.)),n.m('SUBTRACT',1.,n.m('MULTIPLY',k,.6)),b); b=n.bump(n.noise(P,55,3),.004,.5,b)
    c=n.mix(k,c,n.mix(n.rng(n.noise(P,6,5,.7),.4,.62),(.50,.31,.17),(.33,.20,.115)))
    n.out(haze(n,n.bsdf(c,.92,b,**{'Specular IOR Level':.15}))); return m
def m_plain(name,c,rough=.6,scale=80,amt=.25,bump=.001,hz=False,**k):
    m,n=mat(name); m.diffuse_color=(*c,1); P=n.n('ShaderNodeTexCoord').outputs['Object']; v=n.noise(P,scale,4,.6); s=n.bsdf(n.mix(n.m('MULTIPLY',v,1.),tuple(q*(1-amt) for q in c),tuple(min(1,q*(1+amt)) for q in c)),rough,n.bump(v,bump,.7),**k); n.out(haze(n,s) if hz else s); return m
def m_cloth(name,c,weave=900,dark=.75,rough=.85,check=None):
    m,n=mat(name); m.diffuse_color=(*c,1); P=n.n('ShaderNodeTexCoord').outputs['Object']; w=lambda d:n.n('ShaderNodeTexWave',{'Vector':P,'Scale':weave/20,'Distortion':.6,'Detail':1.},bands_direction=d).outputs['Fac']
    h=n.m('MULTIPLY',w('X'),w('Z')); col=n.mix(h,tuple(q*dark for q in c),c); col=n.mix(n.m('MULTIPLY',n.noise(P,7,3),.35),col,tuple(q*.72 for q in c))
    if check:
        k=n.m('MULTIPLY',n.rng(n.m('SINE',n.m('MULTIPLY',n.m('ADD',n.xyz(P)[0],n.xyz(P)[2]),210.)),.0,.5),n.rng(n.m('SINE',n.m('MULTIPLY',n.m('SUBTRACT',n.xyz(P)[1],n.xyz(P)[2]),210.)),.0,.5)); col=n.mix(n.m('MULTIPLY',k,.9),col,check)
    s=n.bsdf(col,rough,n.bump(h,.0006,.5,n.bump(n.noise(P,25,3),.004,.35)),**{'Sheen Weight':.25,'Specular IOR Level':.2}); tr=n.n('ShaderNodeBsdfTranslucent',{0:c}); n.out(n.n('ShaderNodeMixShader',{0:.16,1:s,2:tr.outputs[0]})); return m
def m_feather(name,base,bar,edge,nb=7,under=None,barw=.45,tip=None,inner=1.):
    """uv.x along the vane, uv.y across it (1 = leading side)"""
    m,n=mat(name); m.diffuse_color=(*base,1); u,v,_=n.xyz(n.n('ShaderNodeTexCoord').outputs['UV']); g=n.n('ShaderNodeNewGeometry'); rnd=n.n('ShaderNodeObjectInfo').outputs['Random']; q=n.m('ABSOLUTE',n.m('SUBTRACT',v,.5))
    wob=n.noise(n.n('ShaderNodeCombineXYZ',{0:n.m('MULTIPLY',u,9.),1:n.m('MULTIPLY',v,5.),2:n.m('MULTIPLY',rnd,40.)}).outputs[0],1.,3)
    c=n.mix(wob,tuple(k*.72 for k in base),tuple(k*1.25 for k in base))
    if nb: c=n.mix(n.m('MULTIPLY',n.rng(n.m('SINE',n.m('MULTIPLY',n.m('ADD',u,n.m('ADD',n.m('MULTIPLY',q,-.12),n.m('MULTIPLY',wob,.05))),6.283*nb)),1-2*barw,1-2*barw+.5),n.rng(v,.35+.5*inner,.2+.35*inner)),c,bar)
    if tip: c=n.mix(n.rng(u,.86,.95),c,tip)
    c=n.mix(n.m('MULTIPLY',n.m('MAXIMUM',n.rng(q,.36,.5),n.rng(u,.93,1.)),.8),c,edge)
    if under: c=n.mix(g.outputs['Backfacing'],c,n.mix(.35,under,c))
    c=n.mix(n.rng(q,.022,.012),c,(.30,.20,.12)); br=n.n('ShaderNodeTexWave',{'Vector':n.n('ShaderNodeCombineXYZ',{0:n.m('SUBTRACT',u,n.m('MULTIPLY',q,.55))}).outputs[0],'Scale':26.,'Distortion':.5}).outputs['Fac']
    c=n.mix(n.m('MULTIPLY',br,.22),c,tuple(k*.4 for k in base)); s=n.bsdf(c,.48,n.bump(br,.0005,.6),**{'Sheen Weight':.2,'Specular IOR Level':.35}); tr=n.n('ShaderNodeBsdfTranslucent',{0:n.mix(.5,c,(.6,.38,.2))}); n.out(n.n('ShaderNodeMixShader',{0:.20,1:s,2:tr.outputs[0]})); return m
def m_col(name,rough=.6,barb=True):
    m,n=mat(name); c=n.attr(); u,v,_=n.xyz(n.n('ShaderNodeTexCoord').outputs['UV']); w=n.n('ShaderNodeTexWave',{'Vector':n.n('ShaderNodeCombineXYZ',{0:n.m('SUBTRACT',u,n.m('MULTIPLY',n.m('ABSOLUTE',n.m('SUBTRACT',v,.5)),.6))}).outputs[0],'Scale':14.,'Distortion':.8}).outputs['Fac']
    s=n.bsdf(n.mix(n.m('MULTIPLY',w,.3),c,(0,0,0)),rough,n.bump(w,.0006,.5),**{'Sheen Weight':.2}) if barb else n.bsdf(c,rough); n.out(s); return m
# ------------------------------------------------------------------ desert
def desert(quick=False):
    def axis(dense,lo,hi,fine,g=1.045,mx=70.):
        """coordinates that are 'fine' apart inside the dense ranges and grow outside them"""
        x=[lo]
        while x[-1]<hi:
            d=min([max(a-x[-1],x[-1]-b,0) for a,b in dense]); x.append(x[-1]+min(mx,fine+d*(g-1)))
        return np.array(x)
    k=1.85 if quick else 1.
    x=axis([(-4,4),(12,26)],-7000,7000,.13*k,1.03); y=axis([(-3,9),(318,384)],-7000,7000,.15*k,1.03); X,Y=np.meshgrid(x,y,indexing='ij'); Z=height(X,Y)
    fl=1-sm(.5,1.15,np.hypot((X-22)/55,(Y-370)/130)); near=np.hypot(X,Y)
    for a,b in ((-.10,.06),(.10,.10)):   # footprints under the falconer and a trail behind him
        for i in range(14): cx=a*1.3+.05*np.sin(i); cy=b-.62*i-(.31 if a>0 else 0); q=np.hypot((X-cx)/.075,(Y-cy)/.16); s=q<2.2; Z[s]+=.028*np.exp(-((q[s]-1.25)/.3)**2)-.035*np.exp(-(q[s]/.9)**4)
    v=np.stack([X,Y,Z],-1).reshape(-1,3); print('@@ terrain verts',len(v),flush=True); obj(mesh('sand',v,grid_faces(len(x),len(y)),col=np.stack([fl.ravel(),0*fl.ravel(),0*fl.ravel()],1),mat=m_sand()))
def scatter_plants():
    M=m_plain('bush',(.20,.165,.085),.8,40,.4,.001,True); M2=m_plain('stone',(.27,.18,.115),.75,18,.35,.004,True); B=[]
    for k in range(5):
        P=[]
        for i in range(72):
            a=rs.uniform(0,6.283); e=rs.uniform(.25,1.45); L=rs.uniform(.25,.62); s=np.linspace(0,1,5)[:,None]; d=np.array([np.cos(a)*np.cos(e),np.sin(a)*np.cos(e),np.sin(e)]); C=np.r_[[[0,0,-.03]]]+d*s*L+rs.normal(size=3)*.10*s**2+[0,0,.07]*s*s
            P.append(loft(C,np.linspace(.006,.0014,5),np.linspace(.006,.0014,5),4))
            for j in range(3): q=C[2+j%3]; dd=nrm(d+rs.normal(size=3)*.6); P.append(loft(q+dd*np.linspace(0,1,3)[:,None]*L*.4,[.003,.002,.001],[.003,.002,.001],3))
        v,f,u,_=join(P); B.append(mesh(f'bush{k}',v,f,mat=M))
    S=[]
    for k in range(6):
        q=np.linspace(0,np.pi,9); a=np.linspace(0,6.283,14,endpoint=False); d=np.stack([np.outer(np.sin(q),np.cos(a)),np.outer(np.sin(q),np.sin(a)),np.outer(np.cos(q),np.ones(14))],-1).reshape(-1,3); r=1+.35*vnoise(d[:,0]*1.7+k*9,d[:,1]*1.7+d[:,2]*2.3,k); S.append(mesh(f'stone{k}',d*r[:,None]*[1,.75,.5],grid_faces(9,14,True),mat=M2))
    def put(ms,x,y,s,sink=0.):
        z=height(x,y)
        for a,b,c,q in zip(x,y,z,s): o=obj(ms[rs.integers(len(ms))]); o.rotation_mode='XYZ'; o.location=(a,b,c-sink*q); o.rotation_euler=(0,0,rs.uniform(0,6.3)); o.scale=(q,q,q*rs.uniform(.75,1.1))
    n=420; put(B,rs.normal(22,40,n),rs.uniform(225,520,n),rs.uniform(.5,1.7,n)); n=170; put(B,rs.uniform(-160,200,n),rs.uniform(-30,330,n),rs.uniform(.6,1.8,n))
    n=1500; put(S,rs.normal(20,9,n),rs.uniform(300,400,n),.012+.05*rs.random(n)**3,.2); n=700; put(S,rs.normal(22,45,n),rs.uniform(240,500,n),.05+.22*rs.random(n)**4,.2)
# ------------------------------------------------------------------ falconer
    # Flight threads through the gap near the toe of the dune.
    put(B, np.array([19.6,24.4,18.6,25.3,20.1]), np.array([312,315,317,320,321]), np.array([1.9,1.55,1.2,1.45,1.2]))
    put(S, np.array([19.1,19.5,24.0,24.5]), np.array([311.9,312.6,316.9,317.1]), np.array([1.2,.45,.90,.52]),.1)

def falconer():
    import bedouin
    bedouin.falconer(sys.modules[__name__],G0)

def build(quick=True):
    from camp import landmarks
    from birds import falcon, houbara
    import time
    bpy.ops.wm.read_factory_settings(use_empty=True)
    start = time.time()
    for fn in (lambda:desert(quick),scatter_plants,landmarks,falconer,falcon,houbara):
        fn()
        print(f'Built {fn.__name__} at {time.time()-start:.1f}s',flush=True)
    return bpy.context.scene
