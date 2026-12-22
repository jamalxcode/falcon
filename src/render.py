"""blender -b --factory-startup -P render.py -- OUTDIR WIDTH SPP FRAMES[a,b,c or a:b:step] [LOT]
Renders linear EXR frames. Finished frames are skipped; exits with status 3 while there is more to do."""
import sys,os,time; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from scene import *
a=sys.argv[sys.argv.index('--')+1:]; out,w,spp=a[0],int(a[1]),int(a[2]); fr=list(range(*map(int,a[3].split(':')))) if ':' in a[3] else [int(q) for q in a[3].split(',')]; lot=int(a[4]) if len(a)>4 else 10**6
os.makedirs(out,exist_ok=True); todo=[i for i in fr if not os.path.exists(f'{out}/f{i:04d}.exr')]
if todo:
    sc=build(w,w*9//16,spp,w<900); sc.render.use_file_extension=False
    for i in todo[:lot]:
        t=time.time(); sc.frame_set(i); sc.render.filepath=f'{out}/part{i}.exr'; bpy.ops.render.render(write_still=True); os.replace(f'{out}/part{i}.exr',f'{out}/f{i:04d}.exr'); print(f'@@ frame {i} {time.time()-t:.1f}s',flush=True)
sys.stdout.flush(); os._exit(3 if len(todo)>lot else 0)
