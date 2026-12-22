"""Cache the evaluated Blender meshes and camera for the Embree renderer."""
from pathlib import Path
import os
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
from scene import build, bpy, R, SUN, N, np, smooth
from film import FACE, window

dest = Path(__file__).resolve().parents[1] / 'build/cache'
dest.mkdir(parents=True, exist_ok=True)
scene = build()
meshes = [ob for ob in scene.objects if ob.type == 'MESH']
# Instanced desert geometry only needs one copy. The four wing membranes
# and the houbara's neck use evaluated deformations on every frame.
geo = {ob.data.name: ob for ob in meshes}
indices = {name: i for i,name in enumerate(geo)}
dynamic = [ob for ob in geo.values() if ob.data.shape_keys or
           any(m.type in ('ARMATURE','LATTICE') for m in ob.modifiers)]
def moves(o):
    return o.animation_data or (o.parent and moves(o.parent))
motion = [ob for ob in meshes if moves(ob)]
order = motion + [ob for ob in meshes if not moves(ob)]
print('Cache',len(geo),len(order),len(motion), [o.name for o in dynamic],flush=True)

def field(seq,name,size,dtype=np.float32):
    x=np.empty((len(seq),size),dtype)
    seq.foreach_get(name,x.ravel())
    return x

def posnorm(mesh):
    return np.column_stack([field(mesh.vertices,k,3) for k in ('co','normal')])

def matrices(out,objects,graph):
    a=np.empty((len(objects),13),np.float32)
    for j,ob in enumerate(objects):
        ev=ob.evaluated_get(graph)
        a[j,:12]=np.asarray(ev.matrix_world)[:3,:].ravel()
        a[j,12]=int(not ev.hide_render)
    a.tofile(out)

def header():
    scene.frame_set(0)
    graph=bpy.context.evaluated_depsgraph_get()
    with (dest/'scene.bin').open('wb') as out:
        np.array([len(geo),len(order),len(motion),len(dynamic)],'<u4').tofile(out)
        for obj in geo.values():
            me=obj.data
            me.calc_loop_triangles()
            mat=me.materials[0]
            out.write(mat.name.encode()[:47].ljust(48,b'\0'))
            np.array([len(me.vertices),len(me.loop_triangles)],'<u4').tofile(out)
            np.array(mat.diffuse_color[:3],'<f4').tofile(out)
            uv=np.zeros((len(me.vertices),2),np.float32)
            if me.uv_layers:
                uv[field(me.loops,'vertex_index',1,np.int32).ravel()]=field(me.uv_layers.active.uv,'vector',2)
            col=np.zeros((len(me.vertices),3),np.float32)
            if 'col' in me.attributes:
                col=field(me.attributes['col'].data,'vector',3)
            np.column_stack((posnorm(me),uv,col)).astype('<f4').tofile(out)
            field(me.loop_triangles,'vertices',3,np.int32).tofile(out)
        np.array([indices[o.data.name] for o in order+dynamic],'<u4').tofile(out)
        matrices(out,order[len(motion):],graph)
    print('Geometry written', flush=True)

def camera():
    t=R['time']
    eye=R['eye']
    dist=lambda target: np.maximum(.04,np.linalg.norm(target-eye,axis=1))
    diopter=np.full(N,1/35.)
    def aim(d,w):
        diopter[:]=diopter*(1-w)+w/d
    aim(dist(FACE), window(t,2.65,3.22,4.05,4.5)+smooth(28.18,28.55,t))
    aim(.51,window(t,8.7,9.5,10.8,11.5))
    aim(dist(R['hp']+[0.,0.,.055]),window(t,12.4,12.88,20.15,20.81))
    aim(dist(FACE),window(t,23.2,23.5,27.15,27.52))
    aim(dist(R['cuff']),window(t,27.1,27.51,28.15,28.55))
    # Camera basis is right, forward, up. Keep physical seconds for the
    # membrane sweep and shutter. All exports use metres.
    data=np.column_stack((eye,R['head'].reshape(N,9),R['half'],diopter,
                         R['lid'],R['hood'],t,R['speed'],R['hp'],
                         np.broadcast_to(SUN,(N,3))))
    data.astype('<f4').tofile(dest/'camera.bin')

header()
camera()
frames=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
start=time.perf_counter()
for i in (list(map(int,frames)) if frames else range(N)):
    scene.frame_set(i)
    graph=bpy.context.evaluated_depsgraph_get()
    with (dest/f'{i}.tmp').open('wb') as out:
        matrices(out,motion,graph)
        for ob in dynamic:
            me=ob.evaluated_get(graph).data
            assert len(me.vertices)==len(ob.data.vertices), ob.name
            posnorm(me).tofile(out)
    os.replace(dest/f'{i}.tmp',dest/f'{i}.bin')
    if i%60==0: print(f'{i} frames in {time.perf_counter()-start:.2f}s',flush=True)
print('Cache complete.', flush=True)
sys.stdout.flush()
os._exit(0)
