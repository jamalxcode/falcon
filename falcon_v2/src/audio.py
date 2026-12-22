"""30 s of procedural 48 kHz stereo. Run with Python + NumPy or Blender -P audio.py -- out.wav."""
import os
import sys
import wave
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from film import R, TL, TS, TC, TT, G0
from world import FPS, N, smooth, nrm, gauss

SR = 48000
n = round(SR * N / FPS)
tau = 2*np.pi
t = np.arange(n)/SR
frames, action = R['t'], R['time']
rng = np.random.default_rng(312)
mix = np.zeros((n, 2))


def sample(curve, at=t):
    return np.interp(at, frames, curve)


def screen(at):
    """Map an action cue into the slowed and accelerated portions of the film."""
    return np.interp(at, action, frames)


def gate(x, a, b, c, d):
    return smooth(a,b,x) * (1-smooth(c,d,x))


def noise(lo, hi, length=n, tilt=-.35):
    """Smooth band edges, unit amplitude standard deviation."""
    f = np.fft.rfftfreq(length,1/SR)
    fft = np.fft.rfft(rng.normal(size=length))
    fft *= np.maximum(f, 20.)**tilt / np.sqrt((1+(lo/np.maximum(f,1))**6)*(1+(f/hi)**6))
    fft[0] = 0
    z = np.fft.irfft(fft,length)
    return z / max(z.std(),1e-10)


def drift(hz):
    # Low-rate control noise. Avoid an audio-rate FFT for the gust envelope.
    times = np.arange(0,t[-1]+2/hz,1/hz)
    return np.interp(t,times,rng.uniform(-1.,1.,len(times)))


def layer(at, x, level=1., pan=0.):
    i = round(at*SR)
    if i >= n or i+len(x)<=0:
        return
    y = x*level
    left = max(0,-i)
    right = min(len(y),n-i)
    block = mix[i+left:i+right]
    for k,side in enumerate((-1,1)):
        block[:,k] += (y*np.sqrt(.5*(1+side*pan)))[left:right]


def crossings(phase, angle=np.pi/2, period=tau):
    """Exact downstroke centres, including the half-speed section."""
    p = (phase-angle)/period
    j = np.nonzero(np.diff(np.floor(p))>0)[0]
    return frames[j]+(np.floor(p[j])+1-p[j])/(p[j+1]-p[j])/FPS


def swish(at, length, level, low, high, pan, rate=1., flutter=0.):
    m = max(32,round(SR*length))
    q = np.arange(m)/m
    e = np.sin(np.pi*q)**2*(1+flutter*np.sin(tau*q*7))
    layer(at-.5*length,noise(low*rate, high*rate, m)*e,level,pan)


def pressure(at, f, level, decay, pan=0.):
    q = np.arange(int(.40*SR))/SR
    x = tau*f*(q+.016*(1-np.exp(-34*q)))
    signal = (np.sin(x)+.22*np.sin(2*x)) * np.exp(-decay*q)*(1-np.exp(-700*q))
    layer(at,signal,level,pan)


def air_and_plumage():
    # Muffle the treble first under the hood. The airy sound between the
    # feathers remains audible as the head turns, including the silent glide.
    opening = 1-.965*smooth(.03,.88,sample(R['hood']))
    focus = sample(gate(action,12.45,13.30,14.03,14.79))
    impact = sample(gate(action,19.03,19.32,19.49,19.92))
    recall = gate(t,TC-.71,TC-.48,TC+.52,TC+.86)
    quiet = (1-.66*focus)*(1-.56*impact)*(1-.35*recall)
    speed = np.clip(sample(gauss(R['speed'],2.2))/53,0,1.14)
    # A pitch sweep from the changing flow over the folded wing. Vary
    # playback rate of band-limited air instead of adding a steady tone.
    pitch = (.32+.67*speed)*(1+.034*drift(13))*(1-.22*impact)
    index = np.cumsum(pitch)
    layer(0,noise(45,150),.021*(1-opening))
    # Low, centered wind pressure survives mono playback.
    layer(0,noise(48,197),.092*quiet*speed**1.38*(1+.17*drift(8)))
    for side in (-1,1):
        gust = 1+.38*drift(1.8)+.21*drift(9)
        layer(0,noise(110,670),.016*opening*quiet*gust,.72*side)
        layer(0,noise(690,2400),.004*opening**2*quiet*gust,.72*side)
        air = quiet * (1+.12*drift(4)+.19*drift(17))
        layer(0,noise(92,420),.095*air*speed**1.58,.76*side)
        layer(0,noise(385,1870),.073*air*speed**1.93,.68*side)
        layer(0,noise(1800,7350),.038*air*speed**2.32,.67*side)
        strand = np.interp(index,np.arange(n),noise(1120,1280))
        layer(0,strand,.049*speed**3.35*air,.60*side)
        direction = side*R['body'][:,:,0]
        attention = np.sum(direction*R['head'][:,:,1],1).clip(0,1)
        pan = .76*np.sum(direction*R['head'][:,:,0],1)
        level = sample((.008+.088*attention**2)*(1-R['fold']))
        layer(0,noise(1100,5500),level*quiet*speed*gust,sample(pan))
        swish(4.915,.32,.049,390,5100,.68*side,flutter=.22)
        swish(14.52,.42,.035,330,2900,.64*side)
        swish(17.12,.45,.068,520,4400,.75*side)
        swish(28.56,.48,.031,340,4600,.54*side)


