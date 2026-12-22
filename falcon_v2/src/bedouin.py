"""The falconer: open face with stubble, wrapped red shemagh with agal, olive thobe with band collar, woven cuff and glove."""
from bl import *; from world import *
from mathutils import Vector; from mathutils.bvhtree import BVHTree
import os; HERE=os.path.dirname(os.path.abspath(__file__))
HF=np.array([0,.020,1.675])       # between the eyes, in the falconer's space
def hairs(P,D,L,r,bend=(0,0,0),k=3):
    P=np.asarray(P); n=len(P); s=np.linspace(0,1,k); X=nrm(np.cross(D,[.3,.2,1.])); Z=np.cross(X,D); a=np.arange(3)*2.0944
    C=P[:,None]+D[:,None]*(L[:,None]*s)[...,None]+np.asarray(bend,float)*(L[:,None]*s**2)[...,None]; rr=np.broadcast_to(r,n)[:,None]*np.linspace(1,.18,k)
    v=C[:,:,None]+(X[:,None,None]*np.cos(a)[:,None]+Z[:,None,None]*np.sin(a)[:,None])*rr[...,None,None]; f=(grid_faces(k,3,True)[None]+np.arange(n)[:,None,None]*k*3).reshape(-1,4); return v.reshape(-1,3),f
def turban(a,q):
    """a: azimuth from the front, q: 0 at the hem to 1 on the crown -> position, layer number"""
    sa,ca=np.sin(a),np.cos(a); hem=.040-.030*(1-ca)*.5*1.25-.055*smooth(.15,1,(1-ca)/2)-.012*smooth(.55,.95,np.abs(sa))*(ca>-.3)
    R0=np.array([.0885,.112,.092]); c=np.array([0,-.020,.040]); e0=np.arcsin(np.clip((hem-c[2])/R0[2]/1.08,-1,1)); e=e0+(np.pi/2-e0)*q
    phi=q*4.6+.75*np.sin(a-.5)+.35*np.sin(2*a+1.1)+.15*np.sin(3*a)+.6; f=phi-np.floor(phi); fade=(1-smooth(.62,.95,q))*(1-.9*np.exp(-((q-.42)/.17)**4)); front=np.exp(-(q/.30)**4)*smooth(-.1,.5,ca)
    h=.0115+.0085*f**.8*(1-smooth(.90,1.,f))*fade*(1-front)+.0055*front+.026*np.exp(-((q-.30)/.30)**2)*smooth(.25,-.7,np.cos(a-.35))+.004*np.sin(5*a+9*q)*fade*(1-front)*.6-.009*smooth(.05,0.,q)
    d=np.stack([sa*np.cos(e),ca*np.cos(e),np.sin(e)],-1); return c+d*(R0+h[...,None]),np.floor(phi)*(1-(front>.5))
def shemagh_mat():
    """white cotton with the interlocked red check, laid out in metres on the uv map"""
    m,n=mat('shemagh'); u,v,_=n.xyz(n.n('ShaderNodeTexCoord').outputs['UV']); fr=lambda x:n.m('FRACT',x); lt=lambda x,k:n.m('LESS_THAN',x,k); mul=lambda a,b:n.m('MULTIPLY',a,b)
    U,W=mul(u,1/.0125),mul(v,1/.0125); a,b=lt(fr(U),.5),lt(fr(W),.5); tw=lt(fr(mul(n.m('ADD',U,W),2.)),.5); both=mul(a,b); one=n.m('ABSOLUTE',n.m('SUBTRACT',a,b)); red=n.m('ADD',both,mul(one,tw))
    th=mul(n.m('SINE',mul(u,5200.)),n.m('SINE',mul(v,5200.))); c=n.mix(n.m('MULTIPLY',red,.95),(.80,.75,.69),(.50,.018,.030)); c=n.mix(mul(n.rng(th,.4,-.8),.28),c,n.mix(.6,c,(.2,.05,.05)))
    P=n.n('ShaderNodeTexCoord').outputs['Object']; s=n.bsdf(c,.9,n.bump(th,.0005,.5,n.bump(n.noise(P,38,4,.6),.0035,.5)),**{'Sheen Weight':.3,'Specular IOR Level':.15}); t=n.n('ShaderNodeBsdfTranslucent',{0:c}); n.out(n.n('ShaderNodeMixShader',{0:.14,1:s,2:t.outputs[0]})); return m
