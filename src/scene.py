"""Builds the whole scene and bakes the performance onto it. Film(res) -> object with .set(i)"""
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
    m,n=mat(name); P=n.n('ShaderNodeTexCoord').outputs['Object']; v=n.noise(P,scale,4,.6); s=n.bsdf(n.mix(n.m('MULTIPLY',v,1.),tuple(q*(1-amt) for q in c),tuple(min(1,q*(1+amt)) for q in c)),rough,n.bump(v,bump,.7),**k); n.out(haze(n,s) if hz else s); return m
def m_cloth(name,c,weave=900,dark=.75,rough=.85,check=None):
    m,n=mat(name); P=n.n('ShaderNodeTexCoord').outputs['Object']; w=lambda d:n.n('ShaderNodeTexWave',{'Vector':P,'Scale':weave/20,'Distortion':.6,'Detail':1.},bands_direction=d).outputs['Fac']
    h=n.m('MULTIPLY',w('X'),w('Z')); col=n.mix(h,tuple(q*dark for q in c),c); col=n.mix(n.m('MULTIPLY',n.noise(P,7,3),.35),col,tuple(q*.72 for q in c))
    if check:
        k=n.m('MULTIPLY',n.rng(n.m('SINE',n.m('MULTIPLY',n.m('ADD',n.xyz(P)[0],n.xyz(P)[2]),210.)),.0,.5),n.rng(n.m('SINE',n.m('MULTIPLY',n.m('SUBTRACT',n.xyz(P)[1],n.xyz(P)[2]),210.)),.0,.5)); col=n.mix(n.m('MULTIPLY',k,.9),col,check)
    s=n.bsdf(col,rough,n.bump(h,.0006,.5,n.bump(n.noise(P,25,3),.004,.35)),**{'Sheen Weight':.25,'Specular IOR Level':.2}); tr=n.n('ShaderNodeBsdfTranslucent',{0:c}); n.out(n.n('ShaderNodeMixShader',{0:.16,1:s,2:tr.outputs[0]})); return m
def m_feather(name,base,bar,edge,nb=7,under=None,barw=.45,tip=None,inner=1.):
    """uv.x along the vane, uv.y across it (1 = leading side)"""
    m,n=mat(name); u,v,_=n.xyz(n.n('ShaderNodeTexCoord').outputs['UV']); g=n.n('ShaderNodeNewGeometry'); rnd=n.n('ShaderNodeObjectInfo').outputs['Random']; q=n.m('ABSOLUTE',n.m('SUBTRACT',v,.5))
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
    k=2.2 if quick else 1.
    x=axis([(-4,4),(12,26)],-7000,7000,.13*k,1.03); y=axis([(-3,9),(318,384)],-7000,7000,.15*k,1.03); X,Y=np.meshgrid(x,y,indexing='ij'); Z=height(X,Y)
    fl=1-sm(.5,1.15,np.hypot((X-22)/55,(Y-370)/130)); near=np.hypot(X,Y)
    for a,b in ((-.10,.06),(.10,.10)):   # footprints under the falconer and a trail behind him
        for i in range(14): cx=a*1.3+.05*np.sin(i); cy=b-.62*i-(.31 if a>0 else 0); q=np.hypot((X-cx)/.075,(Y-cy)/.16); s=q<2.2; Z[s]+=.028*np.exp(-((q[s]-1.25)/.3)**2)-.035*np.exp(-(q[s]/.9)**4)
    v=np.stack([X,Y,Z],-1).reshape(-1,3); print('@@ terrain verts',len(v),flush=True); obj(mesh('sand',v,grid_faces(len(x),len(y)),col=np.stack([fl.ravel(),0*fl.ravel(),0*fl.ravel()],1),mat=m_sand()))
def scatter_plants():
    M=m_plain('bush',(.20,.165,.085),.8,40,.4,.001,True); M2=m_plain('stone',(.27,.18,.115),.75,18,.35,.004,True); B=[]
    for k in range(5):
        P=[]
        for i in range(130):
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
def falconer():
    import bedouin; root,hd,eyes=bedouin.falconer(sys.modules[__name__],G0); yaw=np.radians(14*sm(2.6,3.6,T_)*(1-sm(5.,6.2,T_))+9*sm(26.5,27.8,T_)); pit=np.radians(-2+2.*np.sin(T_*.9)-3*sm(27.2,28.2,T_)); c,q=np.cos(yaw),np.sin(yaw); f=np.stack([-q*np.cos(pit),c*np.cos(pit),np.sin(pit)],1); M=frame(f); anim(hd,np.broadcast_to(bedouin.HF,(N,3)),M)
    near=np.maximum(sm(2.4,2.7,T_)*(1-sm(5.5,6.2,T_)),sm(24,25,T_))[:,None]; bird=R['eye']-[0,0,G0-.02]-bedouin.HF
    for k,o in zip((-1,1),eyes): e=np.array([k*.0315,.0655,0]); g=nrm(np.einsum('nji,nj->ni',M,bird)-e); g=nrm(g*near+np.array([.05,1,.02])*(1-near)); g=nrm(g*[.8,1,.7]); anim(o,np.broadcast_to(e,(N,3)),frame(g))
# ------------------------------------------------------------------ wings
def vane(name,m,lead=.32,tail=.68,tipr=.5,curl=.06,mirror=False,nu=22,nv=9,cap=None):
    s=np.linspace(0,1,nu); s=s if cap is None else 1-(1-s)**1.6; w=np.linspace(-1,1,nv); p=np.clip(s/.10,0,1)**.6*np.clip((1-s)/(1-tipr*.55-.15),0,1)**.52; p=np.minimum(p,1); p[-1]=.02
    if cap: p=np.clip(s/.10,0,1)**.6*np.sqrt(np.clip(1-(np.clip(s-1+cap,0,1)/cap)**2,0,1)); p[-1]=.01        # a properly round end
    y=np.where(w>0,w*lead,w*tail)[None]*p[:,None]*(1+.03*np.sin(s*23)[:,None]*np.abs(w)[None]); z=-curl*s[:,None]**2-.10*(w[None]**2)*p[:,None]; x=np.repeat(s[:,None],nv,1)-(.05 if cap is None else 0.)*np.abs(w)[None]*p[:,None]
    v=np.stack([x,y,z],-1).reshape(-1,3); f=grid_faces(nu,nv)[:,::-1]
    if mirror: v[:,1]*=-1; f=f[:,::-1]
    return mesh(name,v,f,np.stack([x,np.repeat(w[None]*.5+.5,nu,0)],-1).reshape(-1,2),mat=m)