def bell(at,side,level):
    q = np.arange(round(SR*.67))/SR
    f = (2930 if side<0 else 3440)*rng.uniform(.994,1.006)
    sig = sum(a*np.sin(tau*f*r*q+idx)*np.exp(-q*dc)
              for idx,(r,a,dc) in enumerate(((1,1,8),(1.503,.47,11),(2.04,.32,15),
                                              (2.71,.19,21),(3.88,.12,31))))
    opening = 1-.90*sample(R['hood'],at)
    layer(at, sig*(1-np.exp(-2700*q)),level*opening,.33*side)


def wings():
    load = gate(action,TS,TS+.24,27.61,27.88)
    rate = np.gradient(action)*FPS
    for at in crossings(R['phase']):
        amp = sample(R['amp'],at)
        if amp<.09 or at<4.9:
            continue
        weight = sample(load,at)
        speed = max(.55,sample(rate,at))
        stroke = amp*rng.uniform(.94,1.06)
        length = np.clip(.67/max(2.6,sample(R['fr'],at)),.125,.21)/speed
        tone = (1-.20*weight)*speed**.62
        swish(at,length,.105*stroke*(1+.43*weight),62,226,0.,tone)
        for side in (-1,1):
            # Project each wing separately into the listener's head frame.
            # A near wing grows louder and travels toward centre as we turn.
            direction = side*R['body'][:,:,0]
            pan = .74*sample(np.sum(direction*R['head'][:,:,0],1),at)
            front = sample(np.sum(direction*R['head'][:,:,1],1),at)
            level = .066*stroke*(1+.40*front)
            swish(at+rng.uniform(-.004,.004),length,level,360,4780,pan,tone,.20)
            swish(at+.057/speed,length*.77,level*.38,1700,6600,pan,tone,.27)
        if stroke>.5:
            bell(at+.027, rng.choice((-1,1)),.006*stroke)
    for at,count,level in ((1.36,2,.014),(2.76,2,.009),(4.57,3,.016),(TL-.04,6,.026),
                           (19.03,3,.016),(TS+.02,7,.026),(27.37,3,.020),
                           (TT-.04,6,.029),(28.29,3,.017),(28.91,2,.009)):
        for _ in range(count):
            bell(screen(at)+abs(rng.normal())*.075,rng.choice((-1,1)),level*rng.uniform(.45,1))


def houbara():
    offset = R['hp']-R['eye']
    dist = np.linalg.norm(offset,axis=1)
    pan = .89*np.sum(nrm(offset)*R['head'][:,:,0],1)
    # Deliberately bring the distant scuffs forward during visual fixation.
    for i, at in enumerate(crossings(R['step'],0,np.pi)):
        if at>=16.18:
            break
        level = .009+.022*gate(at,12.56,13.17,13.96,14.44)
        side = sample(pan,at)+.06*(-1)**i
        swish(at,.065,level,265,1260,side)
        swish(at+.027,.103,level*.57,1200,5250,side)
    for at in crossings(R['hbeats']):
        if at<16.08:
            continue
        rate = max(.5,sample(np.gradient(action)*FPS,at))
        strength = sample(R['hfly'],at)*(1-smooth(TS,TS+.44,at))
        level = strength*(.028+.111/(1+.38*sample(dist,at)))
        swish(at,.134/rate,level,200,2370,sample(pan,at),rate**.66,.20)
        swish(at+.033,.11/rate,.52*level,900,6700,sample(pan,at),rate**.66)
    # Takeoff and a pair of asymmetric washes for the dodge and response.
    swish(screen(16.15),.32,.051,430,4200,.04)
    swish(screen(17.74),.23,.088,540,5700,-.56)
    swish(screen(17.96),.29,.081,140,2280,.31)


