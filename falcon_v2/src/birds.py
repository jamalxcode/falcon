"""Falcon and houbara rigs, both driven by the action clock in film.py."""
from bl import *
from world import *
from film import R, TS, TC, G0, window
from scene import m_col, m_plain, m_feather, axes, mv

rs=np.random.default_rng(544)
T_=R['time']
sm=smooth
I3=np.broadcast_to(np.eye(3),(N,3,3))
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

    # An upstroke begins proximally. Distal sections complete their
    # previous stroke before they follow the shoulder.
    def lagged(a,delay): return np.interp(T_-delay,T_,a)
    mixf=lambda o,c:r(o)*(1-F)+r(c)*F
    e1=El
    e2=.90*lagged(El,.020)+.055*lag
    e3=.76*lagged(El,.043)+.37*lag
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

    # Separate patterns in the primary tips, with smooth margins between
    # notches. Their bases stay fixed to the same ribs as the coverts.
    Mp=[vane(name+'prim',mats['prim'],.061+.003*k,.134-.002*k,1.05,.041+.006*k,side<0,36,9,.17+.028*k) for k in range(4)]
    Ms=[vane(name+'sec',mats['sec'],.15,.20,1.25,.055+.006*k,side<0,30,9,.21+.013*k) for k in range(4)]
    def feather(me,u,back,az,ln,off,k):
        p,ch,nn,e=at(u)
        p=p+ch*(back*scale)+nn*(off*scale)
        wind=np.minimum(1.,R['speed']/33) if name.startswith('W') else R['hfly']
        load=wind*(1-F)*u**2
        ripple=.015*np.sin(T_*45.+k*.23+side)+.012*np.sin(T_*63.+k*.47)
        bend=load*(.053*np.sin(HP-.85)+ripple)-.006*np.cos(k*2.4)
        x_=D(np.maximum(az+sweep,r(-104)),e)
        x_=nrm(x_+nn*bend[:,None])
        y_=np.cross(nn,x_)*side
        pitch=.09+load*(.13*np.sin(HP-.65)+.027*np.sin(k*2.03))
        z_=nrm(nn-y_*pitch[:,None])
        q=obj(me,parent=par)
        anim(q,p,axes(x_,z_),(ln*scale,)*3)
        if vis is not None: hide(q,vis)
    for k in range(10):
        q=k/9
        feather(Mp[k%4],.655+.315*q,.020-.012*q,mixf(-78+68*q**1.1,-93+7*q),
                .215+.105*np.sin(np.pi*.5*min(1,q*1.1))-.02*(q>.95)+.0035*np.sin(k*2.1),
                -.0010-.0010*(9-k),k)
    for k in range(19):
        q=k/18
        feather(Ms[k%4],.07+.585*q,.040-.018*q,mixf(-97+19*q**1.6,-98+5*q),
                .150+.050*q**1.5+.002*np.sin(k),-.0030-.0007*(18-k)-.009,k)
# ------------------------------------------------------------------ falcon
def rootanim(name,P,M): o=obj(None,name); anim(o,P,M); return o

LOOK=sm(9.0,9.6,T_)*(1-sm(10.7,11.3,T_))
def on_cuff(sd):
    delay=.068 if sd>0 else 0.
    return np.maximum(R['perchL'],sm(27.735+delay,27.902+delay,T_))

def foot_at(sd):
    # The talons stay attached to the back, even as the load swings.
    p=R['feet'].copy()
    p[:,0]+=sd*np.interp(R['reach'],[0,.62,1],[.04,.044,.046])
    p[:,2]+=.006*np.sin(R['phase'])*R['amp']*(1-R['reach'])
    caught=R['hp']+mv(R['hrot'],[sd*.046,.02,.084])-R['eye']
    local=np.einsum('nji,nj->ni',R['body'],caught)
    p+=(local-p)*sm(TS,TS+.1,T_)[:,None]
    pw=R['cuff'].copy()
    pw[:,0]+=sd*.034*np.where(R['cut'],-1.,1.)
    pl=np.einsum('nji,nj->ni',R['body'],pw-R['eye'])
    perch=on_cuff(sd)[:,None]
    return p*(1-perch)+pl*perch
