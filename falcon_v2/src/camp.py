"""Static landmarks to the sides of the flight path. All coordinates in metres."""
import numpy as np
from bl import mat, mesh, obj, capsule, loft, grid_faces
from world import height


def landmarks():
    """A woven goat-hair tent, coffee rug, tethered dromedary and an outcrop."""
    colors = {
        'wool': (.034, .021, .018), 'stripe': (.080, .049, .033),
        'madder': (.38, .028, .012), 'flax': (.77, .55, .32),
        'cord': (.39, .23, .105), 'timber': (.14, .066, .027),
        'brass': (.72, .38, .092), 'ochre': (.44, .212, .069),
        'umber': (.225, .082, .025), 'stone': (.27, .147, .069),
        'shale': (.17, .089, .042),
    }
    parts = {key: [] for key in colors}
    rng = np.random.default_rng(831)

    def place(origin, direction):
        a = np.radians(direction)
        rot = np.array([[np.cos(a), np.sin(a), 0], [-np.sin(a), np.cos(a), 0], [0, 0, 1]])
        xy = np.asarray(origin)
        def point(x, y, z=0.):
            return np.array([x, y, z]) @ rot + np.r_[xy, 0]
        def ground(x, y, z=0.):
            p = point(x, y, z)
            p[2] += float(height(*p[:2]))
            return p
        return point, ground

    def panel(color, vertices):
        parts[color].append((np.array(vertices), np.array([[0, 1, 2, 3]])))

    def rod(color, a, b, r, r2=None, sides=7):
        parts[color].append(capsule(a, b, r, r if r2 is None else r2, sides, 3)[:2])

    def tube(color, pts, widths, depths=None, sides=12, up=(0.,0.,1.)):
        parts[color].append(loft(pts, widths, widths if depths is None else depths,
                                 sides, up=up)[:2])

    # The black tent is open to the southeast. Let three ridge poles carry
    # the roof while both edges and the lines fall towards the dunes.
    p, floor = place((-15., 10.), 43.)
    base = floor(0., 0.)[2]
    def roof(x, y, drop=0.):
        sag = np.sin(np.pi * x / 3.15)**2
        edge = abs(y) / 2.15
        z = (base + .069*x + 2.95 - .51*sag - 1.12*edge**.76
             - .75*max(0., abs(x)-3.15) - .22*y + .022*np.sin(16*x) - drop)
        return p(x, y, z)
    for x in (-3.15, 0., 3.15):
        rod('timber', floor(x, 0., -.08), roof(x, 0., -.11), .055, .035)
    xs = np.linspace(-4.41, 4.41, 57)
    for s in (-1, 1):
        for i in range(8):
            yy = s*np.linspace(i, i+1, 3)*2.15/8.
            v = np.array([roof(x,y) for x in xs for y in yy])
            f = grid_faces(len(xs), len(yy))
            parts['wool' if i%2 else 'stripe'].append((v, f if s==1 else f[:,::-1]))
        y = s*2.15
        for x in (-4.41,-3.15,0.,3.15,4.41):
            top, pin = roof(x, y), floor(x*1.28, y*1.77)
            rod('timber', pin-[0,0,.07], pin+[0,0,.19], .034)
            rod('cord', top, pin+[0,0,.08], .012, sides=5)
            if abs(x)<4.4:
                rod('timber', floor(x, y, -.06), top, .038, .027)
        for i, (a,b) in enumerate(zip(xs[:-1], xs[1:])):
            for col, z, z1 in (('flax',0,.044), ('madder',.044,.26),
                               ('flax',.26,.295), ('wool',.295,.42)):
                panel(col, [roof(a,y,z), roof(b,y,z), roof(b,y,z1), roof(a,y,z1)])
            if i%2==0:
                mid = (a+b)/2
                panel('flax', [roof(x,y+s*.005,drop) for x,drop in
                               [(a,.15),(mid,.06),(b,.15),(mid,.24)]])
            # Screen the rear and ends, but leave a wide shaded entrance.
            if s==1 or abs(a+b)>6.3:
                g0,g1 = floor(a,y,-.055),floor(b,y,-.055)
                h0,h1 = roof(a,y,.42), roof(b,y,.42)
                for color,u,v in (('wool',0,.38),('stripe',.38,.61),
                                  ('flax',.61,.70),('wool',.70,1.)):
                    panel(color, [g0+(h0-g0)*u,g1+(h1-g1)*u,g1+(h1-g1)*v,g0+(h0-g0)*v])
        x = s*4.41
        for y in np.linspace(-2.15,2.15,17)[:-1]:
            b = y+4.30/16.
            panel('wool', [floor(x,y,-.06),floor(x,b,-.06),roof(x,b),roof(x,y)])
        rod('cord', roof(x,0.), floor(s*6.3,0.), .013, sides=5)

    # A striped floor rug, raised cushions and a brass dallah outside the tent.
    for i in range(30):
        x = -1.65 + i*.11
        col = ('wool','flax','madder','madder','madder','wool')[i%6]
        for y in np.linspace(-3.8,-1.5,10)[:-1]:
            panel(col, [floor(a,b,.025) for a,b in
                        [(x,y),(x+.11,y),(x+.11,y+.256),(x,y+.256)]])
    for x in (-1.42, 1.42):
        rod('madder',floor(x,-3.2,.18),floor(x,-1.93,.18),.205,.22,10)
    center = floor(-.55,-3.22,.02)
    pot = lambda x,z: center + p(x,0,z) - p(0,0)
    tube('brass', [pot(0,z) for z in (0,.07,.22,.33,.39,.43,.50,.515)],
         [.115,.15,.143,.081,.105,.12,.03,.002], up=(1.,0.,0.))
    tube('brass', [pot(x,z) for x,z in ((.055,.25),(.16,.27),(.24,.32),(.31,.44))],
         [.067,.045,.024,.01])
    a = np.linspace(-1.35,1.4,10)
    tube('brass',[pot(-.09-.113*np.cos(t),.27+.125*np.sin(t)) for t in a],.014,
         up=(0.,1.,0.))

    # One dromedary in profile. The hump rises out of the ribcage and
    # the neck follows an S curve. The feet land on the actual sand.
    p, floor = place((-8.4,11.6), 28.)
    base = floor(0.,0.)[2]
    def camel(x,y,z):
        return p(x,y,base+z+.11*x)
    def profile(rows, color='ochre', sides=14, upright=False):
        if upright:
            # Vertical stations keep the lower belly flat under the curved hump.
            a = np.linspace(0,2*np.pi,sides,endpoint=False)
            v = [camel(x,w*np.cos(t),z+d*np.sin(t)) for x,z,w,d in rows for t in a]
            parts[color].append((np.array(v),grid_faces(len(rows),sides,True)[:,::-1]))
        else:
            tube(color,[camel(x,0,z) for x,z,_,_ in rows],
                 [w for _,_,w,_ in rows],[d for _,_,_,d in rows],sides)
    profile([(-.95,1.57,.012,.03),(-.84,1.54,.235,.28),(-.64,1.56,.34,.385),
             (-.42,1.64,.36,.49),(-.25,1.738,.36,.60),(-.15,1.78,.35,.65),
             (-.05,1.788,.34,.65),(.04,1.76,.34,.62),
             (.14,1.71,.33,.56),(.32,1.56,.35,.42),(.59,1.54,.31,.365),
             (.78,1.52,.24,.27),(.87,1.55,.035,.035)],sides=20,upright=True)
    profile([(.47,1.59,.17,.2),(.8,1.54,.216,.196),(1.,1.59,.17,.162),
             (1.13,1.78,.128,.122),(1.17,2.05,.106,.109),(1.21,2.27,.088,.107),
             (1.30,2.38,.093,.10)])
    profile([(1.16,2.4,.02,.02),(1.25,2.405,.104,.118),(1.36,2.40,.115,.129),
             (1.51,2.349,.082,.087),(1.64,2.302,.082,.067),(1.685,2.30,.012,.021)])
    for sign in (-1,1):
        def side(x,y,z):
            return camel(x,sign*y,z)
        rod('umber',side(1.26,.074,2.445),side(1.22,.101,2.558),.045,.012)
        rod('wool',side(1.36,.109,2.425),side(1.37,.11,2.424),.014)
        rod('madder',side(1.29,.086,2.482),side(1.57,.084,2.292),.013)
        rod('madder',side(1.56,.084,2.394),side(1.58,.082,2.238),.015)
        for rear in (True,False):
            x = (-.74 if rear else .58) + sign*(.131 if rear else -.094)
            foot = floor(x,.20*sign,.07)
            hock = side(x+(-.09 if rear else .05),.21,.632)
            knee = side(x+(.144 if rear else 0.),.204,.961)
            rod('ochre',side(x,.168,1.53),knee,.164,.079)
            rod('ochre',knee,hock,.073,.056)
            rod('ochre',hock,foot+[0,0,.07],.046,.038)
            rod('umber',foot,foot+p(.127,0,-.01)-p(0,0),.068,.054)
    rod('umber',camel(-.85,0,1.74),camel(-1.03,0,.95),.042,.018)
    rod('wool',camel(-1.03,0,.96),camel(-1.05,0,.715),.047,.018)
    tether = floor(2.1,-.5,.08)
    rod('cord',camel(1.535,0,2.262),tether,.009)
    rod('timber',tether-[0,0,.09],tether+[0,0,.08],.023)

    # Low rocks on the opposite side give the outbound skim a scale cue.
    for cx,cy,r in ((6.34,8.8,.69),(6.96,9.4,.44),(5.36,8.6,.28),
                    (5.14,9.13,.18),(-5.4,5.46,.31),(-4.91,5.10,.18)):
        q = np.linspace(.008,np.pi-.008,6)
        a = np.linspace(0,2*np.pi,9,endpoint=False)
        d = np.stack([np.outer(np.sin(q),np.cos(a)),np.outer(np.sin(q),np.sin(a)),
                      np.outer(np.cos(q),np.ones_like(a))],-1).reshape(-1,3)
        v = d * r * [1.,.78,.67] * rng.uniform(.81,1.24,(len(d),1))
        v += [cx,cy,float(height(cx,cy))+.08*r]
        parts['stone' if r>.3 else 'shale'].append((v,grid_faces(6,9,True)))

    # Batch by material so this costs one object per colour, even for the trim.
    for color, geos in parts.items():
        if not geos:
            continue
        name = 'camp_'+color
        rgb = colors[color]
        m, n = mat(name)
        m.diffuse_color = (*rgb,1.)
        n.out(n.bsdf(rgb,.32 if color=='brass' else .85,Metallic=.63 if color=='brass' else 0.))
        vertices, faces, offset = [], [], 0
        for v, f in geos:
            vertices.append(v)
            faces.append(f+offset)
            offset += len(v)
        obj(mesh(name,np.vstack(vertices),np.vstack(faces),mat=m,
                 smooth=color not in ('stone','shale','wool','stripe','flax','madder')))