def creak(at,length,level,pan):
    m = round(length*SR)
    q = np.arange(m)/m
    # A flexing seam gives short, irregular, increasingly spaced creaks.
    cycles = 13*q-7*q*q+1.7*q**3
    friction = (.14+.86*np.maximum(0,np.sin(tau*cycles))**2)
    x = noise(165,720,m)+.41*noise(1030,3900,m)
    layer(at,x*friction*np.sin(np.pi*q)**1.4,level,pan)


def foley():
    # Two-piece heartbeat under leather, faster at release, settling on return.
    for at,level in ((.122,.17),(.373,.16),(.611,.17),(.839,.16),(1.056,.113),(1.26,.056),
                     (28.854,.052),(29.063,.093),(29.296,.14),(29.552,.153),(29.847,.135)):
        pressure(at,62,level,29)
        pressure(at+.067,84,level*.44,45)
    for a,b in ((.95,1.75),(29.,29.55)):
        swish((a+b)/2,b-a,.028,550,4600,.09,flutter=.24)
        creak(a,b-a,.064,.12)
    for at,length,level,pan in ((4.47,.38,.044,-.18),(4.84,.22,.080,-.11),
                                (27.60,.24,.048,.22),(27.86,.33,.072,-.14),(28.19,.28,.041,.1)):
        creak(at,length,level,pan)
    pressure(TL-.01,76,.238,21)
    impact = screen(TS)
    pressure(impact,63,.47,12)
    pressure(impact+.018,139,.22,26)
    swish(impact+.047,.126,.178,350,4780,0.)
    for side in (-1,1):
        swish(impact+.16,.39,.077,460,5040,.68*side,.83,.4)
        swish(impact+.40,.55,.035,200,2100,.50*side,.78)
    pressure(27.74,72,.117,21,.15)
    pressure(TT,84,.24,20,-.12)
    swish(TT+.089,.26,.057,180,1650,-.1)
    for k in range(6):
        swish(28.05+k*.09,.12,.029*(1-k/7),310,4100,.18*(-1)**k)


def recall():
    """A soft rising call, then the stronger answering note across the blink."""
    home = nrm(np.array([0.,.08,G0+1.60])-R['eye'])
    pan = .52*np.sum(home*R['head'][:,:,0],1)
    for at,duration,pitch,level in ((TC-.49,.35,1330,.082),(TC+.03,.50,1630,.137)):
        q = np.arange(round(duration*SR))/SR
        u = q/duration
        breath = noise(1020,3900,len(q))
        freq = pitch*(1-.177*np.exp(-19*u)-.087*smooth(.64,1.,u))
        freq += 9*np.sin(tau*5.75*q)+5*np.sin(tau*14.2*q+.7)
        phase = tau*np.cumsum(freq)/SR
        shape = gate(u,0,.13,.69,1)*(1+.046*np.sin(tau*8*q))
        sig = np.sin(phase)+.083*np.sin(2*phase+.46)+.097*breath
        direction = sample(pan,at+duration*.5)
        layer(at,sig*shape,level,direction)
        # A faint return from the dunes softens the space between the notes.
        layer(at+.128,sig*shape,.12*level,-direction)


def write_mix(filename):
    air_and_plumage()
    wings()
    houbara()
    foley()
    recall()
    envelope = gate(t,0,.14,29.87,N/FPS)
    stereo = .83*np.tanh(mix*1.78)*envelope[:,None]
    if not np.isfinite(stereo).all():
        raise ValueError('Nonfinite audio samples')
    with wave.open(filename,'wb') as out:
        out.setparams((2,2,SR,0,'NONE','not compressed'))
        out.writeframes(np.rint(stereo*32767).astype('<i2').tobytes())
    print('Stereo %d Hz. Peak %.2f dBFS, RMS %.2f dBFS.' %
          (SR,20*np.log10(abs(stereo).max()),10*np.log10(np.mean(stereo**2))))


if __name__=='__main__':
    write_mix(sys.argv[-1])