def falcon():
    body=rootanim('body',R['eye'],R['body']); head=rootanim('head',R['eye'],R['head'])
    ph,a,F=R['phase'],R['amp'],R['fold']; El=.18+.62*a*np.cos(ph)-.10*a-.25*F+.25*R['flare']+.16*LOOK; lag=.32*a*np.sin(ph); sw=np.radians(16*a*(-np.sin(ph)*.35-np.cos(ph)*.8)+20*R['flare']+6*(1-F))
    mats=dict(prim=m_feather('prim',(.095,.060,.038),(.42,.29,.18),(.40,.29,.19),9,(.55,.44,.32),.42),sec=m_feather('sec',(.110,.068,.041),(.36,.24,.145),(.50,.37,.24),6,(.55,.44,.32),.35),skin=m_col('wingskin'),tone=(.115,.066,.036),edge=(.46,.30,.165),under=(.62,.53,.40),spot=(.13,.08,.045))
    vis=~(((T_<4.4)|(T_>28.9)))

    for s in (-1,1):
        # Open the outside wing while drawing the inside wrist in.
        turn=s*R['bank']*(1-F)
        el=El-.115*turn+.025*np.sin(3.4*T_+s*1.8)*(1-F)
        tuck=np.clip(F+.102*turn,0,1)
        wing('WL' if s<0 else 'WR',body,s,el,lag,tuck,
             np.stack([np.full(N,s*.066),.066-.02*LOOK,-.086-.075*LOOK],1),
             1.,mats,sw-.094*turn,vis)
    # breast and back: cream with brown drops in front, brown behind
    def trunk(u,a): u=np.asarray(u); q=np.interp(u,[0,.08,.25,.5,.75,.92,1],[.0008,.034,.060,.074,.060,.034,.010]); return np.stack([q*1.05*np.cos(a),.062-.367*u,q*np.sin(a)],-1)
    def bc(u,a,x,y): top=(np.sin(a)>.25)[:,None]; q=np.abs(y-.5)*2; d=np.exp(-((x-.70)/.15)**2-(q/.40)**2)[:,None]; rim=np.clip(np.maximum((q-.6)/.4,(x-.8)/.2),0,1)[:,None]; return np.where(top,np.array([.115,.066,.036])*(1-rim)+np.array([.46,.30,.165])*rim,np.array([.70,.62,.48])*(1-d)+np.array([.13,.08,.045])*d)
    uu,aa=np.meshgrid(np.linspace(0,1,20),np.linspace(0,2*np.pi,24,endpoint=False),indexing='ij'); core=((trunk(uu,aa)*[.95,1,.95]).reshape(-1,3),grid_faces(20,24,True),np.zeros((480,2)),np.full((480,3),(.35,.28,.2))); v,f,u,c=join([core,shingle(trunk,30,28,.075,.028,.0040,bc,6,0.,.98)])
    o=obj(mesh('trunk',v,f,u,c,m_col('trunk')),parent=body); up_=np.maximum(sm(5.2,4.9,T_),sm(27.7,28.1,T_)); a=np.radians(12+52*up_); anim(o,np.stack([0*a,-.045-.012*up_+.004*sm(27.7,28.1,T_),-.112-.040*up_-.075*LOOK],1),frame(np.stack([0*a,np.cos(a),np.sin(a)],1)))

    fan=.18+.44*(1-F)+.44*R['flare']+.45*window(T_,16.88,17.28,17.79,18.28)+.25*np.abs(R['bank'])
    for k in range(12):
        q=(k-5.5)*.045
        tl=obj(vane(f'tail{k}',mats['sec'],.092,.092,.85,.03,False,20,7),parent=o)
        tl.location=(np.sin(q)*.03,-.27,.004+.0012*abs(k-5.5))
        tl.scale=(.17,)*3
        tl.rotation_mode='XYZ'
        fc(tl,'rotation_euler',2,-np.pi/2+q*2.2*fan-.21*R['bank'])
        fc(tl,'rotation_euler',1,.22*R['flare']+.10*R['bank']*np.sign(q))
    # beak, seen soft at the bottom of the view
    m,n=mat('beak'); y=n.xyz(n.n('ShaderNodeTexCoord').outputs['UV'])[0]; n.out(n.bsdf(n.mix(n.rng(y,.02,.16),(.30,.20,.05),n.mix(n.rng(y,.4,.95),(.085,.095,.11),(.012,.013,.017))),.6))
    s=np.linspace(0,1,22); C=np.stack([0*s,.006+.034*s-.005*s**4,-.0150-.0035*s-.012*s**3.2],1); v,f,u=loft(C,  .0056*(1-s**2.2)+.0004,.0050*(1-s**2.6)+.0004,24); obj(mesh('beak',v,f,u,mat=m),parent=head)
    # legs and feet
    yel=m_plain('footskin',(.62,.40,.055),.42,260,.35,.0009); blk=m_plain('claw',(.012,.011,.012),.18,90,.3,.0002); lea=m_plain('leather',(.17,.075,.030),.6,120,.3,.0008); brs,n=mat('brass'); n.out(n.bsdf((.78,.53,.20),.24,Metallic=1.)); fea=m_col('trouser')

    for sd in (-1,1):
        g=R['grips'][int(sd>0)]
        perch=on_cuff(sd)
        p=foot_at(sd); r_=R['reach'][:,None]
        air=np.minimum(r_[:,0]/.62,1)*(1-perch); hip=np.stack([np.full(N,sd*.045),-.045+0*g,-.215-.075*air*(1-g)+.020*air*g],1); hip=hip*(1-perch[:,None])+np.stack([np.full(N,sd*.040),np.where(T_<15,-.095,-.015),np.full(N,-.235)],1)*perch[:,None]; ank=p+np.stack([0*g,-.030-.026*air*(1-g)-.026*air*g,.052-.076*air*(1-g)-.006*air*g],1)
        # foot frame: x sideways, y forward, z up in the body frame; pitches up when thrown at the prey
        pit=np.where(perch>.5,0,(np.radians(58)*(1-g)-np.radians(5)*g)*(1-perch)); up=np.broadcast_to([0,0,1.],(N,3)); fw=np.stack([np.full(N,sd*.10),np.cos(pit),np.sin(pit)],1); fw=nrm(fw)
        ff=frame(fw,up=np.stack([sd*.47*g,0*g,np.ones(N)],1))       # closed feet tilt outwards to sit on a rounded back or cuff
        foot=obj(None,f'foot{sd}',body); anim(foot,p,ff)
        def bone_anim(mesh_,A,B,ref=(0,0,1.)):
            o=obj(mesh_,parent=body)
            d=B-A
            anim(o,A,axes(d,np.broadcast_to(np.asarray(ref,float)+[0,.3,0],(N,3))))
            # Preserve the joins all the way from the body to the talons.
            length={'trouser':.17,'shank':.16}.get(mesh_.name.partition('.')[0],.06)
            fc(o,'scale',0,np.maximum(np.linalg.norm(d,axis=1),.001)/length)
            return o
        v,f,u=capsule((0,0,0),(.060,0,0),.0068,.0064,18,7); bone_anim(mesh('tars',v,f,u,mat=yel),p+np.array([0,-.004,.004]),ank)
        for k in range(9): v,f,u=loft(np.array([[.004+k*.006,0,.0003],[.0072+k*.006,0,.0010],[.0098+k*.006,0,.0004]]),[.0066,.0072,.0066],[.0066,.0072,.0066],16); bone_anim(mesh('scute',v,f,u,mat=yel),p+np.array([0,-.004,.004]),ank)
        def tr(u,a): u=np.asarray(u); q=.0065+.0105*np.sin(np.pi*np.clip(u,0,1)**.8)*(.5+.5*(1-u))+.004; q=q*np.sqrt(np.clip(u*9+.003,0,1)); return np.stack([(1-u)*.17-.01*(1-u)*0,q*np.cos(a),q*np.sin(a)],-1)
        def tc(u,a,x,y): q=np.abs(y-.5); c=np.array([.66,.56,.43])*(1-.0*u[:,None]); return np.where(((q<.10)&(x>.35)&(x<.92))[:,None],[.10,.065,.042],c)*(1-.25*(x<.3))[:,None]
        o=bone_anim(mesh('trouser',*(lambda P:(P[0],P[1],P[2],P[3]))(shingle(tr,15,13,.17,.075,.0035,tc,3)),mat=fea),ank,hip+0.)
        v,f,u=loft(np.stack([np.linspace(0,.16,9),0*np.arange(9),0*np.arange(9)],1),.005+.007*np.sin(np.linspace(.1,1,9)*3),.005+.007*np.sin(np.linspace(.1,1,9)*3),16); bone_anim(mesh('shank',v,f,u,mat=m_plain('shank',(.5,.42,.32),.9,90,.2,.001) if sd<0 else bpy.data.materials['shank']),ank,hip)
        for az,ln,nseg,w in ((4,.056,4,1.),(-34*sd,.040,3,1.02),(40*sd,.044,3,.92),(180-8*sd,.026,2,1.1)):   # toes: mid, inner, outer, hind

            # Hind toe locks first. A slight flexion delay progresses to the
            # outer toes, then down each toe from its base to its claw.
            delay=0. if abs(az)>90 else .007 if abs(az)<10 else .014 if az*sd<0 else .021
            gg=np.interp(T_-delay,T_,g)
            a=np.radians(-az)
            d0=np.array([np.sin(a),np.cos(a),0.])
            A=np.broadcast_to(d0*.006,(N,3)).copy()
            ang=np.radians(22-2*gg)
            l=ln/nseg
            for k in range(nseg+1):
                flex=np.interp(T_-.003*k,T_,gg)
                bend=np.radians(-(7+13*flex)*(4/(nseg+1))**.6)
                claw=k==nseg; ang=ang-np.radians(24)*flex*claw; ll=.027*w if claw else l; dirv=d0*np.cos(ang)[:,None]+np.array([0,0,1.])*np.sin(ang)[:,None]; zz=-d0*np.sin(ang)[:,None]+np.array([0,0,1.])*np.cos(ang)[:,None]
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

