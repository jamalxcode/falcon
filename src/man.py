"""blender -b -P man.py : drapes the falconer's robe, cloak and headscarf with a cloth simulation; writes build/man.npz"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from bl import *; from world import *
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
OUT={}
def remesh(name,parts,vox,sm=6):
    v,f,_,_=join(parts); o=obj(mesh(name,v,f)); m=o.modifiers.new('r','REMESH'); m.mode='VOXEL'; m.voxel_size=vox; m=o.modifiers.new('s','SMOOTH'); m.iterations=sm; m.factor=.5
    d=bpy.context.evaluated_depsgraph_get(); me=bpy.data.meshes.new_from_object(o.evaluated_get(d)); bpy.data.objects.remove(o); q=obj(me,name); q.data.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool)); return q
def ell(c,r,m=28,k=16):
    q=np.linspace(0,np.pi,k); a=np.linspace(0,2*np.pi,m,endpoint=False); v=np.stack([np.outer(np.sin(q),np.cos(a)),np.outer(np.sin(q),np.sin(a)),np.outer(np.cos(q),np.ones(m))],-1).reshape(-1,3)*r+c; return v,grid_faces(k,m,True),np.zeros((len(v),2))
def dump(o,key):
    d=bpy.context.evaluated_depsgraph_get(); e=o.evaluated_get(d); me=e.to_mesh(); v=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',v); me.calc_loop_triangles(); f=np.empty(len(me.loop_triangles)*3,np.int32); me.loop_triangles.foreach_get('vertices',f); OUT[key+'_v']=v.reshape(-1,3); OUT[key+'_f']=f.reshape(-1,3); print('@@',key,len(me.vertices)); e.to_mesh_clear()
cap=lambda a,b,r,q=None:capsule(a,b,r,q or r)
H=np.array([0,.02,1.63])                                   # head centre; the man faces +y
EL=np.array([-.27,.08,1.13]); WR=np.array([-.27,.38,1.235]); SHL=np.array([-.19,-.02,1.42]); SHR=np.array([.19,-.02,1.42]); ER=np.array([.27,-.03,1.12]); WRR=np.array([.20,.16,.95])
# inner body used only as the collider
body=remesh('body',[cap((0,-.01,.95),(0,-.01,1.34),.155,.165),cap(SHL,SHR,.075),cap((0,-.01,1.4),H-[0,0,.05],.062),cap((-.09,0,.05),(-.09,0,.95),.085,.12),cap((.09,.03,.05),(.09,0,.95),.085,.12),cap(SHL,EL,.055,.048),cap(EL,WR,.047,.036),cap(SHR,ER,.055,.048),cap(ER,WRR,.047,.036)],.016)
# head with brow, nose and eye sockets; the lower face is under the scarf
head=remesh('head',[ell(H+[0,-.012,.02],(.077,.098,.105)),ell(H+[0,.03,-.045],(.058,.062,.075)),cap(H+[0,.082,.012],H+[0,.108,-.026],.0095,.0155),cap(H+[-.040,.074,.026],H+[.040,.074,.026],.0125),ell(H+[-.036,.058,-.026],(.024,.022,.018)),ell(H+[.036,.058,-.026],(.024,.022,.018))],.0042,5)
dump(head,'head')
def collide(o,t=.006):
    m=o.modifiers.new('c','COLLISION'); o.collision.thickness_outer=t; o.collision.cloth_friction=18
collide(body); collide(head,.004)
def cloth(o,pin,grow,mass,bend,frames,wind=True,key=None,tens=18,selfc=True):
    g=o.vertex_groups.new(name='pin'); v=np.array([p.co for p in o.data.vertices]); w=pin(v)
    for i in np.nonzero(w>0)[0]: g.add([int(i)],float(w[i]),'REPLACE')
    m=o.modifiers.new('cl','CLOTH'); s=m.settings; s.quality=8; s.mass=mass; s.tension_stiffness=tens; s.compression_stiffness=tens; s.shear_stiffness=6; s.bending_stiffness=bend; s.vertex_group_mass='pin'; s.shrink_min=-grow; s.air_damping=1.5
    c=m.collision_settings; c.collision_quality=4; c.distance_min=.004; c.use_self_collision=selfc; c.self_distance_min=.003; m.point_cache.frame_start=1; m.point_cache.frame_end=frames; sc.frame_end=frames
    for i in range(1,frames+1): sc.frame_set(i)
    dump(o,key); return o
bpy.ops.object.effector_add(type='WIND',location=(1,2,1)); w=bpy.context.object; w.rotation_euler=(1.5708,0,-.6); w.field.strength=45; w.field.noise=2.5; w.field.flow=.4
hang=lambda q,c,r0,r1,m=90,k=80:loft(np.array(c),np.linspace(r0[0],r1[0],len(c)),np.linspace(r0[1],r1[1],len(c)),m)
# thobe
rb=remesh('robe',[capsule((0,0,.22),(0,-.01,1.32),.255,.185,40),capsule((0,0,.12),(0,0,.5),.27,.24,40),cap(SHL,SHR,.092),cap((0,-.01,1.38),(0,0,1.47),.080),cap(SHL,EL,.078,.082),cap(EL,WR-[0,.05,.01],.080,.072),cap(SHR,ER,.078,.082),cap(ER,WRR,.080,.080)],.0125,5)
rb.data.materials.clear(); v=np.array([p.co for p in rb.data.vertices]); v[:,2]=np.maximum(v[:,2],.03); rb.data.vertices.foreach_set('co',v.astype(np.float32).ravel())
robe=cloth(rb,lambda v:np.maximum((v[:,2]>1.44)*1.,((v[:,1]>.315)&(v[:,0]<-.18))*1.),.10,.25,.35,55,key='robe')
bpy.context.view_layer.objects.active=robe; bpy.ops.object.modifier_apply(modifier='cl'); collide(robe,.004)
# cloak (bisht): an open-fronted sheet over both shoulders, hanging behind the arms
a=np.linspace(np.radians(118),np.radians(422),150); z=np.linspace(0,1,105); V=[]
for q in z:
    r=.20+.12*q+.07*np.sin(np.pi*min(1,q*2.2)); s=1.32-.12*q if q>.02 else 1.2; zz=1.475-.05*np.abs(np.cos(a))-1.30*q; V.append(np.stack([np.cos(a)*r*s,np.sin(a)*r*.92-.045,zz],1))
V=np.array(V); V[0,:,:2]*=.52; V[1,:,:2]*=.72; V[2,:,:2]*=.88
cl=obj(mesh('cloak',V.reshape(-1,3),grid_faces(105,150)))
cloak=cloth(cl,lambda v:(v[:,2]>1.415)*1.,.03,.35,.8,60,key='cloak'); 
# headscarf (ghutra): shell over the crown and shoulders with the face left open, bound by the agal
th=np.linspace(np.radians(90+58),np.radians(90+360-58),130); V=[]
for q in np.linspace(0,1,95):
    if q<.42: p=q/.42*np.pi*.5; r=np.sin(p); rx,ry,zz=.092*r,.116*r,H[2]+.02+.122*np.cos(p); 
    else: p=(q-.42)/.58; rx,ry,zz=.092+.115*p**1.1,.116+.055*p,H[2]+.02-.42*p
    open_=smooth(.22,.42,q); A=np.linspace(np.radians(90),np.radians(450),130)*(1-open_)+th*open_
    V.append(np.stack([rx*np.cos(A),ry*np.sin(A)-.008,np.full(130,zz)],1))
V=np.array(V); sf=obj(mesh('scarf',V.reshape(-1,3),grid_faces(95,130)))
scarf=cloth(sf,lambda v:(v[:,2]>H[2]+.055)*1.,.05,.2,.25,55,key='scarf')
# face wrap: folded cloth across nose, jaw and throat
P=[]
for k,(zc,rx,ry,r,tilt) in enumerate([(-.030,.079,.108,.013,.22),(-.050,.083,.110,.016,.12),(-.075,.085,.106,.019,.0),(-.105,.088,.100,.022,-.1),(-.135,.095,.097,.026,.05),(-.165,.105,.10,.030,.1)]):
    a=np.linspace(0,2*np.pi,120,endpoint=False); C=np.stack([rx*np.cos(a),ry*np.sin(a),zc+tilt*.10*np.sin(a)+.004*np.sin(3*a+k)],1)+H-[0,.012,0]; C=np.vstack([C,C[:2]]); P.append(loft(C,r*.62*(1+.2*np.sin(np.arange(122)*.37+k)),r*(1+.15*np.sin(np.arange(122)*.21+k)),12))
wr=remesh('wrap',P,.0055,4); cloth(wr,lambda v:((v[:,1]<H[1]-.02)|(v[:,2]>H[2]-.022))*1.,.12,.2,.12,25,key='wrap',selfc=False)
# gloved left fist and bare right hand
def fist(o,s=1.,rot=0):
    o=np.array(o); c,q=np.cos(rot),np.sin(rot); R=lambda p:o+s*np.array([p[0],p[1]*c-p[2]*q,p[1]*q+p[2]*c]); P=[cap(R((0,-.02,0)),R((0,.045,.003)),.034*s),cap(R((-.018,.05,.014)),R((.018,.05,.014)),.026*s)]
    for i in range(4):
        x=-.031+.0205*i; P+=[cap(R((x,.055,.018)),R((x*.95,.088,.004)),.0135*s,.0125*s),cap(R((x*.95,.088,.004)),R((x*.9,.076,-.026)),.0125*s,.0115*s),cap(R((x*.9,.076,-.026)),R((x*.9,.050,-.024)),.0115*s,.0105*s)]
    return P+[cap(R((.036,.01,.006)),R((.040,.048,-.008)),.0155*s,.0135*s),cap(R((.040,.048,-.008)),R((.018,.080,-.018)),.0135*s,.011*s)]
gl=remesh('glove',fist(WR+[0,.045,.012],1.18,.33),.0045,3); dump(gl,'glove'); hd=remesh('hand',fist((0,0,0),.95),.0040,3); dump(hd,'hand')
np.savez_compressed(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../build/man.npz'),**OUT); print('@@ done')