KR=16                                                     # ribs along each wing
def wing(name,par,side,El,lag,F,shoulder,scale,mats,sweep=0.,vis=None,HP=None):
    """One continuous wing. Sixteen ribs follow a smooth leading edge from inside the body to the tip; a skinned, feathered surface
    bends with them, and every flight feather is seated on the same ribs, so nothing can part at the joints."""
    r=np.radians; ez=np.array([0,1.,0]); HP=R['phase'] if HP is None else HP
    mixf=lambda o,c:r(o)*(1-F)+r(c)*F; e1,e2,e3=El,El*.92,El*.74+lag
    D=lambda a,el:(np.cos(a)[...,None]*np.stack([side*np.cos(el),0*el,np.sin(el)],-1)+np.sin(a)[...,None]*ez)
    L=scale*np.array([.125,.165,.105]); Sh=np.broadcast_to(np.asarray(shoulder,float),(N,3)); E=Sh+D(mixf(-14,-74)+sweep,e1)*L[0]; Wr=E+D(mixf(36,64)+sweep,e2)*L[1]; Tp=Wr+D(mixf(-6,-80)+sweep,e3)*L[2]
    root=Sh*np.array([.10,1,1])+[0,-.085*scale,-.030*scale]; m1=Sh*.5+Wr*.5+(E-(Sh+Wr)*.5)*.30         # the fold of skin between shoulder and wrist keeps this edge nearly straight
    # smooth curve through root, shoulder, forearm, wrist, tip
    kn=np.array([0,.16,.40,.66,1.]); pts=np.stack([root,Sh,m1,Wr,Tp],1); U=np.linspace(0,1,81); w=np.stack([np.interp(U,kn,np.eye(5)[k]) for k in range(5)],1); w=gauss(np.vstack([2*w[:1]-w[1:25][::-1],w,2*w[-1:]-w[-25:-1][::-1]]),5.)[24:-24]; w/=w.sum(1,keepdims=True)
    curve=np.einsum('uk,nkj->nuj',w,pts); ang=np.stack([np.interp(U,[0,.2,.5,.8,1],v) for v in np.eye(5)],1); ang=gauss(np.pad(ang,((24,24),(0,0)),'edge'),5.)[24:-24]
    el=np.einsum('uk,nk->nu',ang,np.stack([El*.45,e1,e2,e3,e3],1)); caz=np.einsum('uk,nk->nu',ang,np.stack([mixf(-93,-95),mixf(-92,-95),mixf(-88,-94),mixf(-70,-93),mixf(-34,-91)],1))+np.reshape(sweep*np.ones(N),(N,1))
    def at(u):
        """position, chord direction and normal at span position u"""
        x=np.clip(u,0,1)*80; k=min(int(x),79); f=x-k; g=lambda a:a[:,k]*(1-f)+a[:,k+1]*f; e=g(el); a=g(caz); n_=np.stack([-side*np.sin(e),0*e,np.cos(e)],1); return g(curve),D(a,e),n_,e
    # ---- skin: a rounded aerofoil carrying overlapping rows of small feathers, above and below
    span=L.sum()*1.0+.05*scale; dk=span/(KR-1)
    def chord(u): return scale*np.interp(u,[0,.15,.45,.68,.88,1],[.085,.092,.084,.062,.034,.012])
    def thick(u): return scale*np.interp(u,[0,.2,.45,.7,1],[.017,.0135,.0095,.0062,.0022])
    def surf(u,c,up):
        """u along the span, c 0..1 back from the leading edge -> rest position"""
        t=thick(u)*np.sqrt(np.clip(c,0,1)*3.2).clip(0,1)*(1-.80*smooth(.25,1.,c)); return np.stack([side*u*span,-c*chord(u)+.004*scale*np.sin(np.pi*c),(t if up else -.62*t)],-1)
    uu,cc=np.meshgrid(np.linspace(0,1,40),np.linspace(0,1,16),indexing='ij'); t1,t2=np.array(mats['tone']),np.array(mats['edge']); u1,u2=np.array(mats['under']),np.array(mats['spot']); parts=[]
    for up in (True,False):
        P=surf(uu,cc,up); parts.append((P.reshape(-1,3),grid_faces(40,16),np.zeros((640,2)),np.full((640,3),t1*.7 if up else u1*.8)))
    rows=[(-.04,.16,54),(.01,.17,52),(.06,.19,50),(.12,.22,47),(.19,.27,43),(.28,.34,38),(.39,.46,33),(.53,.66,27)]
    for up in (True,False):
        for ri,(c0,ln,cnt) in enumerate(rows):
            for q in range(cnt):
                u0=(q+.5*(ri%2)+.25+rs.normal()*.13)/cnt; ss=np.linspace(0,1,7); ww=np.linspace(-1,1,5); prof=np.sqrt(np.clip(1-(np.abs(ss-.42)/.60)**3.2,0,1)); hw=(.80+rs.normal()*.09)/cnt; ln_=ln*(1+rs.normal()*.10); lean=rs.normal()*.22/cnt
                sk=(.10+.55*np.clip((u0-.6)/.4,0,1))*.0; us=np.clip(u0+hw*prof[:,None]*ww[None]+lean*ss[:,None],0,1.0); cs=c0+rs.normal()*.012+ln_*ss[:,None]*np.ones((1,5)); neg=cs<0
                P=surf(us,np.abs(cs),up); P[...,2]=np.where(neg,-P[...,2]*.6,P[...,2]); sg=1 if up else -1; lift=scale*(.0007+.0013*ss[:,None]**1.3+.0004*rs.random())-scale*.0009*ww[None]**2*prof[:,None]; P[...,2]+=sg*lift; P[...,1]-=scale*.012*np.clip(cs-1,0,1); P[...,2]-=0 if up else scale*.017*smooth(.25,.9,cs)      # the lining stays below the flight feathers
                y=np.abs(ww)[None]*np.ones((7,1)); x=np.repeat(ss[:,None],5,1); rim=.62*np.clip(np.maximum((y-.70)/.30,(x-.84)/.16),0,1)**1.3*(x>.2); tone=1+rs.normal()*.17
                if up: c=t1*(1-rim[...,None])*tone+t2*rim[...,None]; c=c*(1-.45*np.exp(-(y/.12)**2))[...,None]
                else: b=np.exp(-((x-.62)/.17)**2-(y/.42)**2)[...,None]; c=u1*(1-b)*tone+u2*b
                f=grid_faces(7,5); f=f if (side>0)!=up else f[:,::-1]; parts.append((P.reshape(-1,3),f,np.stack([x,np.repeat(ww[None]*.5+.5,7,0)],-1).reshape(-1,2),c.reshape(-1,3)))
    v,f,u,c=join(parts); me=mesh(name+'skin',v,f,u,c,mats['skin']); o=obj(me,parent=par)
    arm=bpy.data.armatures.new(name+'ribs'); ao=obj(arm,parent=par); bpy.context.view_layer.objects.active=ao; bpy.ops.object.mode_set(mode='EDIT')
    for k in range(KR): b=arm.edit_bones.new(f'r{k}'); b.head=(side*k*dk,0,0); b.tail=(side*k*dk,.01,0); b.roll=0
    bpy.ops.object.mode_set(mode='OBJECT'); x=np.clip(side*v[:,0]/dk,0,KR-1); k0=np.minimum(x.astype(int),KR-2); f1=x-k0; 
    for k in range(KR):
        g=o.vertex_groups.new(name=f'r{k}'); wt=np.where(k0==k,1-f1,np.where(k0+1==k,f1,0))
        for val in np.unique(np.round(wt[wt>1e-4],2)): 
            if val>0: g.add(np.nonzero(np.round(wt,2)==val)[0].tolist(),float(val),'REPLACE')
    md=o.modifiers.new('a','ARMATURE'); md.object=ao
    for k in range(KR):
        p,ch,n_,_=at(k/(KR-1)); Y=-ch; Z=n_; M=np.stack([np.cross(Y,Z),Y,Z],-1); qn=quat(M); ao.pose.bones[f'r{k}'].rotation_mode='QUATERNION'; pth=f'pose.bones["r{k}"].'
        for a in range(3): fc(ao,pth+'location',a,p[:,a]-(side*k*dk if a==0 else 0))
        for a in range(4): fc(ao,pth+'rotation_quaternion',a,qn[:,a])
    if vis is not None: hide(o,vis)
    # ---- flight feathers, all seated under the same surface
    Mp=vane(name+'prim',mats['prim'],.060,.125,1.05,.05,side<0,44,11,.20); Ms=vane(name+'sec',mats['sec'],.15,.20,1.25,.07,side<0,44,13,.24)
    def feather(me,u,back,az,ln,off):
        p,ch,n_,e=at(u); nn=n_; p=p+ch*(back*scale)+nn*(off*scale); x_=D(np.maximum(az+sweep,r(-104)),e); x_=nrm(x_-nn*(.05*np.sin(HP))[:,None]); y_=np.cross(nn,x_)*side; z_=nrm(nn-y_*.09); q=obj(me,parent=par); anim(q,p,axes(x_,z_),(ln*scale,)*3)
        if vis is not None: hide(q,vis)
    for k in range(10): q=k/9; feather(Mp,.655+.315*q,.020-.012*q,mixf(-78+68*q**1.1,-93+7*q),.215+.105*np.sin(np.pi*.5*min(1,q*1.1))-.02*(q>.95),-.0010-.0010*(9-k))
    for k in range(19): q=k/18; feather(Ms,.07+.585*q,.040-.018*q,mixf(-97+19*q**1.6,-98+5*q),.150+.050*q**1.5,-.0030-.0007*(18-k)-.0010*9)