def falconer(S,G0):
    m_plain,m_cloth=S.m_plain,S.m_cloth; d={k:v for p in ('robe','scarf','hands') for k,v in np.load(f'{HERE}/../build/man_{p}.npz').items()}; F=np.load(f'{HERE}/../build/face.npz'); root=obj(None,'man'); root.location=(0,0,G0-.02); hd=obj(None,'manhead',root); hd.location=HF
    # ---- skin
    m,n=mat('skin'); P=n.n('ShaderNodeTexCoord').outputs['Object']; q=n.noise(P,420,3,.6); q2=n.noise(P,55,4,.6); c=n.attr(); c=n.mix(n.m('MULTIPLY',q2,.38),c,n.mix(.5,c,(.20,.065,.035)))
    n.out(n.bsdf(c,n.m('ADD',.40,n.m('MULTIPLY',q,.22)),n.bump(q,.0005,.55,n.bump(q2,.0012,.35)),**{'Subsurface Weight':.18,'Subsurface Radius':(.0075,.0025,.0012),'Subsurface Scale':1.,'Specular IOR Level':.42})); skin=m
    B=np.array([.385,.182,.095]); M=F['mask'].reshape(-1,3); be,li,dk=M[:,:1],M[:,1:2],M[:,2:3]; rd=F['red'].reshape(-1,1).clip(0,1); C=B*(1-.36*dk)*(1+rd*np.array([.10,-.10,-.12])); C=C*(1-li)+np.array([.335,.118,.085])*li; C=C*(1-.62*be)+np.array([.070,.045,.034])*.62*be
    x,y,z=F['P'].reshape(-1,3).T
    freckles=vnoise(270*x,270*z,38)
    pores=.034*freckles + .028*vnoise(85*x,85*z,17)
    C *= (1+pores-.16*np.maximum(freckles-.75,0))[:,None]
    C *= (1-.18*smooth(-.11,-.16,z))[:,None]
    s=F['P'].shape[0]; obj(mesh('face',F['P'].reshape(-1,3),grid_faces(s,s),col=C,mat=skin),parent=hd)
    hair=m_plain('hair',(.011,.008,.007),.45,200,.3,0.)
    for k,(p,dr,l,r,b) in dict(stub=('sp','sd','sl',.000106,(0,0,-.35)),brow=('bp','bd','bl',.000125,(0,0,-.35))).items(): v,f=hairs(F[p],F[dr],F[l],r,b); obj(mesh(k,v,f,mat=hair),parent=hd)
    # ---- eyes: one glossy ball each, iris drawn round the gaze axis (local y)
    m,n=mat('eyeball'); p=n.n('ShaderNodeVectorMath',{0:n.n('ShaderNodeTexCoord').outputs['Object']},operation='NORMALIZE').outputs[0]; x,y,z=n.xyz(p); an=n.m('ARCCOSINE',y); fib=n.noise(n.n('ShaderNodeCombineXYZ',{0:n.m('MULTIPLY',n.m('ARCTAN2',x,z),6.),1:n.m('MULTIPLY',an,2.)}).outputs[0],3.,3)
    c=n.mix(n.rng(an,.50,.455),n.mix(n.rng(an,.5,1.1),(.46,.38,.34),(.40,.22,.17)),n.mix(n.rng(an,.40,.47),n.mix(fib,(.045,.016,.006),(.13,.055,.02)),(.012,.006,.004))); c=n.mix(n.rng(an,.20,.17),c,(.002,.002,.002)); n.out(n.bsdf(c,.07,**{'Coat Weight':1.,'Coat Roughness':.02})); eye=m
    w=np.linspace(0,np.pi,30); a=np.linspace(0,2*np.pi,40,endpoint=False); ev=np.stack([np.outer(np.sin(w),np.cos(a)),np.outer(np.cos(w),np.ones(40)),np.outer(np.sin(w),np.sin(a))],-1); ev*=.0120*(1+.05*np.exp(-(w/.42)**4))[:,None,None]; em=mesh('eyeball',ev.reshape(-1,3),grid_faces(30,40,True),mat=eye); eyes=[obj(em,f'eye{k}',hd) for k in (-1,1)]
    # Motion in local falconer space. He meets the bird's gaze, nods on
    # landing, then lifts his eyes from the catch to the returning falcon.
    R=S.R
    time=R['t']
    origin=np.array([0.,0.,G0-.02])
    celebrate=smooth(28.28,28.56,time)
    returning=smooth(24.,26.,time)
    yaw=np.radians(keys(time,[(0,14),(2,14),(3.42,29),(4.03,29),(5.65,0),
                      (25.6,0),(27.1,5),(27.88,21),(28.55,29),(30,29)]))
    pitch=np.radians(keys(time,[(0,-1),(3.4,-2),(4.1,1),(5.5,4),(6.4,12),
                         (25,4),(27.6,0),(28.18,-13),(28.7,2),(28.88,-2),(29.16,2),(30,1)]))
    aim=np.stack([-np.sin(yaw)*np.cos(pitch),np.cos(yaw)*np.cos(pitch),np.sin(pitch)],1)
    M=frame(aim, roll=.016*np.sin(1.9*time)+.021*celebrate)
    motion=np.broadcast_to(HF,(N,3)).copy()
    motion[:,2]+=.002*np.sin(2*time)+.005*np.sin(pitch)
    anim(hd,motion,M)
    look=np.einsum('nji,nj->ni',M,R['eye']-origin-motion)
    near=np.maximum(smooth(2.35,2.68,time)*(1-smooth(5.45,6.25,time)),returning)
    def blink(t):
        return smooth(t-.069,t,time)*(1-smooth(t+.021,t+.14,time))
    squint=.19*(1-smooth(3.20,3.52,time))+.23*celebrate
    close=np.maximum(squint,blink(3.29)+blink(4.64)+blink(27.6)+blink(28.51))
    from face import lids
    for sign,o in zip((-1,1),eyes):
        anchor=np.array([sign*.0315,.0655,0])
        # Limit eye rotation while the head catches up during the approach.
        g=nrm(look-anchor)*near[:,None]+np.array([.04,1.,.02])*(1-near[:,None])
        g[:,0]=np.clip(g[:,0],-.42,.42)
        g[:,1]=np.maximum(g[:,1],.75)
        g[:,2]=np.clip(g[:,2],-.27,.27)
        anim(o,np.broadcast_to(anchor,(N,3)),frame(g))
        az=np.linspace(-.84,.89,36)
        for upper in (True,False):
            # Thin, fleshy lids slide over the sclera. Lashes share their pivot.
            edge=lids(az,0)[0 if upper else 1]
            el=edge[:,None]+np.linspace(0,.50 if upper else -.33,8)
            radius=.01378-.00095*np.linspace(0,1,8)
            verts=radius[None,:,None]*np.stack([sign*np.sin(az[:,None])*np.cos(el),
                                          np.cos(az[:,None])*np.cos(el),np.sin(el)],-1)
            col=np.broadcast_to(B*[.89,.80,.77],verts.shape).copy()
            col[:,0]*=.67
            lid=obj(mesh('lid',verts.reshape(-1,3),grid_faces(len(az),8),
                         col=col.reshape(-1,3),mat=skin),parent=hd)
            tilt=close*(-.432 if upper else .192)
            anim(lid,np.broadcast_to(anchor,(N,3)),frame(np.stack(
                      [0*tilt,np.cos(tilt),np.sin(tilt)],1)))
            mask=(F['lp'][:,0]*sign>0)&((F['ld'][:,2]>0)==upper)
            v,f=hairs(F['lp'][mask]-anchor,F['ld'][mask],F['ll'][mask],.000087,(0,0,.20))
            obj(mesh('lash',v,f,mat=hair),parent=lid)
    # ---- ears
    for k in (-1,1):
        t=np.linspace(-.5,4.9,40); hx=lambda sy,sz,o:np.stack([k*(.0735+.006*np.cos(t-2.6)+o),-.014-sy*np.cos(t),-.008+sz*np.sin(t)-.1*sy*np.cos(t)],1); P_=[loft(hx(.0150,.0285,.001),.0034,.0038,10),loft(hx(.0085,.0190,-.001)[4:-6],.0030,.0036,10)]
        w=np.linspace(0,np.pi,10); b=np.linspace(0,2*np.pi,18,endpoint=False); bl=np.stack([np.outer(np.sin(w),np.cos(b)),np.outer(np.sin(w),np.sin(b)),np.outer(np.cos(w),np.ones(18))],-1).reshape(-1,3)
        for cc,rr in (((.0715,-.013,-.008),(.0045,.0150,.0275)),((.0755,-.006,-.036),(.0042,.0068,.0085)),((.0765,.001,-.010),(.0032,.0035,.006))): P_.append((bl*rr+np.array(cc)*[k,1,1],grid_faces(10,18,True),np.zeros((180,2))))
        v,f,u,_=join(P_); obj(mesh('ear',v,f,col=np.tile(B*[1.05,.88,.85],(len(v),1)),mat=skin),parent=hd)
    # ---- shemagh: wrapped crown, the tail that hangs behind, the agal
    sh=shemagh_mat(); A=np.linspace(-np.pi,np.pi,174); Q=np.linspace(0,1,99); aa,qq=np.meshgrid(A,Q,indexing='ij'); P,lay=turban(aa,qq); inn=P[:,:1]*0+np.array([0,-.020,0])*np.ones_like(P[:,:1]); inn[...,2]=P[:,:1,2]+.004; I=np.concatenate([P[:,:1]+(inn-P[:,:1])*t for t in (.16,.10,.04)],1); I[...,2]+=np.array([.006,.001,-.0015])[None]; P=np.concatenate([I,P],1); qq=np.concatenate([np.array([[-.03,-.02,-.01]]).repeat(174,0),qq],1); lay=np.concatenate([lay[:,:1]]*3+[lay],1); aa=np.broadcast_to(A[:,None],qq.shape)
    uv=np.stack([aa*.108+lay*.0371+.05*lay*qq,qq*.165+lay*.0193+aa*.012*(lay%3-1)],-1); obj(mesh('turban',P.reshape(-1,3),grid_faces(174,102),uv.reshape(-1,2),mat=sh),parent=hd)
    V=d['scarf_v'].reshape(80,130,3); du=np.cumsum(np.r_[0,np.linalg.norm(np.diff(V.mean(0),axis=0),axis=-1)])*1.6; dv=np.cumsum(np.r_[0,np.linalg.norm(np.diff(V,axis=0),axis=-1).mean(1)]); uv=np.stack(np.meshgrid(dv,du,indexing='ij'),-1)[...,::-1]; pivot=np.array([0,-.045,1.71])
    # The simulated scarf has a closed crown. Remove its front panel under
    # the turban, so it cannot clip a temple when the head turns.
    tail=V.reshape(-1,3)+np.array([0,-.012,.020])
    tris=d['scarf_f']
    centre=tail[tris].mean(1)
    tris=tris[~((centre[:,1]>-.008)&(centre[:,2]>1.635))]
    scarf=obj(mesh('tail',tail-pivot,tris,uv.reshape(-1,2),mat=sh),parent=root)
    breeze=.033*np.sin(time*6.3)+.014*np.sin(time*13.4+.5)+.016*np.sin(time*3.8+1)
    anim(scarf,np.broadcast_to(pivot,(N,3)),frame(
         np.stack([-.28*breeze,np.ones(N),.57*breeze],1),roll=breeze))
    m,n=mat('agal'); u,v,_=n.xyz(n.n('ShaderNodeTexCoord').outputs['UV']); tw=n.m('SINE',n.m('ADD',n.m('MULTIPLY',u,1100.),n.m('MULTIPLY',v,6.283))); n.out(n.bsdf(n.mix(n.rng(tw,-.8,.8),(.004,.004,.004),(.020,.018,.017)),.75,n.bump(tw,.0010,.8),**{'Sheen Weight':.35}))
    for k,q in ((0,.345),(1,.475)): t=np.linspace(-np.pi,np.pi,241); qa=q+.05*np.cos(t)+.02*np.sin(t); p,_=turban(t,qa); p=gauss(np.vstack([p[-121:-1],p,p[1:121]]),14)[120:-120]*[1.02,1.02,1]; r=nrm(p-np.array([0,-.02,.05])); v,f,u=loft(p+r*.0095,.0076,.0076,16); obj(mesh('agal',v,f,u,mat=m),parent=hd)
    # ---- thobe: trimmed at the neck, band collar, placket, snaps
    th=m_cloth('thobe',(.150,.128,.066),2600,.86,.82); v,f=d['robe_v'].astype(float),d['robe_f']; # Draw the baked right sleeve into the robe, leaving room for the articulated arm.
    v[:,0]-=.115*smooth(.115,.27,v[:,0])*smooth(.72,.91,v[:,2])*(1-smooth(1.26,1.43,v[:,2]))
    # Tuck the simulated sleeve inside the woven mangalah, allowing travel
    # for the wrist as the bird's weight comes down.
    tuck=smooth(.135,.23,v[:,1])*(1-smooth(-.20,-.14,v[:,0]))*smooth(.93,1.08,v[:,2])
    v[:,0]+=(v[:,0]+.27)*(-.54*tuck)
    v[:,2]-=.58*tuck*(v[:,2]-1.164-.3346*(v[:,1]-.165))
    c=v[f].mean(1); keep=~((np.hypot(c[:,0],c[:,1]+.006)<.064)&(c[:,2]>1.38)); f=f[keep]; bv=BVHTree.FromPolygons(v.tolist(),f.tolist()); obj(mesh('robe',v,f,mat=th),parent=root)
    def onrobe(o,dr):
        h=bv.ray_cast(Vector([float(x) for x in o]),Vector(dr)); return np.array(h[0]) if h[0] else None
    t=np.linspace(.13,2*np.pi-.09,150); base=[]
    for x in t: p=onrobe((.0700*np.sin(x),-.006+.0710*np.cos(x),1.75),(0,0,-1)); base.append(p[2] if p is not None else np.nan)
    base=np.array(base); base=np.where(np.isnan(base),np.nanmedian(base),base); base=gauss(base,6)-.005; hs=np.array([0,.012,.024,.036,.041,.0405,.036,.02]); rr=np.array([.0715,.0690,.0675,.0668,.0665,.0646,.0644,.0650]); G=np.stack([np.stack([r*np.sin(t),-.006+r*1.01*np.cos(t),base+h*(1-.10*np.cos(t))],1) for h,r in zip(hs,rr)],1); obj(mesh('collar',G.reshape(-1,3),grid_faces(150,8),mat=th),parent=root)
    # The original open lower edge of the head left a dark cut above the collar.
    # Fill the band with a neck that overlaps both meshes throughout the nod.
    neck=np.array([[0,-.007,zz] for zz in (1.435,1.48,1.512,1.539,1.563,1.598)])
    v,f,u=loft(neck,[.063,.063,.060,.055,.050,.047],
               [.066,.066,.063,.061,.052,.049],42,side=(1.,0,0))
    col=B*np.linspace(.47,.92,len(neck)).repeat(42)[:,None]
    obj(mesh('neck',v,f,col=col,mat=skin),parent=root)
    zs=np.linspace(base[0]+.004,1.06,90); xs=np.array([-.0175,-.0168,-.0145,-.005,.005,.0145,.0168,.0175]); G=np.zeros((90,8,3))
    for i,z in enumerate(zs):
        for j,x in enumerate(xs): p=onrobe((x,1.,z),(0,-1,0)); G[i,j]=(x,(p[1] if p is not None else .1),z)
    G[...,1]=gauss(G[...,1],3)+np.array([-.004,.0018,.0034,.0030,.0030,.0034,.0018,-.004]); obj(mesh('placket',G.reshape(-1,3),grid_faces(90,8)[:,::-1],mat=th),parent=root)
    m,n=mat('snap'); n.out(n.bsdf((.62,.58,.50),.28,Metallic=1.)); P_=[]
    for z in (1.435,1.375,1.300,1.225,1.150): i=np.abs(zs-z).argmin(); p=G[i,3:5].mean(0); P_+=[capsule(p+[0,-.001,0],p+[0,.0006,0],.0052,.0050,20,6),capsule(p+[0,.002,0],p+[0,.0036,0],.0024,.0022,12,5)]
    for k,h in ((7,.012),(7,.029),(-6,.012),(-6,.029)): p=np.array([.0685*np.sin(t[k]),-.006+.0695*np.cos(t[k]),base[k]+h]); o_=nrm(np.array([np.sin(t[k]),np.cos(t[k]),0])); P_.append(capsule(p-o_*.001,p+o_*.0008,.0046,.0044,18,6))
    v,f,u,_=join(P_); obj(mesh('snaps',v,f,mat=m),parent=root)
    perch=obj(None,'cuff_pivot',root)
    elbow=np.array([-.27,.080,1.13])
    contact=np.array([-.27,.35,1.305])
    rest=contact-elbow
    lift=R['cuff']-origin-elbow
    alpha=np.arctan2(lift[:,2],lift[:,1])-np.arctan2(rest[2],rest[1])
    elbow_frame=frame(np.stack([0*alpha,np.cos(alpha),np.sin(alpha)],1))
    # Translate the elbow by the small residual to keep contact exact.
    anim(perch,R['cuff']-origin-np.einsum('nij,j->ni',elbow_frame,contact),elbow_frame)
    obj(mesh('glove' ,d['glove_v'],d['glove_f'],mat=m_plain('glove',(.20,.092,.036),.55,45,.35,.0012)),parent=perch)
    # ---- mangalah: the woven cuff the falcon stands on
    a,b=np.array([-.27,.165,1.164]),np.array([-.27,.425,1.251]); m,n=mat('cuff'); u,v,_=n.xyz(n.n('ShaderNodeTexCoord').outputs['UV']); tri=lambda x,k:n.m('PINGPONG',n.m('MULTIPLY',x,k),.5)
    z=n.m('ADD',tri(u,9.),tri(v,16.)); c=n.mix(n.rng(z,.46,.50),(.33,.022,.016),(.70,.56,.38)); c=n.mix(n.rng(n.m('ABSOLUTE',n.m('SUBTRACT',z,.75)),.09,.05),c,(.018,.014,.03)); c=n.mix(n.rng(n.m('ABSOLUTE',n.m('SUBTRACT',u,.5)),.38,.40),c,(.13,.062,.028)); wv=n.m('MULTIPLY',n.m('SINE',n.m('MULTIPLY',u,520.)),n.m('SINE',n.m('MULTIPLY',v,620.))); n.out(n.bsdf(n.mix(n.m('MULTIPLY',n.rng(wv,-.6,.8),.45),n.mix(.5,c,(0,0,0)),c),.92,n.bump(wv,.0012,.7),**{'Sheen Weight':.4}))
    s=np.r_[0,0,np.linspace(0,1,44),1,1][:,None]; r=np.r_[.050,.070,.078*(1-.05*np.abs(np.linspace(-1,1,44))**10),.070,.034]; v,f,u=loft(a+(b-a)*(s+np.r_[0,-.004,np.zeros(44),.004,0][:,None]),r,r,64); obj(mesh('cuff',v,f,u,mat=m),parent=perch)
    receive(root,R,origin,d,skin,B,th)
    return root,hd,eyes


