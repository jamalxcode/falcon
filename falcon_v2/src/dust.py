"""Spindrift streaming over windward lips and through the low passage."""
from pathlib import Path
from world import np, height

rng=np.random.default_rng(4321)
x=rng.uniform(-52,95,7500)
y=rng.uniform(-15,382,7500)
z=height(x,y)
# Local maxima across wind, plus a few pockets near the camera.
crest=(z>height(x-2.2,y-.43))&(z>height(x+2.2,y+.43))
x=np.r_[x[crest],17.7,20.1,23.8,21.5,17.3,1.6,-2.7,-5.3]
y=np.r_[y[crest],304,312,316,332,344,11.5,4.2,13.8]
X=np.repeat(x,360)+rng.normal(0,.46,len(x)*360)
Y=np.repeat(y,360)+rng.normal(0,1.64,len(X))
H=height(X,Y)+.014+rng.exponential(.042,len(X))
points=np.column_stack([X,Y,H,rng.random(len(X)),rng.uniform(.47,1.5,len(X))])
out=Path(__file__).resolve().parents[1]/'build/cache/dust.bin'
with out.open('wb') as f:
    np.array([len(X)],'<u4').tofile(f)
    points.astype('<f4').tofile(f)
