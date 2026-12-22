"""Blender helpers: meshes, node trees, baked keyframes, lofts, capsules, shingled feathers."""
import bpy, numpy as np
from mathutils import Matrix
def mesh(name,v,f,uv=None,col=None,mat=None,smooth=True):
    v=np.asarray(v,np.float32); f=np.asarray(f,np.int32); k=f.shape[1]; me=bpy.data.meshes.new(name)
    me.vertices.add(len(v)); me.vertices.foreach_set('co',v.ravel()); me.loops.add(f.size); me.loops.foreach_set('vertex_index',f.ravel())
    me.polygons.add(len(f)); me.polygons.foreach_set('loop_start',np.arange(0,f.size,k,dtype=np.int32)); me.polygons.foreach_set('use_smooth',np.full(len(f),smooth,bool))
    if uv is not None: me.uv_layers.new(name='UVMap').uv.foreach_set('vector',np.asarray(uv,np.float32)[f].ravel())
    if col is not None: me.attributes.new('col','FLOAT_VECTOR','POINT').data.foreach_set('vector',np.asarray(col,np.float32).ravel())
    me.update()
    if mat: me.materials.append(mat)
    return me
def obj(me,name=None,parent=None,M=None):
    o=bpy.data.objects.new(name or (me.name if me else 'empty'),me); bpy.context.scene.collection.objects.link(o); o.rotation_mode='QUATERNION'
    if parent: o.parent=parent
    if M is not None: o.matrix_basis=Matrix(np.asarray(M).tolist())
    return o
def fc(o,path,idx,vals):
    if not o.animation_data: o.animation_data_create()
    a=o.animation_data.action
    if not a: a=bpy.data.actions.new(o.name); o.animation_data.action=a
    if hasattr(a, "fcurve_ensure_for_datablock"):
        c=a.fcurve_ensure_for_datablock(o,path,index=idx) if idx is not None else a.fcurve_ensure_for_datablock(o,path)
    else:
        c=a.fcurves.new(data_path=path,index=idx or 0)
    n=len(vals); c.keyframe_points.add(n); q=np.empty(2*n,np.float32); q[::2]=np.arange(n); q[1::2]=vals; c.keyframe_points.foreach_set('co',q); c.keyframe_points.foreach_set('interpolation',np.ones(n,np.int32)); c.update()
def quat(R):
    R=np.asarray(R,float); m=R; K=np.zeros((len(R),4,4))
    K[:,0,0]=m[:,0,0]+m[:,1,1]+m[:,2,2]
    for i,(a,b) in enumerate(((2,1),(0,2),(1,0))): K[:,0,i+1]=K[:,i+1,0]=m[:,a,b]-m[:,b,a]
    for i in range(3):
        for j in range(3): K[:,i+1,j+1]=m[:,i,j]+m[:,j,i]-(m[:,0,0]+m[:,1,1]+m[:,2,2] if i==j else 0)
    q=np.linalg.eigh(K)[1][:,:,-1]
    s=np.sign((q[1:]*q[:-1]).sum(1)); s[s==0]=1; q[1:]*=np.cumprod(s)[:,None]; return q
def anim(o,P,R,S=None):
    q=quat(R)
    for i in range(3): fc(o,'location',i,P[:,i])
    for i in range(4): fc(o,'rotation_quaternion',i,q[:,i])
    if S is not None: o.scale=S
def hide(o,vis):
    for p in ('hide_render','hide_viewport'): fc(o,p,None,(~np.asarray(vis,bool)).astype(float))
def grid_faces(a,b,wrap=False):
    i,j=np.meshgrid(np.arange(a-1),np.arange(b if wrap else b-1),indexing='ij'); k=(j+1)%b; return np.stack([i*b+j,(i+1)*b+j,(i+1)*b+k,i*b+k],-1).reshape(-1,4)
def loft(C,rx,rz,m=24,up=(0,0,1.),side=None):
    """tube along points C with elliptical radii; returns v,f,uv"""
    C=np.asarray(C,float); T=np.gradient(C,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True)+1e-9
    X=np.cross(T,np.broadcast_to(up,T.shape)) if side is None else np.broadcast_to(side,T.shape); X=X/(np.linalg.norm(X,axis=1,keepdims=True)+1e-9); Z=np.cross(X,T)
    a=np.linspace(0,2*np.pi,m,endpoint=False); rx=np.broadcast_to(rx,len(C)); rz=np.broadcast_to(rz,len(C))
    v=C[:,None]+X[:,None]*(rx[:,None]*np.cos(a))[...,None]+Z[:,None]*(rz[:,None]*np.sin(a))[...,None]
    uv=np.stack(np.meshgrid(np.linspace(0,1,len(C)),a/(2*np.pi),indexing='ij'),-1); return v.reshape(-1,3),grid_faces(len(C),m,True)[:,::-1],uv.reshape(-1,2)
def capsule(a,b,ra,rb,m=14,k=6):
    a,b=np.asarray(a,float),np.asarray(b,float); d=b-a; L=np.linalg.norm(d); d/=L; q=np.linspace(0,np.pi/2,k)
    s=np.r_[-ra*np.cos(q),L+rb*np.sin(q)]; r=np.r_[ra*np.sin(q),rb*np.cos(q)]; up=(0,0,1.) if abs(d[2])<.9 else (1.,0,0)
    C=a+d*s[:,None]; X=np.cross(d,up); X/=np.linalg.norm(X); Z=np.cross(X,d); t=np.linspace(0,2*np.pi,m,endpoint=False)
    v=C[:,None]+(X*np.cos(t)[:,None]+Z*np.sin(t)[:,None])[None]*np.maximum(r,1e-5)[:,None,None]
    uv=np.stack(np.meshgrid(s/L,t/(2*np.pi),indexing='ij'),-1); return v.reshape(-1,3),grid_faces(2*k,m,True)[:,::-1],uv.reshape(-1,2)