# ------------------------------------------------------------------ falcon
def rootanim(name,P,M): o=obj(None,name); anim(o,P,M); return o
PERCHED=np.maximum(R['perchL'],sm(27.72,27.98,T_)); GRIP=R['grip']; LOOK=sm(9.0,9.6,T_)*(1-sm(10.7,11.3,T_))     # the glance along the left wing: neck stretched up, wing raised
def foot_at(sd):
    """ball of the foot in the body frame: tucked, carrying, thrown forward, or standing on the cuff"""
    tuck=np.array([sd*.040,-.12,-.215]); carry=np.array([sd*.044,.270,-.228]); thr=np.array([sd*.046,.305,-.191]); r_=R['reach'][:,None]; p=np.where(r_<.62,tuck+(carry-tuck)*(r_/.62),carry+(thr-carry)*((r_-.62)/.38))
    pw=np.broadcast_to([-.27+sd*.034,.350,G0-.02+1.226+.079],(N,3)); pl=np.einsum('nji,nj->ni',R['body'],pw-R['eye']); p=p*(1-PERCHED[:,None])+pl*PERCHED[:,None]; p[:,2]+=.010*np.sin(R['phase'])*R['amp']*(1-PERCHED); return p
def falcon():
    body=rootanim('body',R['eye'],R['body']); head=rootanim('head',R['eye'],R['head'])
    ph,a,F=R['phase'],R['amp'],R['fold']; El=.18+.62*a*np.cos(ph)-.10*a-.25*F+.25*R['flare']+.16*LOOK; lag=.32*a*np.sin(ph); sw=np.radians(16*a*(-np.sin(ph)*.35-np.cos(ph)*.8)+20*R['flare']+6*(1-F))
    mats=dict(prim=m_feather('prim',(.095,.060,.038),(.42,.29,.18),(.40,.29,.19),9,(.55,.44,.32),.42),sec=m_feather('sec',(.110,.068,.041),(.36,.24,.145),(.50,.37,.24),6,(.55,.44,.32),.35),skin=m_col('wingskin'),tone=(.115,.066,.036),edge=(.46,.30,.165),under=(.62,.53,.40),spot=(.13,.08,.045))
    vis=~(((T_<4.4)|(T_>28.9)))
    for s in (-1,1): wing('WL' if s<0 else 'WR',body,s,El+.03*s*R['bank'],lag,F,np.stack([np.full(N,s*.066),.066-.02*LOOK,-.086-.075*LOOK],1),1.,mats,sw,vis)
    # breast and back: cream with brown drops in front, brown behind
    def trunk(u,a): u=np.asarray(u); q=np.interp(u,[0,.08,.25,.5,.75,.92,1],[.0008,.034,.060,.074,.060,.034,.010]); return np.stack([q*1.05*np.cos(a),.062-.367*u,q*np.sin(a)],-1)
    def bc(u,a,x,y): top=(np.sin(a)>.25)[:,None]; q=np.abs(y-.5)*2; d=np.exp(-((x-.70)/.15)**2-(q/.40)**2)[:,None]; rim=np.clip(np.maximum((q-.6)/.4,(x-.8)/.2),0,1)[:,None]; return np.where(top,np.array([.115,.066,.036])*(1-rim)+np.array([.46,.30,.165])*rim,np.array([.70,.62,.48])*(1-d)+np.array([.13,.08,.045])*d)
    uu,aa=np.meshgrid(np.linspace(0,1,20),np.linspace(0,2*np.pi,24,endpoint=False),indexing='ij'); core=((trunk(uu,aa)*[.95,1,.95]).reshape(-1,3),grid_faces(20,24,True),np.zeros((480,2)),np.full((480,3),(.35,.28,.2))); v,f,u,c=join([core,shingle(trunk,30,28,.075,.028,.0040,bc,6,0.,.98)])
    o=obj(mesh('trunk',v,f,u,c,m_col('trunk')),parent=body); up_=np.maximum(sm(5.2,4.9,T_),sm(27.7,28.1,T_)); a=np.radians(12+52*up_); anim(o,np.stack([0*a,-.045-.012*up_+.004*sm(27.7,28.1,T_),-.112-.040*up_-.075*LOOK],1),frame(np.stack([0*a,np.cos(a),np.sin(a)],1)))
    for k in range(12): q=(k-5.5)*.045; tl=obj(vane(f'tail{k}',mats['sec'],.075,.075,.85,.03,False,20,7),parent=o); tl.location=(np.sin(q)*.03,-.27,.004+.0012*abs(k-5.5)); tl.scale=(.17,)*3; tl.rotation_mode='XYZ'; tl.rotation_euler=(0,0,-np.pi/2+q*2.2)
    # beak, seen soft at the bottom of the view
    m,n=mat('beak'); y=n.xyz(n.n('ShaderNodeTexCoord').outputs['UV'])[0]; n.out(n.bsdf(n.mix(n.rng(y,.02,.16),(.30,.20,.05),n.mix(n.rng(y,.4,.95),(.085,.095,.11),(.012,.013,.017))),.6))
    s=np.linspace(0,1,22); C=np.stack([0*s,.006+.034*s-.005*s**4,-.0150-.0035*s-.012*s**3.2],1); v,f,u=loft(C,  .0056*(1-s**2.2)+.0004,.0050*(1-s**2.6)+.0004,24); obj(mesh('beak',v,f,u,mat=m),parent=head)
    # legs and feet
    yel=m_plain('footskin',(.62,.40,.055),.42,260,.35,.0009); blk=m_plain('claw',(.012,.011,.012),.18,90,.3,.0002); lea=m_plain('leather',(.17,.075,.030),.6,120,.3,.0008); brs,n=mat('brass'); n.out(n.bsdf((.78,.53,.20),.24,Metallic=1.)); fea=m_col('trouser')
    g=R['grip']; cap=np.clip; perch=PERCHED
    def seg(par,a,b,ra,rb,m,vis=None):
        v,f,u=capsule((0,0,0),(1.,0,0),ra,rb,16,7); return v,f,u
    for sd in (-1,1):
        p=foot_at(sd); r_=R['reach'][:,None]
        air=np.minimum(r_[:,0]/.62,1)*(1-perch); hip=np.stack([np.full(N,sd*.045),-.045+0*g,-.215-.075*air*(1-g)+.020*air*g],1); hip=hip*(1-perch[:,None])+np.stack([np.full(N,sd*.040),np.where(T_<15,-.095,-.015),np.full(N,-.235)],1)*perch[:,None]; ank=p+np.stack([0*g,-.030-.026*air*(1-g)-.026*air*g,.052-.076*air*(1-g)-.006*air*g],1)
        # foot frame: x sideways, y forward, z up in the body frame; pitches up when thrown at the prey
        pit=np.where(perch>.5,0,(np.radians(58)*(1-g)-np.radians(5)*g)*(1-perch)); up=np.broadcast_to([0,0,1.],(N,3)); fw=np.stack([np.full(N,sd*.10),np.cos(pit),np.sin(pit)],1); fw=nrm(fw)
        ff=frame(fw,up=np.stack([sd*.47*g,0*g,np.ones(N)],1))       # closed feet tilt outwards to sit on a rounded back or cuff
        foot=obj(None,f'foot{sd}',body); anim(foot,p,ff)
        def bone_anim(mesh_,A,B,ref=(0,0,1.)): o=obj(mesh_,parent=body); d=B-A; anim(o,A,axes(d,np.broadcast_to(np.asarray(ref,float)+[0,.3,0],(N,3)))); return o
        v,f,u=capsule((0,0,0),(.060,0,0),.0068,.0064,18,7); bone_anim(mesh('tars',v,f,u,mat=yel),p+np.array([0,-.004,.004]),ank)
        for k in range(9): v,f,u=loft(np.array([[.004+k*.006,0,.0003],[.0072+k*.006,0,.0010],[.0098+k*.006,0,.0004]]),[.0066,.0072,.0066],[.0066,.0072,.0066],16); bone_anim(mesh('scute',v,f,u,mat=yel),p+np.array([0,-.004,.004]),ank)
        def tr(u,a): u=np.asarray(u); q=.0065+.0105*np.sin(np.pi*np.clip(u,0,1)**.8)*(.5+.5*(1-u))+.004; q=q*np.sqrt(np.clip(u*9+.003,0,1)); return np.stack([(1-u)*.17-.01*(1-u)*0,q*np.cos(a),q*np.sin(a)],-1)
        def tc(u,a,x,y): q=np.abs(y-.5); c=np.array([.66,.56,.43])*(1-.0*u[:,None]); return np.where(((q<.10)&(x>.35)&(x<.92))[:,None],[.10,.065,.042],c)*(1-.25*(x<.3))[:,None]
        o=bone_anim(mesh('trouser',*(lambda P:(P[0],P[1],P[2],P[3]))(shingle(tr,15,13,.17,.075,.0035,tc,3)),mat=fea),ank,hip+0.)
        v,f,u=loft(np.stack([np.linspace(0,.16,9),0*np.arange(9),0*np.arange(9)],1),.005+.007*np.sin(np.linspace(.1,1,9)*3),.005+.007*np.sin(np.linspace(.1,1,9)*3),16); bone_anim(mesh('shank',v,f,u,mat=m_plain('shank',(.5,.42,.32),.9,90,.2,.001) if sd<0 else bpy.data.materials['shank']),ank,hip)
        for az,ln,nseg,w in ((4,.056,4,1.),(-34*sd,.040,3,1.02),(40*sd,.044,3,.92),(180-8*sd,.026,2,1.1)):   # toes: mid, inner, outer, hind
            a=np.radians(-az); d0=np.array([np.sin(a),np.cos(a),0.]); A=np.broadcast_to(d0*.006,(N,3)).copy(); base=np.radians(22)*(1-g)+np.radians(20)*g; bend=np.radians(-(7+13*g)*(4/ (nseg+1))**.6); ang=base.copy(); l=ln/nseg
            for k in range(nseg+1):
                claw=k==nseg; ang=ang-np.radians(24)*g*claw; ll=.027*w if claw else l; dirv=d0*np.cos(ang)[:,None]+np.array([0,0,1.])*np.sin(ang)[:,None]; zz=-d0*np.sin(ang)[:,None]+np.array([0,0,1.])*np.cos(ang)[:,None]
                if claw: q=np.linspace(0,1,14); v,f,u=loft(np.stack([ll*np.sin(q*1.25)/.95,0*q,-ll*.62*(1-np.cos(q*1.45))],1),.0036*w*(1-q**1.25)+.0002,.0042*w*(1-q**1.2)+.0002,14,side=(0,1.,0)); mm=blk
                else:
                    ra=.0060*w*(1-.10*k); P=[capsule((0,0,0),(ll,0,0),ra*.90,ra*.84,16,7),capsule((-.0012,0,0),(.0012,0,0),ra*1.06,ra*1.06,16,7),capsule((ll*.45,0,-ra*.55),(ll*.62,0,-ra*.55),ra*.80,ra*.76,12,6)]+[loft(np.array([[ll*q-.0012,0,.0003],[ll*q,0,.0009],[ll*q+.0013,0,.0003]]),[ra*.90,ra*.97,ra*.90],[ra*.93,ra*1.0,ra*.93],14) for q in (.15,.38,.61,.84)]; v,f,u,_=join(P); mm=yel
                o=obj(mesh('toe',v,f,u,mat=mm),parent=foot); anim(o,A,axes(dirv,zz)); A=A+dirv*ll; ang=ang+bend
        # jess and bell
        a=np.linspace(0,2*np.pi,25); v,f,u=loft(np.stack([.030+0*a,.0082*np.cos(a),.0082*np.sin(a)],1),.0060,.0010,8,side=(1.,0,0)); bone_anim(mesh('anklet',v,f,u,mat=lea),p,ank)
        wind=(np.clip(R['speed']/25,0,1))[:,None]; st=np.stack([.012*np.sin(T_*23+sd),-.02-.85*wind[:,0],-1+.75*wind[:,0]+.10*np.sin(T_*31+sd)],1); st=np.einsum('nij,nj->ni',np.eye(3)[None].repeat(N,0),nrm(st)); q=np.linspace(0,1,12); v,f,u=loft(np.stack([q*.15,0*q,.008*np.sin(q*5)],1),.0032,.0008,8,side=(0,1.,0)); o=obj(mesh('jess',v,f,u,mat=lea),parent=body); j0=p+np.array([0,-.018,.026]); anim(o,j0,axes(st,np.broadcast_to([1.,0,.1],(N,3))))
        v,f,u=capsule((0,-.0005,0),(0,.0005,0),.0082,.0082,24,10); o=obj(mesh('bell',v,f,u,mat=brs),parent=body); anim(o,ank+np.array([sd*.013,-.006,-.018]),I3)
    # hood: stiff leather dome that starts over the eyes and is drawn up and away
    h=R['hood']; q=np.linspace(0,np.pi*.80,26); a=np.linspace(0,2*np.pi,48,endpoint=False); v=np.stack([np.outer(np.sin(q),np.cos(a))*.030,np.outer(np.sin(q),np.sin(a))*.036-.004,np.outer(np.cos(q),np.ones(48))*.030+.001],-1); slot=np.exp(-((a-np.pi/2)/.42)**2)[None]*np.clip((q[:,None]-1.55)/.6,0,1); v[...,2]+=slot*.012; o=obj(mesh('hood',v.reshape(-1,3),grid_faces(26,48,True),mat=lea),parent=head)
    P=np.stack([.03*(1-h),.10*(1-h)**1.3,.34*(1-h)**1.25],1); anim(o,P,frame(np.stack([0*h,np.cos((1-h)*.9),np.sin((1-h)*.9)],1))); hide(o,h>.02); m_=o.modifiers.new('s','SOLIDIFY'); m_.thickness=.0014; m_.offset=1
    # the falconer's right hand holds the hood by its plume
    d=np.load(f'{HERE}/../build/man_hands.npz'); k=obj(mesh('hand',d['hand_v'],d['hand_f'],mat=bpy.data.materials['skin']),parent=o); k.location=(.0,-.075,.085); k.rotation_mode='XYZ'; k.rotation_euler=(-.7,0,0); hide(k,(h<.97)&(h>.02))
    v,f,u=capsule((0,-.052,-.055),(0,-.30,.16),.036,.060,24,8); k2=obj(mesh('sleeve',v,f,u,mat=bpy.data.materials['thobe']),parent=k); hide(k2,(h<.97)&(h>.02))