def receive(root,R,origin,data,skin,B,th):
    """A free arm reaches under the bird before the talons let it go.

    The hand, both sleeves and the glove move in falconer-local metres.
    The two elbow segments solve backwards from the required wrist position.
    """
    t=R['t']
    def repeat(x):
        return np.broadcast_to(x,(N,3))
    def blend(a,b,w):
        return a+(b-a)*w[:,None]

    # The palm's centre supports the breast, 9 cm below the body centre.
    shoulder=repeat([.184,-.010,1.38])
    palm=nrm(repeat([-.64,.77,.06]))
    support=R['support']-origin-[0,0,.106]-.073*palm
    rest=repeat([.226,.165,.94])
    ready=smooth(26.74,27.8,t)
    wrist=blend(rest,support,ready)
    aim=nrm(blend(repeat([-.12,.55,-.83]),palm,ready))
    # Carry the hood by its plume. The wrist stays on the falconer's side
    # of the cap so its approach enters the peripheral field first.
    h=R['hood']
    hood_pos=np.stack([.030*(1-h),.10*(1-h)**1.3,.34*(1-h)**1.25],1)
    hood=R['eye']-origin+np.einsum('nij,nj->ni',R['head'],hood_pos)
    fist=nrm(repeat([-.80,.57,-.18]))
    plume=hood+[.007,0,.048]-.058*fist
    up=np.maximum(1-smooth(1.20,1.88,t),smooth(28.95,29.39,t))
    sweep=np.maximum(1-smooth(1.92,2.64,t),smooth(28.35,28.96,t))
    wrist=blend(wrist,repeat([.249,.304,1.71]),sweep)
    wrist=blend(wrist,plume,up)
    aim=nrm(blend(aim,fist,sweep))
    hand=obj(None,'free_hand',root)
    anim(hand,wrist,frame(aim))
    fist_pose=(t<2.1)|(t>28.35)
    def hand_part(name,v,f,vis):
        col=np.tile(B,(len(v),1))
        col*=1+.075*vnoise(v[:,0]*160,v[:,1]*160,39)[:,None]
        ob=obj(mesh(name,v,f,col=col,mat=skin),parent=hand)
        hide(ob,vis)
    hand_part('hood_grip',data['hand_v'],data['hand_f'],fist_pose)
    # Fingers curve up a little to form a cradle, pinky and thumb separated.
    parts=[capsule((0,-.015,0),(0,.049,0),.027,.032),
           capsule((-.025,.065,0),(.025,.065,0),.022,.022)]
    for x,length in [(-.031,.067),(-.010,.082),(.011,.088),(.031,.078)]:
        points=np.array([[x,.067,0],[x*1.06,.067+.46*length,.005],
                         [x*1.11,.067+.80*length,.021],[x*1.10,.067+length,.042]])
        for i in range(3):
            parts.append(capsule(points[i],points[i+1],.012-.0014*i,.011-.0014*i,10,4))
    parts.extend([capsule((.020,.016,0),(.055,.057,.020),.018,.015),
                  capsule((.055,.057,.020),(.062,.089,.055),.015,.011)])
    v,f,_,_=join(parts)
    hand_part('receiving_palm',v,f,~fist_pose)

    line=wrist-shoulder
    length=np.linalg.norm(line,axis=-1)
    axis=nrm(line)
    pole=blend(repeat([.88,-.14,-.84]),repeat([1.,.05,.44]),sweep)
    bend=nrm(pole-axis*np.sum(axis*pole,axis=1)[:,None])
    slack=np.sqrt(np.maximum(.001,.313**2-(.5*length)**2))
    elbow=shoulder+.5*line+slack[:,None]*bend
    def sleeve(label,a,b,r1,r2):
        # Cloth folds shorten as the sleeve compresses at the elbow.
        u=np.linspace(-.09,1.06,31)
        v=np.linspace(0,2*np.pi,21,endpoint=False)
        rad=(r1+(r2-r1)*u[:,None])*(1+.04*np.sin(26*u[:,None]+2*np.cos(v))+
                            .025*np.sin(5*v+4*u[:,None]))
        points=np.stack([rad*np.cos(v),np.broadcast_to(u[:,None],rad.shape),
                         rad*np.sin(v)],-1)
        points[[0,-1],:,::2]*=.26
        arm=obj(mesh(label,points.reshape(-1,3),grid_faces(31,21,True),mat=th),parent=root)
        anim(arm,a,frame(b-a,up=(0,.25,1.)))
        fc(arm,'scale',1,np.linalg.norm(b-a,axis=1))
    sleeve('right_upper',shoulder,elbow,.078,.074)
    sleeve('right_forearm',elbow,wrist,.076,.052)