def join(parts):
    o=0; V=[];F=[];U=[];C=[]
    for p in parts: V.append(p[0]);F.append(p[1]+o);U.append(p[2]);o+=len(p[0]); C.append(p[3] if len(p)>3 else np.zeros((len(p[0]),3)))
    return np.vstack(V),np.vstack(F),np.vstack(U),np.vstack(C)
def shingle(surf,rows,cols,length,width,lift,color,seed=0,a0=.02,a1=.97):
    """overlapping small feathers on surf(u,ang)->pos; u runs head to tail"""
    r=np.random.default_rng(seed); U,V,C,X=[],[],[],[]; nu,nv=6,5
    for i in range(rows):
        u0=a0+(a1-a0)*i/rows
        for j in range(cols): U.append(u0+r.normal()*.15/rows); V.append(2*np.pi*(j+.5*(i%2)+r.normal()*.08)/cols)
    U,V=np.array(U),np.array(V); s=np.linspace(0,1,nu); w=np.linspace(-1,1,nv); n=len(U)
    prof=np.sqrt(np.clip(1-(np.abs(s-.45)/.56)**3,0.0,1)); L=length*(1+.15*r.normal(size=n))
    uu=(U[:,None,None]+L[:,None,None]*s[None,:,None])*np.ones((1,1,nv)); vv=V[:,None,None]+width*prof[None,:,None]*w[None,None,:]*2*np.pi
    uu=np.clip(uu,0,1.0); P=surf(uu,vv); e=1e-3; du=surf(np.clip(uu+e,0,1),vv)-surf(np.clip(uu-e,0,1),vv); dv=surf(uu,vv+e)-surf(uu,vv-e)
    N=np.cross(du,dv); N/=np.linalg.norm(N,axis=-1,keepdims=True)+1e-12; c=surf(uu,vv*0)*.5+surf(uu,vv*0+np.pi)*.5; N*=np.sign(((P-c)*N).sum(-1,keepdims=True)+1e-12)
    P=P+N*(lift*(.15+s[None,:,None]**1.5*(1+.4*r.random(n))[:,None,None])-lift*.25*w[None,None]**2)[...,None]
    f=(grid_faces(nu,nv)[None]+np.arange(n)[:,None,None]*nu*nv).reshape(-1,4); uv=np.stack(np.broadcast_arrays(s[None,:,None],(w*.5+.5)[None,None]),-1); uv=np.broadcast_to(uv,(n,nu,nv,2)).reshape(-1,2)
    return P.reshape(-1,3),f,uv,color(uu.ravel(),vv.ravel(),uv[:,0],uv[:,1])
class NT:
    def __init__(s,nt): s.nt=nt; nt.nodes.clear()
    def n(s,t,i=None,**p):
        d=s.nt.nodes.new(t)
        for k,v in p.items(): setattr(d,k,v)
        for k,v in (i or {}).items(): s.put(d.inputs[k],v)
        return d
    def put(s,k,v):
        if isinstance(v,bpy.types.Node): v=v.outputs[0]
        if isinstance(v,bpy.types.NodeSocket): s.nt.links.new(v,k)
        else: k.default_value=(*v,1) if isinstance(v,tuple) and len(v)==3 and k.type=='RGBA' else v
    def m(s,op,a,b=0.,c=0.): return s.n('ShaderNodeMath',{0:a,1:b,2:c},operation=op).outputs[0]
    def mix(s,f,a,b,t='MIX'):
        d=s.nt.nodes.new('ShaderNodeMix'); d.data_type='RGBA'; d.blend_type=t; s.put(d.inputs[0],f); s.put(d.inputs[6],a); s.put(d.inputs[7],b); return d.outputs[2]
    def rng(s,v,a,b,c=0.,d=1.): return s.n('ShaderNodeMapRange',{0:v,1:a,2:b,3:c,4:d},interpolation_type='SMOOTHSTEP').outputs[0]
    def attr(s,k='col'): return s.n('ShaderNodeAttribute',attribute_name=k).outputs['Vector']
    def noise(s,v,sc,d=3.,r=.55,dist=0.): return s.n('ShaderNodeTexNoise',{'Vector':v,'Scale':sc,'Detail':d,'Roughness':r,'Distortion':dist}).outputs[0]
    def scl(s,v,k): return s.n('ShaderNodeVectorMath',{0:v,1:k},operation='MULTIPLY').outputs[0]
    def xyz(s,v): return s.n('ShaderNodeSeparateXYZ',{0:v}).outputs
    def bump(s,h,dist,st=1.,nrm=None):
        i={'Height':h,'Distance':dist,'Strength':st}
        if nrm: i['Normal']=nrm
        return s.n('ShaderNodeBump',i).outputs[0]
    def bsdf(s,col,rough=.6,nrm=None,**k):
        i={'Base Color':col,'Roughness':rough}; i.update(k)
        if nrm: i['Normal']=nrm
        return s.n('ShaderNodeBsdfPrincipled',i).outputs[0]
    def out(s,sh): s.n('ShaderNodeOutputMaterial',{0:sh})
def mat(name):
    m=bpy.data.materials.new(name); m.use_nodes=True; return m,NT(m.node_tree)