# ------------------------------------------------------------------ houbara
HPH=np.cumsum(np.where(T_<TS+.35,5.0,0.0))/FPS*2*np.pi
def houbara():
    i0=int(TS*FPS)+1; caught=T_>=TS; P=R['hp'].copy(); fl=R['hfly']; f=R['hf']+np.stack([0*fl,0*fl,(1-fl)*.12],1); M=frame(f)
    lim=frame(mv(R['body'],[0,.995,-.09]),up=R['body'][:,:,2]); lim2=frame(np.broadcast_to([-.12,.10,-1.],(N,3)),up=(1.,0,0))
    mid=.5*(foot_at(-1)+foot_at(1)); e=sm(27.62,28.0,T_)[:,None]; free=np.array([0,.270,-.228]); mid=np.where(T_[:,None]>27.7,free,mid)
    held=R['eye']+mv(R['body'],mid)-np.einsum('nij,j->ni',lim,np.array([0,.02,.092]))          # both feet rest on the rounded back
    P=P+(held-P)*sm(TS-.22,TS-.01,T_)[:,None]; end=np.array([-.415,.40,G0+1.08]); P=np.where(caught[:,None],held*(1-e)+end*e,P); M=np.where(caught[:,None,None],lim,M)
    q1,q2=quat(lim),quat(lim2); q2=q2*np.sign((q1*q2).sum(1,keepdims=True)+1e-9); qm=q1*(1-e)+q2*e; qm/=np.linalg.norm(qm,axis=1,keepdims=True); w_,x_,y_,z_=qm.T; Q=np.stack([np.stack([1-2*(y_*y_+z_*z_),2*(x_*y_-z_*w_),2*(x_*z_+y_*w_)],1),np.stack([2*(x_*y_+z_*w_),1-2*(x_*x_+z_*z_),2*(y_*z_-x_*w_)],1),np.stack([2*(x_*z_-y_*w_),2*(y_*z_+x_*w_),1-2*(x_*x_+y_*y_)],1)],1); M=np.where((T_>27.6)[:,None,None],Q,M)
    root=rootanim('houb',P,M); mm=m_col('plumage')
    # torso along +y (head end), about 62 cm long without the neck
    ys=np.array([.0,.06,.15,.30,.48,.65,.82,1.]); rr=np.array([.030,.055,.080,.098,.097,.080,.050,.016]); zz=np.array([.045,.032,.015,.0,-.004,.004,.014,.022])
    def torso(u,a): r=np.interp(u,ys,rr); return np.stack([r*.95*np.cos(a),.19-.44*u,np.interp(u,ys,zz)+r*.92*np.sin(a)],-1)
    def tc(u,a,x,y):
        top=sm(-.35,.15,np.sin(a)); q=np.abs(y-.5); back=np.array([.60,.40,.21]); c=back*(1-top[:,None]*0)*top[:,None]+np.array([.80,.76,.68])*(1-top[:,None]); ch=np.exp(-((x-.62-.3*q)/.10)**2)*top; ver=.5+.5*np.sin(x*60+q*40); return c*(1-.65*ch-.12*ver*top)[:,None]
    uu,aa=np.meshgrid(np.linspace(0,1,24),np.linspace(0,2*np.pi,28,endpoint=False),indexing='ij'); v=torso(uu,aa); v=(v-[0,0,.0])*[.97,1,.97]; sk=(v.reshape(-1,3),grid_faces(24,28,True),np.zeros((24*28,2)),np.full((24*28,3),(.45,.33,.2)))
    tail=[]
    for i in range(12):
        a=(i-5.5)*.075; s=np.linspace(0,1,8); w=np.linspace(-1,1,5); y=-.20-.20*s[:,None]*np.cos(a)+0*w; x=np.sin(a)*(.05+.2*s[:,None])+w*.021*np.sin(np.clip(s*1.1+.15,0,1)*2.6)[:,None]; z=.03+.0012*i*(1 if i<6 else -1)-.01*s[:,None]*abs(a)*4+0*w; X=np.repeat(s[:,None],5,1); bars=np.exp(-((X-.45)/.05)**2)+np.exp(-((X-.80)/.05)**2); c=np.array([.50,.33,.18])*(1-.75*bars[...,None])+(X>.93)[...,None]*.25; tail.append((np.stack([x,y,z],-1).reshape(-1,3),grid_faces(8,5),np.stack([X,w[None].repeat(8,0)*.5+.5],-1).reshape(-1,2),c.reshape(-1,3)))
    v,f_,u,c=join([sk,shingle(torso,24,24,.115,.034,.0045,tc,1)]+tail); obj(mesh('torso',v,f_,u,c,mm),parent=root)
    # neck and head with three poses: stretched in flight, raised on the ground, hanging when carried
    q=np.linspace(0,1,14)
    poses=[np.stack([0*q,.15+.27*q,.035+.025*np.sin(q*np.pi)+.015*q],1),np.stack([0*q,.15+.10*np.sin(q*2.2)+.02*q,.03+.24*q],1),np.stack([.02*np.sin(q*3),.15+.13*np.sin(q*1.9),.02-.20*q**1.5],1)]; hd=[nrm(np.array([0,1.,-.06])),nrm(np.array([0,1.,-.12])),nrm(np.array([.1,.45,-.9]))]; VS=[]
    for C,h in zip(poses,hd):
        rn=np.interp(q,[0,.2,.6,1],[.050,.034,.0215,.0205]); D_=np.gradient(C,axis=0); D_=nrm(D_)
        def neck(u,a,C=C,D_=D_,rn=rn):
            u=np.asarray(u); p=np.stack([np.interp(u,q,C[:,k]) for k in range(3)],-1); d=np.stack([np.interp(u,q,D_[:,k]) for k in range(3)],-1); r=np.interp(u,q,rn); X=np.array([1.,0,0]); Z=np.cross(X,d); return p+r[...,None]*(X*np.cos(a)[...,None]+Z*np.sin(a)[...,None])
        def nc(u,a,x,y): side=np.exp(-((np.abs(np.cos(a))-1)/.10)**2)*(np.sin(a)>-.45); c=np.where((np.sin(a)>.3)[:,None],[.50,.40,.29],[.70,.65,.56]); return c*(1-.93*np.clip(side,0,1))[:,None]+.012
        up=nrm(np.cross([1.,0,0],h)); c0=C[-1]+h*.012+up*.004; Rh=np.stack([[1.,0,0],h,up],1); X=lambda v:np.asarray(v)@Rh.T+c0
        s=np.linspace(0,1,16); hv=loft(np.stack([0*s,-.026+.066*s,.004*np.sin(s*3)-.004*s],1),.0195*np.sqrt(np.clip(1-(2*s-.92)**2,.0,1))**.8*(1-.25*s)+.001,.0205*np.sqrt(np.clip(1-(2*s-.92)**2,.0,1))**.8*(1-.25*s)+.001,20); cc=np.full((len(hv[0]),3),(.52,.39,.25)); cc[hv[0][:,2]<-.006]=(.72,.66,.56)
        bk=loft(np.stack([0*s,.028+.030*s,-.002-.005*s**2.5],1),.0066*(1-s**1.7)+.0003,.0058*(1-s**1.6)+.0003,12); parts=[shingle(neck,22,15,.15,.055,.003,nc,2,0.,.99),(lambda w:(w.reshape(-1,3),grid_faces(14,14,True),np.zeros((196,2)),np.full((196,3),(.4,.33,.25))))(neck(*np.meshgrid(q,np.linspace(0,6.283,14,endpoint=False),indexing='ij'))),(X(hv[0]),hv[1],hv[2],cc),(X(bk[0]),bk[1],bk[2],np.full((len(bk[0]),3),(.06,.055,.05)))]
        for sd in (-1,1): e_=capsule((sd*.0135,.010,.004),(sd*.0150,.0105,.004),.0048,.0048,14,6); parts.append((X(e_[0]),e_[1],e_[2],np.full((len(e_[0]),3),(.05,.03,.008))))
        r2=np.random.default_rng(5)
        for i in range(16): z=np.linspace(0,1,5)[:,None]; dd=nrm(np.array([r2.normal()*.25,-1,.45+r2.normal()*.2])); w=loft(np.array([r2.normal()*.004,.004-.02*r2.random(),.018])+dd*z*.045-np.array([0,0,.014])*z**2,[.0012,.003,.0028,.002,.0003],.0004,6,side=(1.,0,0)); parts.append((X(w[0]),w[1],w[2],np.full((len(w[0]),3),(.80,.76,.70) if i%3 else (.05,.04,.04))))
        VS.append(join(parts))
    me=mesh('neck',*VS[0],mm); o=obj(me,parent=root); o.shape_key_add(name='b')
    for i,nm in ((1,'up'),(2,'limp')): k=o.shape_key_add(name=nm); k.data.foreach_set('co',VS[i][0].astype(np.float32).ravel())
    kb=me.shape_keys; a=(1-fl)*(~caught); b=np.where(caught,sm(TS,TS+.35,T_),0.); fc(kb,'key_blocks["up"].value',None,a); fc(kb,'key_blocks["limp"].value',None,b)
    leg=m_plain('hleg',(.50,.43,.26),.6,120,.2,.0005)
    for sd in (-1,1):
        P1=[capsule((sd*.035,0,-.05),(sd*.04,-.03,-.20),.016,.007),capsule((sd*.04,-.03,-.20),(sd*.042,.0,-.40),.0062,.0055)]+[capsule((sd*.042,0,-.40),(sd*.042+.045*np.sin(z),.045*np.cos(z),-.412),.0055,.003) for z in (-.5,0,.5)]; v,f_,u,_=join(P1); o=obj(mesh('hlegA',v,f_,u,mat=leg),parent=root); hide(o,fl<.5)
        P1=[capsule((sd*.03,-.10,-.06),(sd*.03,-.30,-.035),.010,.006)]+[capsule((sd*.03,-.30,-.035),(sd*.03+.012*z,-.345,-.03),.005,.003) for z in (-1,0,1)]; v,f_,u,_=join(P1); o=obj(mesh('hlegB',v,f_,u,mat=leg),parent=root); hide(o,fl>=.5)
    mats=dict(prim=m_feather('hprim',(.025,.022,.022),(.80,.77,.70),(.06,.05,.05),0,None,tip=None),sec=m_feather('hsec',(.030,.025,.024),(.7,.65,.6),(.62,.56,.48),0),skin=bpy.data.materials['wingskin'],tone=(.44,.29,.15),edge=(.62,.48,.31),under=(.76,.71,.62),spot=(.66,.58,.47))
    open_=np.where(caught,.55*(1-sm(TS+.3,TS+1.0,T_))+.05,fl); F=1-open_; am=np.where(caught,.8*(1-sm(TS+.1,TS+.6,T_)),fl); El=.12+.75*am*np.cos(HPH)-.42*caught*sm(TS+.3,TS+1.,T_)-.12*F*(~caught); lag=.35*am*np.sin(HPH)
    for s in (-1,1): wing('HL' if s<0 else 'HR',root,s,El,lag,F,(s*.060,.10,.045),1.12,mats,np.radians(8)*am*np.sin(HPH),None,HPH)
    # burst of loose feathers at the strike, and dust
    hit=R['hp'][i0]; q=np.linspace(0,1,8); fm=[vane('fl1',m_feather('fluff1',(.47,.315,.165),(.16,.09,.045),(.60,.46,.29),2,None,.18,inner=1.6),.24,.30,.8,.3,False,12,5),vane('fl2',m_feather('fluff2',(.78,.74,.67),(.3,.2,.1),(.85,.82,.76),0),.24,.30,.8,-.4,False,12,5)]
    vv=R['v'][i0]
    for i in range(110):
        dt=np.clip(T_-TS-.02,0,None); v0=vv*rs.uniform(.25,.85)+rs.normal(size=3)*[2.6,2.6,2.0]+[0,0,.6]; k=rs.uniform(1.4,3.6); p=hit+rs.normal(size=3)*.07+v0*((1-np.exp(-k*dt))/k)[:,None]+np.outer(dt,[.25,.1,-.35])+np.stack([np.sin(dt*6+i),np.cos(dt*5+i*2),0*dt],1)*.05*np.minimum(dt,1)[:,None]
        z=height(p[:,0],p[:,1])+.01; p[:,2]=np.maximum(p[:,2],z); w=rs.uniform(2,13); ax=rs.normal(size=3); x=nrm(np.stack([np.cos(dt*w+i),np.sin(dt*w*.8+i),.5*np.sin(dt*w*.6)],1)); o=obj(fm[i%2]); anim(o,p,axes(x,nrm(ax)[None].repeat(N,0)),(rs.uniform(.022,.065),)*3); hide(o,(T_>=TS)&(T_<TC))
