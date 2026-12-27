"""Run python -B graze_audio.py to build the 35 s mix from the 30 s mix.wav."""
from pathlib import Path
import wave
import numpy as np
from timing import clash_frame

ROOT = Path(__file__).resolve().parent
SR, SPF = 48000, 800
START, END, SHIFT = 1434*SPF, 1752*SPF, 240*SPF
CONTACT, RELEASE = 1482*SPF, 1759*SPF
MAP = ((1255,1255),(1260,1258.7),(1279,1261.76),(1298,1263.14),
       (1320,1265.72),(1330,1270))
TAU = 2*np.pi


def smooth(x):
    u=np.clip(x,0.,1.)
    return u*u*(3.-2.*u)


def read(path,seconds):
    with wave.open(str(path),'rb') as w:
        if w.getparams()[:4]!=(2,2,SR,seconds*SR):
            raise ValueError(f'{path} must be {seconds}s stereo PCM16 at 48 kHz')
        return np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2)


def stretch(x,start,stop,band=None):
    """Variable-speed phase vocoder. Apply the same phase correction in
    both ears so that the incoming score retains its stereo image and pitch.
    """
    n,hop={None:(2048,160),'low':(4096,320),'high':(1536,120)}[band]
    win=np.hanning(n)[:,None]
    out=np.zeros((stop-start+n,2))
    weight=np.zeros((len(out),1))
    omega=TAU*np.fft.rfftfreq(n)
    rot=np.zeros(len(omega))
    previous=None
    def spectrum(i):
        return np.fft.rfft(x[i-n//2:i+n//2]*win,axis=0)
    knots=((1250,1250),*MAP,(1335,1275))
    offsets=np.arange(0,stop-start+hop,hop)
    frames=(start+offsets)/SPF
    sources=np.interp(frames,*zip(*knots)) if band is None else clash_frame(frames)
    if band is not None:
        # Long windows resolve bass and sustained chords. Short windows
        # preserve spray and ice transients even at a tenth of normal speed.
        split=.5*np.pi*smooth((omega*SR/TAU-510)/360)
        eq=np.cos(split) if band=='low' else np.sin(split)
    for offset,frame,source in zip(offsets,frames,sources):
        pos=round(SPF*source)
        current=spectrum(pos)
        if previous is not None:
            # Estimate instantaneous frequency over a fixed analysis interval,
            # even when the centre of the eye shot is almost stationary.
            cross=np.sum(current*np.conj(spectrum(pos-hop)),axis=1)
            freq=omega+np.angle(cross*np.exp(-1j*hop*omega))/hop
            rot+=freq*(hop-pos+previous)
        previous=pos
        if band is None:
            # Pull back the old high-frequency pass during the eye shot.
            hush=smooth((frame-1256)/7)*smooth((1331-frame)/6)
            eq=1-hush*(.26+.64*smooth((omega*SR/TAU-450)/1850))
        block=np.fft.irfft(current*(eq*np.exp(1j*rot))[:,None],n=n,axis=0)
        out[offset:offset+n]+=win*block
        weight[offset:offset+n]+=win*win
    span=slice(n//2,n//2+stop-start)
    return out[span]/weight[span]


def pass_by(f):
    """One uninterrupted pressure front across the iris, travelling right to left."""
    rng=np.random.default_rng(130817)
    hz=np.fft.rfftfreq(len(f),1/SR)
    def band(center,width):
        mask=np.exp(-.5*(np.log(np.maximum(hz,1)/center)/width)**2)
        mask*=smooth(hz/87)*smooth((9900-hz)/4150)
        y=np.fft.irfft(mask*np.exp(1j*rng.uniform(0,TAU,len(hz))),n=len(f))
        return y/y.std()
    u=smooth((f-1300.7)/15.4)
    pan=.77-1.64*u
    shape=np.exp(-.5*((f-1308.8)/np.where(f<1308.8,5.1,3.4))**2)
    air=.029*band(293,.62)+.015*band(1101,.55)
    edge=.021*band(2125,.39)+.014*np.sin(np.cumsum(1041-782*u)*TAU/SR)
    y=shape*air+shape**3*edge
    angle=(1+pan)*np.pi/4
    return y[:,None]*np.column_stack((np.cos(angle),np.sin(angle)))


def graze():
    src=ROOT/'mix.wav'
    if not src.is_file():
        src=ROOT.parent/'SlimeDuel_Aurora'/'mix.wav'
    pcm=read(src,30)
    x=pcm/32768.
    left,right=1252*SPF,1333*SPF
    f=np.arange(left,right)/SPF
    slow=stretch(x,left,right)
    # Ease into the original cloud split over the last few frames. The
    # untouched PCM on either side is copied directly, with no master gain.
    strength=smooth((f-1252)/3)*smooth((1333-f)/5.3)
    slow*=1.-.426*(smooth((f-1260)/13)*smooth((1330-f)/11))[:,None]
    dry=x[np.arange(left,right)-np.where(f<1290,0,SR)]
    mid=dry+strength[:,None]*(slow+pass_by(f)-dry)
    assert np.isfinite(mid).all() and np.max(abs(mid))<.9
    y=np.vstack((pcm[:left],np.rint(mid*32768).astype('<i2'),pcm[right-SR:]))
    pre,post=round(20.8*SR),round(22.22*SR)
    assert np.array_equal(y[:pre],pcm[:pre])
    assert np.array_equal(y[post:],pcm[post-SR:])
    return y


def clash(pcm):
    """Follow the same Hermite clock as the camera, retaining the original pitch."""
    assert clash_frame(START/SPF)==START/SPF and clash_frame(END/SPF)==(END-SHIFT)/SPF
    x=pcm/32768.
    mid=stretch(x,START,END,'low')+stretch(x,START,END,'high')
    # Overlap the original on both edges. The final explosion is still dry.
    t=np.arange(START,END)
    wet=smooth((t-START)/1440)*smooth((END-1-t)/1920)
    dry=x[t-np.where(t<(START+END)//2,0,SHIFT)]
    mid=dry+wet[:,None]*(mid-dry)
    assert np.isfinite(mid).all() and np.max(abs(mid))<.99
    return np.vstack((pcm[:START],np.rint(mid*32768).astype('<i2'),pcm[END-SHIFT:]))


def pressure(base):
    """Add only wind, fire, and spray. Leave the master and explosion untouched."""
    f=np.arange(CONTACT,RELEASE)/SPF
    fx=np.zeros((len(f),2))
    rng=np.random.default_rng(14821720)
    hz=np.fft.rfftfreq(len(f),1/SR)
    def wind(center,width):
        shape=np.exp(-.5*(np.log(np.maximum(1,hz)/center)/width)**2)
        shape*=smooth((hz-25)/25)*smooth((8500-hz)/3100)
        noise=np.fft.irfft(shape*np.exp(1j*rng.uniform(0,TAU,len(hz))),n=len(f))
        return noise/noise.std()
    def ramp(a,b):
        return smooth((f-a)/(b-a))
    def push(a,b,c,d):
        return ramp(a,b)*(1-ramp(c,d))
    def send(signal,pan):
        # Shared moving wavefront with a small delay at the far ear.
        sample=np.arange(len(f))
        for ch,side in enumerate((-1,1)):
            gain=np.sqrt(.5+.5*side*pan)
            delay=17*np.maximum(0,-side*pan)
            fx[:,ch]+=gain*np.interp(sample-delay,sample,signal)

    # First contact produces a broad pressure front with a rough steam tail.
    t=(f-1482)/60
    shock=np.sin(TAU*(47*t+3.4*(1-np.exp(-21*t))))
    send(.146*shock*np.exp(-10*t)+.048*wind(720,.83)*np.exp(-6*t),0.)
    send(.026*wind(2710,.44)*np.exp(-3.2*t),.47-.92*ramp(1482,1496))

    # Fire races from the left to the blue guard. Its turbulent edge breaks
    # up into flecks, then the stalled flame is blown back to the left.
    red=push(1546,1550,1568,1618)
    counter=push(1707,1713,1721,1737)
    front=-.81+1.54*ramp(1546,1568)-1.48*ramp(1648,1672)+.75*ramp(1707,1720)
    flame=.046*wind(157,.54)+.029*wind(501,.68)
    flecks=np.maximum(0.,wind(91,.61)-.63)**1.4
    send((red+counter)*(flame+.021*flecks*wind(2550,.49)),front)
    send(.05*push(1564,1568,1570,1584)*wind(85,.38),.42)

    # Water gathers at the right, shoots across, and fans against the dragon.
    brace=push(1611,1644,1648,1656)
    surge=push(1648,1651,1672,1709)
    foam=.042*wind(302,.55)+.026*wind(1244,.48)+.018*wind(3420,.4)
    send(brace*(.031*wind(97,.43)+.014*wind(938,.53)),.68)
    send(surge*foam,.8-1.58*ramp(1648,1672))
    send(push(1667,1672,1676,1695)*(.061*wind(94,.37)+.026*wind(2820,.55)),-.51)

    # A continuous central roar grows as the two flows converge. Both sides
    # fold rapidly inward, then fall away to the existing quiet before 1763.
    squeeze=push(1717,1720,1744,1758)
    send(squeeze*(.064*wind(83,.37)+.038*wind(319,.72)),0.)
    fold=ramp(1744,1757)
    for side in (-1,1):
        send(squeeze*(.013+.026*fold)*wind(1630,.65),side*.78*(1-fold))
    fx*=(ramp(1482,1482.12)*(1-ramp(1755,1759)))[:,None]
    result=base.copy()
    section=base[CONTACT:RELEASE]/32768.+fx
    assert np.isfinite(section).all() and np.max(abs(section))<.94
    result[CONTACT:RELEASE]=np.rint(section*32768).astype('<i2')
    return result


def main():
    pcm=graze()
    base=clash(pcm)
    y=pressure(base)
    out=ROOT/'qa'/'graze.wav'
    out.parent.mkdir(exist_ok=True)
    with wave.open(str(out),'wb') as w:
        w.setparams((2,2,SR,len(y),'NONE','not compressed'))
        w.writeframes(y.tobytes())
    result=read(out,35)
    assert np.array_equal(result,y)
    assert np.array_equal(base[:START],pcm[:START])
    assert np.array_equal(base[END:],pcm[END-SHIFT:])
    pre,post=CONTACT,RELEASE
    assert np.array_equal(result[:pre],base[:pre])
    assert np.array_equal(result[post:],base[post:])
    peaks=np.max(np.abs(result.astype(float)),axis=0)/32768
    assert np.all(peaks<32767/32768)
    print(f'{out.name}: {len(y)/SR:.3f}s, stereo PCM16, {SR} Hz')
    print('L/R peak dBFS',np.round(20*np.log10(peaks),3))
    print('Identical stereo samples:',pre,'before and',len(y)-post,'after')


if __name__=='__main__':
    main()