# The neck pivots at the chest, while the head can track independently.
HPH=R['hbeats']
def houbara():
    P=R['hp']
    fl=R['hfly']
    caught=T_>=TS
    M=R['hrot']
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

    q=np.linspace(0,1,14)
    C=np.stack([0*q,.27*q,.026*np.sin(q*np.pi)+.015*q],1)
    h=nrm(np.array([0.,1.,-.06]))
    rn=np.interp(q,[0,.2,.6,1],[.050,.034,.0215,.0205]); D_=np.gradient(C,axis=0); D_=nrm(D_)
    def neck(u,a,C=C,D_=D_,rn=rn):
        u=np.asarray(u); p=np.stack([np.interp(u,q,C[:,k]) for k in range(3)],-1); d=np.stack([np.interp(u,q,D_[:,k]) for k in range(3)],-1); r=np.interp(u,q,rn); X=np.array([1.,0,0]); Z=np.cross(X,d); return p+r[...,None]*(X*np.cos(a)[...,None]+Z*np.sin(a)[...,None])
    def nc(u,a,x,y): side=np.exp(-((np.abs(np.cos(a))-1)/.10)**2)*(np.sin(a)>-.45); c=np.where((np.sin(a)>.3)[:,None],[.50,.40,.29],[.70,.65,.56]); return c*(1-.93*np.clip(side,0,1))[:,None]+.012
    up=nrm(np.cross([1.,0,0],h)); c0=C[-1]+h*.012+up*.004; Rh=np.stack([[1.,0,0],h,up],1); X=lambda v:np.asarray(v)@Rh.T+c0
    s=np.linspace(0,1,16); hv=loft(np.stack([0*s,-.026+.066*s,.004*np.sin(s*3)-.004*s],1),.0195*np.sqrt(np.clip(1-(2*s-.92)**2,.0,1))**.8*(1-.25*s)+.001,.0205*np.sqrt(np.clip(1-(2*s-.92)**2,.0,1))**.8*(1-.25*s)+.001,20); cc=np.full((len(hv[0]),3),(.52,.39,.25)); cc[hv[0][:,2]<-.006]=(.72,.66,.56)
    bk=loft(np.stack([0*s,.028+.030*s,-.002-.005*s**2.5],1),.0066*(1-s**1.7)+.0003,.0058*(1-s**1.6)+.0003,12); parts=[shingle(neck,22,15,.15,.055,.003,nc,2,0.,.99),(lambda w:(w.reshape(-1,3),grid_faces(14,14,True),np.zeros((196,2)),np.full((196,3),(.4,.33,.25))))(neck(*np.meshgrid(q,np.linspace(0,6.283,14,endpoint=False),indexing='ij')))]
    neck_parts=parts
    parts=[(X(hv[0]),hv[1],hv[2],cc),(X(bk[0]),bk[1],bk[2],np.full((len(bk[0]),3),(.06,.055,.05)))]
    for sd in (-1,1): e_=capsule((sd*.0135,.010,.004),(sd*.0150,.0105,.004),.0048,.0048,14,6); parts.append((X(e_[0]),e_[1],e_[2],np.full((len(e_[0]),3),(.05,.03,.008))))
    r2=np.random.default_rng(5)
    for i in range(16): z=np.linspace(0,1,5)[:,None]; dd=nrm(np.array([r2.normal()*.25,-1,.45+r2.normal()*.2])); w=loft(np.array([r2.normal()*.004,.004-.02*r2.random(),.018])+dd*z*.045-np.array([0,0,.014])*z**2,[.0012,.003,.0028,.002,.0003],.0004,6,side=(1.,0,0)); parts.append((X(w[0]),w[1],w[2],np.full((len(w[0]),3),(.80,.76,.70) if i%3 else (.05,.04,.04))))

    alert=R['alert']
    pitch=(1-fl)*(.82+.43*alert+.067*np.sin(2*R['step']))-1.23*sm(TS,TS+.43,T_)
    yaw=.13*alert+.24*window(T_,13.48,13.68,13.96,14.23)
    def aim(a,b):
        return frame(np.stack([np.sin(a)*np.cos(b),np.cos(a)*np.cos(b),np.sin(b)],1))
    origin=np.tile([0.,.15,.035],(N,1))
    neck_rot=aim(yaw,pitch)
    neck_obj=obj(mesh('neck',*join(neck_parts),mm),parent=root)
    anim(neck_obj,origin,neck_rot)
    head_rot=aim(yaw*1.9,alert*.42-.12*(1-fl)-1.02*sm(TS,TS+.41,T_))
    head_obj=obj(mesh('hhead',*join(parts),mm),parent=root)
    anim(head_obj,origin+mv(neck_rot,C[-1])-mv(head_rot,C[-1]),head_rot)
    leg=m_plain('hleg',(.50,.43,.26),.6,120,.2,.0005)

    def limb(a,b,r0,r1):
        o=obj(mesh('hleg',*capsule((0,0,0),(1.,0,0),r0,r1,10,4),mat=leg),parent=root)
        anim(o,a,axes(b-a,np.tile([1.,0.,0.],(N,1))))
        fc(o,'scale',0,np.linalg.norm(b-a,axis=1))

    for sd in (-1,1):
        phase=R['step']+np.pi*(sd>0)
        u=(phase/(2*np.pi))%1
        # In stance the foot recedes at the precise ground velocity.
        swing=np.clip((u-.43)/.57,0,1)
        dx=.45*.43-.90*u+.90*sm(0,1,swing)
        lift=.10*np.sin(np.pi*swing)**2
        foot=np.stack([T_*0+sd*.042,dx,height(P[:,0]+sd*.042,P[:,1]+dx)+.007-P[:,2]+lift],1)
        fly=sm(16.05,16.50,T_)
        foot+=(np.array([sd*.04,-.35,-.055])-foot)*fly[:,None]
        hip=np.tile([sd*.035,0,-.05],(N,1))
        knee=.5*(hip+foot)+np.stack([0*T_,-.068*(1-fly),-.035*fly],1)
        limb(hip,knee,.015,.008)
        limb(knee,foot,.008,.005)
        toes=[capsule((0,0,0),(.045*np.sin(z),.045*np.cos(z),-.005),.004,.002) for z in (-.48,0,.48)]
        toe_obj=obj(mesh('hlegtoes',*join(toes),mat=leg),parent=root)
        anim(toe_obj,foot,aim(T_*0,-np.pi*fly))
    mats=dict(prim=m_feather('hprim',(.025,.022,.022),(.80,.77,.70),(.06,.05,.05),0,None,tip=None),sec=m_feather('hsec',(.030,.025,.024),(.7,.65,.6),(.62,.56,.48),0),skin=bpy.data.materials['wingskin'],tone=(.44,.29,.15),edge=(.62,.48,.31),under=(.76,.71,.62),spot=(.66,.58,.47))
    open_=fl*(1.-.40*sm(TS,TS+.19,T_)-.55*sm(TS+.3,TS+1.0,T_)); F=1-open_; am=fl*(1-.20*sm(TS,TS+.09,T_))*(1-sm(TS+.1,TS+.6,T_)); El=.12+.75*am*np.cos(HPH)-.42*caught*sm(TS+.3,TS+1.,T_)-.12*F*(~caught); lag=.35*am*np.sin(HPH)
    for s in (-1,1): wing('HL' if s<0 else 'HR',root,s,El,lag,F,(s*.060,.10,.045),1.12,mats,np.radians(8)*am*np.sin(HPH),None,HPH)

    # Every particle originates at the actual grip position on the back.
    i0=int(TS*FPS)
    hit=P[i0]+M[i0]@np.array([0,.02,.084])
    q=np.linspace(0,1,8); fm=[vane('fl1',m_feather('fluff1',(.47,.315,.165),(.16,.09,.045),(.60,.46,.29),2,None,.18,inner=1.6),.24,.30,.8,.3,False,12,5),vane('fl2',m_feather('fluff2',(.78,.74,.67),(.3,.2,.1),(.85,.82,.76),0),.24,.30,.8,-.4,False,12,5)]
    vv=R['v'][i0]
    for i in range(55):
        delay=rs.uniform(0,.047)
        dt=np.clip(T_-TS-delay,0,None)
        start=R['hp'][np.argmin(abs(T_-TS-delay))]+M[i0]@np.array([(-1)**i*.043,.02,.084])
        v0=vv*rs.uniform(.25,.85)+rs.normal(size=3)*[2.6,2.6,2.0]+[0,0,.6]; k=rs.uniform(1.4,3.6); p=start+rs.normal(size=3)*.011+v0*((1-np.exp(-k*dt))/k)[:,None]+np.outer(dt,[.25,.1,-.35])+np.stack([np.sin(dt*6+i),np.cos(dt*5+i*2),0*dt],1)*.05*np.minimum(dt,1)[:,None]
        z=height(p[:,0],p[:,1])+.01; p[:,2]=np.maximum(p[:,2],z); w=rs.uniform(2,13); ax=rs.normal(size=3); x=nrm(np.stack([np.cos(dt*w+i),np.sin(dt*w*.8+i),.5*np.sin(dt*w*.6)],1)); o=obj(fm[i%2]); anim(o,p,axes(x,nrm(ax)[None].repeat(N,0)),(rs.uniform(.013,.046),)*3); hide(o,(T_>=TS+delay)&(T_<TC))

    # Small sprays at push-off, settling under gravity on the local slope.
    sand=m_plain('sandfleck',(.52,.31,.14),.9)
    fleck=mesh('sandfleck',*capsule((0.,0.,0.),(.005,0.,0.),.004,.003,5,3),mat=sand)
    for j in range(36):
        at=15.74+.016*j
        k=np.argmin(abs(T_-at))
        pos=P[k]+[rs.normal()*.07,-.16,0]
        pos[2]=height(*pos[:2])+.008
        dt=np.maximum(T_-at,0)
        launch=[rs.normal()*.65,-rs.uniform(.55,2.8),rs.uniform(.53,2.1)]
        path=pos+np.outer(dt,launch)-np.outer(dt*dt,[0.,0.,4.905])
        grain=obj(fleck)
        anim(grain,path,I3)
        hide(grain,(dt>0)&(path[:,2]>=height(path[:,0],path[:,1])))