# ------------------------------------------------------------------ light, camera
def light_camera(w,h,spp):
    sc=bpy.context.scene; W=bpy.data.worlds.new('sky'); sc.world=W; W.use_nodes=True; n=NT(W.node_tree); s=n.n('ShaderNodeTexSky'); s.sky_type='MULTIPLE_SCATTERING'; s.sun_disc=False; s.sun_elevation=SUN_EL; s.sun_rotation=SUN_AZ; s.altitude=120; s.air_density=1.; s.aerosol_density=2.2; s.ozone_density=1.
    d=n.n('ShaderNodeTexCoord').outputs['Generated']; z=n.xyz(d)[2]; dt=n.n('ShaderNodeVectorMath',{0:d,1:tuple(SUN)},operation='DOT_PRODUCT').outputs['Value']; cir=n.noise(n.scl(d,(2.2,5.5,11.)),1.5,6,.6,1.2); cc=n.m('MULTIPLY',n.m('MULTIPLY',n.rng(cir,.50,.78),n.rng(z,.03,.28)),.42)
    base=n.n('ShaderNodeVectorMath',{0:s.outputs[0]},operation='SCALE'); base.inputs['Scale'].default_value=.098; n.put(base.inputs['Scale'],n.m('MULTIPLY',.098,n.m('SUBTRACT',1.,n.m('MULTIPLY',.62,n.m('POWER',n.m('MAXIMUM',dt,0.),7.))))); c=n.mix(cc,base.outputs[0],n.mix(n.m('POWER',n.m('MAXIMUM',dt,0.),3.),(.55,.45,.40),(1.35,.88,.55))); hz=n.m('MULTIPLY',n.rng(z,.10,-.01),.75); w5=n.m('POWER',n.m('MAXIMUM',dt,0.),9.); c=n.mix(hz,c,n.mix(w5,HAZE,(.95,.62,.35)))
    disc=n.rng(dt,np.cos(np.radians(.42)),np.cos(np.radians(.34))); lp=n.n('ShaderNodeLightPath').outputs['Is Camera Ray']; c=n.mix(n.m('MULTIPLY',disc,lp),c,(60.,40.,21.)); n.n('ShaderNodeOutputWorld',{0:n.n('ShaderNodeBackground',{0:c,1:1.})})
    l=bpy.data.lights.new('sun','SUN'); l.energy=4.3; l.color=(1.,.72,.44); l.angle=np.radians(.6); o=obj(l,'sun'); o.rotation_quaternion=Vector((-SUN).tolist()).to_track_quat('-Z','Y')
    c=bpy.data.cameras.new('eye'); c.type='PANO'; c.panorama_type='FISHEYE_EQUISOLID'; c.fisheye_fov=np.radians(180); c.sensor_width=36; c.clip_start=.004; c.clip_end=20000; cam=obj(c,'eye'); sc.camera=cam
    q=R['head']; anim(cam,R['eye'],np.stack([q[...,0],q[...,2],-q[...,1]],-1)); c.fisheye_lens=18; fc(c,'sensor_width',None,72*np.sin(np.radians(R['half'])/2))   # zooms by sensor size: the fisheye lens length is capped at 100 mm
    c.dof.use_dof=True; c.dof.aperture_fstop=5.6; near=np.clip(np.where(R['hood']>.05,1.,0)+sm(2.9,3.4,T_)*(1-sm(3.9,4.3,T_))+sm(28.2,28.6,T_),0,1); cc=np.where((T_>18.9)&(T_<20.6),1.,0); cc=gauss(cc,4); fd=1/(near/.62+cc/.45+LOOK/.55+(1-np.clip(near+cc+LOOK,0,1))/30.); fc(c,'dof.focus_distance',None,fd); fc(c,'dof.aperture_fstop',None,5+9*LOOK); c.lens=18
    sc.render.engine='CYCLES'; bpy.ops.preferences.addon_enable(module='cycles'); p=bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type='METAL'; p.get_devices()
    for q in p.devices: q.use=q.type=='METAL'
    y=sc.cycles; y.device='GPU'; y.samples=spp; y.use_adaptive_sampling=True; y.adaptive_threshold=.02; y.use_denoising=True; y.denoiser='OPENIMAGEDENOISE'; y.denoising_use_gpu=True; y.max_bounces=5; y.diffuse_bounces=2; y.glossy_bounces=2; y.transmission_bounces=2; y.transparent_max_bounces=4; y.sample_clamp_indirect=5; y.caustics_reflective=False; y.caustics_refractive=False
    r=sc.render; r.resolution_x,r.resolution_y=w,h; r.use_motion_blur=True; r.motion_blur_shutter=.45; r.use_persistent_data=True; r.fps=FPS; sc.frame_start=0; sc.frame_end=N-1; f=r.image_settings
    if hasattr(f,'media_type'): f.media_type='IMAGE'
    f.file_format='OPEN_EXR'; f.color_depth='16'; f.color_mode='RGB'; f.exr_codec='DWAA'; sc.view_settings.view_transform='Standard'
def build(w=1920,h=1080,spp=48,quick=False):
    import time; bpy.ops.wm.read_factory_settings(use_empty=True); t=time.time()
    for fn in (lambda:desert(quick),scatter_plants,falconer,falcon,houbara,lambda:light_camera(w,h,spp)): fn(); print(f'@@ built {time.time()-t:.1f}s',flush=True)
    return bpy.context.scene
