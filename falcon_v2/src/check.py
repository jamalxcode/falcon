"""Quick, deterministic flight tests. No image render or cache is needed.

    python src/check.py
    blender -b --factory-startup --python-exit-code 1 -P src/check.py -- --rig
"""
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import film as f
from world import height, FPS, N, nrm

def angle(a,b):
    dot = (nrm(a)*nrm(b)).sum(-1)
    return np.rad2deg(np.arccos(np.clip(dot,-1,1)))


class Performance(unittest.TestCase):
    def test_clock(self):
        self.assertEqual((N,FPS), (900,30))
        np.testing.assert_allclose(f.screen, np.arange(N)/FPS)
        beats = np.array([f.TL,f.TS,f.TC,f.TT])
        np.testing.assert_allclose(f.t[np.rint(beats*FPS).astype(int)], beats)
        rate = np.diff(f.t)*FPS
        self.assertGreater(rate.min(), .49)
        self.assertLess(rate.max(), 1.10)
        np.testing.assert_allclose(rate[f.contact-4:f.contact+4], .5)

    def test_rotation_frames(self):
        for name in ('head','body','hrot'):
            r = f.R[name]
            self.assertEqual(r.shape, (N,3,3))
            np.testing.assert_allclose(np.linalg.det(r), 1., atol=1e-7)
            err = r.swapaxes(1,2)@r - np.eye(3)
            self.assertLess(np.max(np.abs(err)), 1e-7)
        for name,values in f.R.items():
            self.assertTrue(np.isfinite(values).all(), name)

    def test_blink_cut(self):
        travel = np.linalg.norm(np.diff(f.eye,axis=0),axis=1)
        jumps = np.flatnonzero(travel > 2)
        np.testing.assert_array_equal(jumps,[round(f.TC*FPS)-1])
        self.assertTrue((f.lid[jumps]>.99).all())
        self.assertTrue((f.lid[jumps+1]>.99).all())
        self.assertLess(abs(f.speed[jumps[0]]-f.speed[jumps[0]+1]),2.)

    def test_clearance(self):
        eye = f.eye
        clearance = eye[:,2]-height(eye[:,0],eye[:,1])
        self.assertGreater(clearance.min(),1.)
        trough = (f.t>17.3)&(f.t<18.)
        self.assertLess(clearance[trough].min(),1.8)
        hp = f.hp
        self.assertGreater((hp[:,2]-height(hp[:,0],hp[:,1])).min(),.30)

    def test_glide(self):
        gliding = (f.t>9.9)&(f.t<11.1)
        self.assertGreater(gliding.sum(),FPS)
        self.assertTrue((f.amp[gliding]==0.).all())
        self.assertTrue((f.fold[gliding]==0.).all())

    def test_turn_rate(self):
        angle_per_frame = angle(f.HEAD[:-1,:,1],f.HEAD[1:,:,1])
        visible = f.lid[:-1] < .97
        self.assertLess(angle_per_frame[visible].max(),11.)

    def test_quarry_in_frame(self):
        rays = f.hp - f.eye
        aim = angle(rays, f.HEAD[:,:,1])
        chase = (f.t>12.85)&(f.t<f.TS)
        self.assertTrue((aim[chase] < .5*f.half[chase]).all())
        self.assertTrue((f.half>0).all())
        self.assertLess(f.half.max(),75.)

    def test_evasive_turn(self):
        chase = (f.t>17.62)&(f.t<18.7)
        self.assertGreater(np.ptp(f.hp[chase,0]),2.)
        self.assertGreater(np.ptp(f.bank[chase]),.95)
        self.assertLess(f.t[chase][np.argmin(f.hp[chase,0])],
                        f.t[chase][np.argmin(f.eye[chase,0])])

    def test_interception(self):
        i = f.contact
        np.testing.assert_allclose(f.hp[:i+1],f.free[:i+1],atol=1e-8)
        np.testing.assert_allclose(f.eye[i]+f.BODY[i]@f.feet[i],
                                  f.hp[i]+f.hrot[i]@f.back,atol=1e-7)
        d = np.linalg.norm(f.eye-f.hp,axis=1)
        self.assertGreater(d.min(),.34)
        self.assertTrue((np.diff(d[i-10:i+1])<0.).all())
        a,b = f.grips
        self.assertLess(max(a[i],b[i]),.05)
        self.assertGreater(a[i+3]-b[i+3],.25)
        self.assertGreater(min(a[i+10],b[i+10]),.99)

    def test_handoff(self):
        handing = (f.t>=27.8)&(f.t<=28.31)
        np.testing.assert_allclose(f.hp[handing],f.support[handing],atol=1e-7)
        self.assertLess(f.grip[round(27.866*FPS)],.20)
        self.assertGreater(f.grip[round(28.1*FPS)],.90)
        self.assertGreater(np.ptp(f.cuff[:,2]),.065)

class Rig(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import bpy, birds
        bpy.ops.wm.read_factory_settings(use_empty=True)
        birds.falcon()
        birds.houbara()
        cls.scene = bpy.context.scene

    def test_foot_contact(self):
        for i in (0,110,582,590,611,642,691,711,754,800,821,845,853):
            self.scene.frame_set(i)
            for side in (-1,1):
                actual=np.array(self.scene.objects[f'foot{side}'].matrix_world.translation)
                if i<150 or i>840:
                    offset=side*.034*(-1 if f.cut[i] else 1)
                    target=f.cuff[i]+[offset,0.,0.]
                else:
                    target=f.hp[i]+f.hrot[i]@[side*.046,.02,.084]
                np.testing.assert_allclose(actual,target,atol=.005,err_msg=f'Foot {side}, frame {i}')

    def test_wing_surfaces(self):
        import bpy
        for i in (160,303,506,580,590,795,835):
            self.scene.frame_set(i)
            depsgraph=bpy.context.evaluated_depsgraph_get()
            for label in ('WL','WR','HL','HR'):
                obj=self.scene.objects[label+'skin'].evaluated_get(depsgraph)
                verts=obj.data.vertices
                xyz=np.empty(len(verts)*3,np.float32)
                verts.foreach_get('co',xyz)
                self.assertTrue(np.isfinite(xyz).all())
                self.assertLess(np.max(np.abs(xyz)),.85)
                world=np.asarray(obj.matrix_world)
                eye=np.linalg.solve(world[:3,:3],f.eye[i]-world[:3,3])
                distances=np.linalg.norm(xyz.reshape(-1,3)-eye,axis=1)
                self.assertGreater(distances.min(),.024)

if __name__=='__main__':
    loader=unittest.defaultTestLoader
    tests=loader.loadTestsFromTestCase(Performance)
    if '--rig' in sys.argv:
        tests.addTests(loader.loadTestsFromTestCase(Rig))
    result=unittest.TextTestRunner(verbosity=2).run(tests)
    if not result.wasSuccessful():
        raise RuntimeError('Flight checks failed')
