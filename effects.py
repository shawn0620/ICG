"""Original effects stem. python -B effects.py uses edit.py frame numbers only.

All sounds are procedural. No movie, music or recorded stems are inputs.
Each cue maps directly to integer samples through the 30 Hz source cut list.
"""
import json
import wave
from pathlib import Path
import numpy as np
from edit import EDL, START, locate

ROOT=Path(__file__).resolve().parent
SR=48000
N=SR*40
TAU=2*np.pi
SEED=831620

def sample(frame):
    for i,(start,end,_,_) in enumerate(EDL):
        if start<=frame<end:
            return round((START[i]+frame-start)*1600)
    raise ValueError(frame)

def sec(duration):
    return np.arange(round(duration*SR))/SR


def smooth(u):
    x = np.clip(u,0.,1.)
    return x*x*(3-2*x)


def arch(t,peak=.35):
    u = t/t[-1]
    return np.sin(np.pi/2*np.minimum(u/peak,(1-u)/(1-peak)))**1.55


def phase(hz):
    return np.cumsum(hz)*(TAU/SR)


def render():
    bus=np.zeros((N,2))
    rng=np.random.default_rng(SEED)
    uniform=rng.uniform
    cues=[]

    def cue(frame,name):
        m=sample(frame)
        cues.append(dict(event=name,source30=frame,frame60=round(m/800),
                         sample=m,sec=m/SR))
        return m/SR

    def send(at,y,pan):
        start = round(at*SR)
        if start>=N:
            return
        if isinstance(pan,tuple):
            pan = np.linspace(*pan,len(y))
        # Let the final shock continue beyond the cut, then trim its tail.
        y=y[:N-start]
        if np.ndim(pan):
            pan=pan[:len(y)]
        theta = (1+pan)*np.pi/4
        bus[start:start+len(y),0] += y*np.cos(theta)
        bus[start:start+len(y),1] += y*np.sin(theta)

    def texture(t,hz,width=.52):
        # Random-phase bands with a smooth top end and no DC or subsonic tail.
        n = 1 << max(11,(len(t)-1).bit_length())
        f = np.fft.rfftfreq(n,1/SR)
        a = np.exp(-.5*(np.log(np.maximum(1,f)/hz)/width)**2)
        a *= smooth(f/52)*smooth((10000-f)/5380)
        x = np.fft.irfft(a*np.exp(1j*uniform(0,TAU,len(f))),n=n)[:len(t)]
        return x/(np.sqrt(np.mean(x*x))+1e-10)

    def rush(at,d,pan,k,lo,hi,peak=.36):
        t = sec(d)
        u = smooth(t/d)*np.pi/2
        y = texture(t,lo)*np.cos(u)+texture(t,hi)*np.sin(u)
        send(at,k*y*arch(t,peak),pan)

    def sweep(at,d,pan,k,path,peak=.39,rough=.2):
        t = sec(d)
        hz = np.interp(t,np.linspace(0,d,len(path)),path)
        p = phase(hz)
        y = np.sin(p)+rough*(.54*np.sin(2.09*p)+.32*np.sin(3.17*p))
        send(at,k*y*arch(t,peak),pan)

    def thump(at,d,pan,k,hi=246,lo=62):
        t = sec(d)
        q = np.exp(-6.3*t/d)
        p = phase(lo+(hi-lo)*q)
        # Secondary modes give a small speaker something to carry above the bass.
        y = np.sin(p)+.26*np.sin(2.37*p)*q+.14*texture(t,hi*1.4)
        send(at,k*y*q*smooth(t/.0014)*smooth((d-t)/.005),pan)

    def shard(at,d,pan,k,hz):
        t = sec(d)
        decay = np.exp(-6*t/d)
        p = TAU*hz*t*(1+.014*t/d)
        y = np.sin(p)+decay*(.469*np.sin(1.497*p)+.31*texture(t,3031))
        send(at,k*y*decay*smooth(t/.0018)*smooth((d-t)/.009),pan)

    def spray(at,d,pan,width,count,k,kind):
        for _ in range(count):
            onset = at+d*uniform(0,1)**1.42
            p = np.clip(pan+uniform(-width,width),-.956,.956)
            m = k*uniform(.29,1)
            if kind=='glass':
                shard(onset,uniform(.083,.316),p,m,uniform(1174,3460))
            elif kind=='stone':
                thump(onset,uniform(.057,.171),p,m,uniform(209,582),uniform(74,166))
                rush(onset,.049,p,m*.48,uniform(651,1643),349,.113)
            elif kind=='water':
                f = uniform(397,1464)
                thump(onset,uniform(.036,.106),p,m,f,f*uniform(1.37,2.18))
            else:
                rush(onset,uniform(.012,.074),p,m,uniform(865,3050),606,.16)

    def volts(at,d,pan,width,count,k):
        for _ in range(count):
            time = at+uniform(0,d)
            p = np.clip(pan+uniform(-width,width),-.94,.94)
            length = uniform(.013,.062)
            sweep(time,length,p,k,[uniform(1056,2278),319,1324,581],.187,.47)
            rush(time,length*.86,p,k*.7,1380,3112,.133)

    def draw_in(at,d,volume):
        # A continuous inward motion from both sides of the street.
        for side in (-1,1):
            rush(at,d,(side*.89,0.),volume,204,1238,.79)
        sweep(at+.074*d,.918*d,0.,volume*1.54,[86,148,275,637],.733,.43)

    def gel(at,pan,k,body):
        # Elastic recoil loses pitch and amplitude as the surface settles.
        d = .459
        t = sec(d)*(.459/d)
        wobble = np.exp(-7.9*t)*np.sin(TAU*(7.4*t-2*t*t))
        p = phase(body*(183+139*wobble+277*np.exp(-54*t)))
        y = (np.sin(p)+.22*np.sin(2.1*p))*(1+.34*wobble)
        send(at,k*y*np.exp(-8.6*t)*smooth(t/.004)*smooth((.459-t)/.07),pan)

    def strike(at,pan,k,side):
        rush(at-.266,.282,(side*.847,pan),.149*k,721,157,.674)
        rush(at-.101,.128,(side*.59,pan),.076*k,1677,691,.607)
        thump(at,.339,pan,.531*k,264,67)
        rush(at,.094,pan,.151*k,1087,322,.081)
        sweep(at+.003,.087,pan,.24*k,[716,273,168,114],.127,.53)
        gel(at+.017,pan,.105*k,1.26 if side>0 else .98)
        spray(at+.005,.168,pan,.292,12,.074*k,'water')
        rush(at+.048,.302,(pan,-side*.688),.081*k,304,879,.246)

    def blast(at,k,d):
        thump(at,.79*d,.016,.914*k,178,47)
        thump(at+.013,.27*d,-.038,.437*k,432,126)
        rush(at,.166*d,0.,.191*k,1697,446,.067)
        for side in (-1,1):
            rush(at+.009,.79*d,(0,side*.94),.213*k,247,91,.137)
            rush(at+.052,.66*d,(side*.13,side*.88),.103*k,1047,352,.184)
        spray(at+.021,.689*d,0.,.89,46,.11*k,'stone')

    def creature(at,d,pan,k,base):
        t = sec(d)
        f = base*np.interp(t/d,[0,.21,.45,.78,1],[.79,1.42,1.25,.75,.59])
        p = phase(f*(1+.04*texture(t,68,.5)))
        throat = np.sin(p)+.48*np.sin(2.08*p)+.26*np.sin(3.27*p)
        throat += .38*texture(t,645,.33)+.12*texture(t,1334,.36)
        send(at,k*arch(t,.32)*np.tanh(throat*1.23),pan)

    def flash(at,pan,k):
        # A fast inward fold, dry crack, delayed air displacement and branching
        # discharge. Separate attacks keep the sub-bass from hiding the knuckle.
        side = np.sign(pan)
        rush(at-.095,.089,(-side*.65,pan),.078*k,281,1071,.814)
        rush(at,.049,pan,.181*k,2641,719,.092)
        sweep(at+.008,.131,pan,.254*k,[1327,349,142,71],.074,.49)
        thump(at+.039,.434,pan*.33,.421*k,151,43)
        for edge in (-1,1):
            rush(at+.031,.223,(pan,edge*.835),.094*k,233,731,.241)
            volts(at+.003,.22,pan*.48+edge*.26,.316,11,.07*k)


    def wind(f,d,side,k=.136):
        at=cue(f,'air_pass')
        rush(at,d,(side*.92,-side*.91),k,318,1014,.418)
        rush(at+.016,.737*d,(side*.69,-side*.72),k*.52,1492,216,.387)

    def blow(f,pan,k,arc=False):
        at=cue(f,'charged_hit' if arc else 'impact')
        strike(at,pan,k,1 if pan<0 else -1)
        if arc: flash(at,pan,k*.818)

    def shot(f,side,k,d):
        at=cue(f,'discharge')
        thump(at,.51,side*.28,.619*k,243,52)
        rush(at,.136,side*.27,.238*k,2044,511,.071)
        sweep(at,.47*d,(side*.79,-side*.68),.182*k,[1341,742,391,129],.141,.405)
        rush(at,d,(side*.936,-side*.786),.172*k,239,838,.283)
        volts(at,.713*d,.05,.716,21,.061*k)

    def slice_air(f,side,k):
        at=cue(f,'blade')
        rush(at-.047,.173,(.896*side,-.73*side),.16*k,2274,414,.363)
        sweep(at,.131,(.679*side,-.702*side),.146*k,[1873,819,328,172],.123,.4)
        shard(at+.019,.32,-.359*side,.086*k,uniform(723,1134))

    def fracture(f,k,d):
        at=cue(f,'collapse')
        blast(at,k,d)
        rush(at,d,(.37,-.48),.141*k,132,69,.44)
        spray(at+.041,d*.548,.063,.843,38,.068*k,'glass')
        spray(at+.068,d*.609,-.071,.812,25,.098*k,'stone')

    # Street air, gusts crossing the lens, muted during the dark interiors.
    for side in (-1,1):
        for f,d in [(1092,4.9),(1210,4.1),(1321,2.04),(1820,2.56),
                    (2075,5.88),(2277,3.14),(2412,4.25),(2644,4.1),(2862,2.78)]:
            rush(sample(f)/SR,d,.82*side,.024,191,717,.438)
            rush(sample(f)/SR,d,.47*side,.021,116,172,.71)

    # Opening. Compression into a single pulse, skidding strikes and concrete.
    draw_in(cue(1080,'violet_pressure'),.37,.11)
    shot(1092,-1,1.22,.718)
    blow(1119,.231,1.015)
    shot(1142,1,.66,.45)
    blow(1155.5,-.149,.919)
    wind(1166,.573,-1)
    gel(cue(1184,'recoil'),.23,.204,.91)
    fracture(1198,.578,.441)
    wind(1202,.619,1)
    fracture(1222,1.,.876)
    wind(1264,.741,-1)
    blow(1298,.093,1.101,True)
    spray(sample(1298)/SR,.534,.08,.711,49,.086,'glass')
    wind(1306,.593,1,.089)
    blow(1336,-.31,.886)
    slice_air(1359,-1,1.117)
    fracture(1365,.899,1.06)

    # Enclosure: both walls move inward, jaws open, rumble beneath the shrine.
    at=cue(1512,'domain_pressure')
    draw_in(at,1.104,.088)
    for side in (-1,1):
        rush(at,1.312,(side*.925,0.),.091,81,311,.598)
    at=cue(1548,'jaw')
    creature(at,.608,.121,.169,96)
    thump(at+.193,.421,.034,.398,179,51)
    spray(at+.179,.297,.147,.478,29,.068,'stone')
    at=cue(1571,'shrine_rising')
    rush(at,1.163,(-.419,.217),.15,87,278,.472)
    creature(at,.876,-.388,.099,73)
    fracture(1582,.691,.799)
    for i,f in enumerate((1704,1711,1716,1722,1726,1734,1737,1743,1751,1754,1761,1765,1772)):
        side=(-1)**i
        slice_air(f,side,uniform(.544,1.084))
        thump(sample(f)/SR+.025,.179,side*.336,.26,uniform(234,429),94)
    volts(sample(1722)/SR,.392,0,.61,16,.048)
    wind(1820,.385,-1)
    spray(cue(1828,'ice'),.517,-.148,.641,38,.073,'glass')
    draw_in(cue(1847,'cold_pull'),.416,.101)
    blow(1861,.017,1.111,True)
    spray(sample(1861)/SR,.411,-.015,.761,39,.081,'glass')
    wind(1876,.593,1)

    # Rematch. Close electric eye, double jab, outgoing and returning beams.
    at=cue(2075,'blue_eye')
    sweep(at,.205,.143,.111,[481,1167,1423,742],.177)
    volts(at,.253,-.046,.221,11,.049)
    blow(2086,.213,.881)
    blow(2092,-.247,.782)
    blow(2098,.081,.877)
    shot(2106,-1,1.06,.624)
    fracture(2128,.956,.694)
    draw_in(cue(2151,'red_pressure'),.519,.082)
    shot(2168,1,.989,.51)
    at=cue(2184,'ricochet')
    shard(at,.449,-.316,.127,987)
    thump(at,.332,-.287,.511,391,94)
    sweep(at,.264,(-.649,.216),.146,[543,1329,383,167],.169)
    wind(2190,.558,-1)
    blow(2212,-.128,.872)
    blow(2224,.062,1.311,True)
    rush(sample(2224)/SR,.593,(.04,.671),.137,153,77,.267)
    wind(2245,.559,1,.201)

    # Successive mechanical catches precede the dive. Stagger the wheel teeth.
    at=cue(2261,'wheel')
    for i,d in enumerate((0,.13,.212,.274,.32,.367,.446)):
        thump(at+d,.155,.19*np.cos(i),.287,463,169)
        shard(at+d+.009,.196,-.19*np.cos(i),.083,784+17*i)
    thump(at+.457,.471,0,.372,227,54)
    wind(2277,.379,1)
    slice_air(2286,1,1.13)
    blow(2289,-.349,.901)
    creature(cue(2299,'guardian'),.407,.04,.144,77)
    sweep(cue(2311,'iris'),.247,-.293,.08,[1172,664,1475],.24)
    draw_in(cue(2323,'guard'),.286,.077)
    shot(2333,-1,.677,.289)
    wind(2342,.435,-1)
    shot(2366,1,.884,.25)
    blow(2368,-.295,.873,True)
    slice_air(2421,-1,.973)
    wind(2425,.511,1)
    creature(cue(2430,'beast'),.442,(-.37,.61),.134,156)
    slice_air(2446,-1,1.035)
    fracture(2449,.738,.414)
    wind(2459,.492,1,.165)
    blow(2472,.151,.962)
    wind(2477,.751,-1,.123)
    creature(cue(2493,'pounce'),.497,(-.658,.139),.179,146)
    blow(2497,-.078,.864)
    draw_in(cue(2514,'orb'),.464,.11)
    blow(2531,-.367,1.018,True)

    # Aerial pursuit and two converging poles. Leave a short vacuum before
    # the explosion. The remaining diffusion falls away inside the final frame.
    wind(2644,.618,1,.083)
    blow(2664,-.246,.92)
    blow(2672,.183,.808)
    wind(2686,.377,-1)
    blow(2704,.027,1.158,True)
    draw_in(cue(2776,'orb_lift'),.478,.096)
    shot(2791,-1,.891,.64)
    wind(2813,.419,1)
    slice_air(2827,1,.887)
    wind(2862,.639,-1)
    wind(2877,.802,1,.144)
    draw_in(cue(2949,'fusion_pressure'),.78,.091)
    at=cue(2975,'orbit')
    t=sec(.817)
    u=t/t[-1]
    for side in (-1,1):
        pan=side*.879*np.cos(TAU*(u+u*u))*(1-u)
        send(at,.134*texture(t,uniform(187,481))*arch(t,.731),pan)
        volts(at,.721,.347*side,.367,22,.062)
    draw_in(at+.147,.649,.097)
    final=cue(3001.55,'detonation')
    blast(final,1.38,.967)
    spray(final+.061,.377,.048,.894,42,.066,'glass')
    rush(final+.083,.628,(.224,-.387),.206,138,54,.406)

    # Short reflections model a narrow street. Roll off each successive
    # reflection in the opposite channel. Size the tail before mastering.
    y=bus.copy()
    for delay,amount,taps in ((.027,.139,7),(.056,.093,14),(.105,.06,27),(.157,.032,49)):
        off=round(delay*SR)
        for i in (0,1):
            y[off:,i]+=amount*np.convolve(bus[:,1-i],np.ones(taps)/taps,'same')[:-off]
    for frame in (1092,1222,1861,2224,2704,3001.55):
        end=sample(frame)
        t=sec(.107)
        dip=smooth(t/.071)*smooth((.107-t)/.009)
        y[end-len(t):end]*=(1-.899*dip)[:,None]
    y=.74*np.tanh(1.35*y)
    y[:960]*=smooth(sec(.02)/.02)[:,None]
    y[-7680:]*=smooth(sec(.16)[::-1]/.16)[:,None]
    return y,sorted(cues,key=lambda c:c['sample'])


def db(level):
    return float(np.round(20*np.log10(max(level,1e-9)),3))


def rms(samples):
    return db(np.sqrt(np.mean(samples*samples)))


def peak4(samples):
    # Estimate peaks halfway and at both quarter-sample offsets.
    peak = np.max(abs(samples))
    k = np.arange(-20,21)
    for shift in (.25,.5,.75):
        h = np.sinc(k-shift)*np.blackman(len(k))
        for channel in samples.T:
            peak = max(peak,np.max(abs(np.convolve(channel,h/h.sum(),'same'))))
    return db(peak)


def levels(x):
    return {'rms_dbfs':rms(x),'peak_lr_dbfs':[db(np.max(abs(y))) for y in x.T]}


def main():
    signal,cues=render()
    gain=min(-22.5-rms(signal),-5.2-peak4(signal))
    audio=signal*10**(gain/20)
    assert audio.shape==(1920000,2) and np.isfinite(audio).all()
    assert np.max(abs(audio))<.6
    p=ROOT/'effects.wav'
    with wave.open(str(p),'wb') as w:
        w.setparams((2,2,SR,N,'NONE','not compressed'))
        w.writeframes(np.rint(audio*32767).astype('<i2').tobytes())
    with wave.open(str(p),'rb') as w:
        assert w.getparams()[:4]==(2,2,SR,N)
        y=np.frombuffer(w.readframes(N),'<i2').reshape(N,2)/32768.
    peak=peak4(y)
    clips=int(np.count_nonzero(abs(y)>=32767/32768))
    assert not clips and peak < -5.09 and not y[[0,-1]].any()
    assert not np.array_equal(y[:,0],y[:,1])
    for c in cues:
        k=c['sample']
        assert abs(locate(c['frame60'])[1]-c['source30'])<=.25
        c['rms_100ms_dbfs']=rms(y[k:k+4800])
        assert c['rms_100ms_dbfs']>-65
    report=dict(stem='effects only',sample_rate=SR,channels=2,bits=16,frames=N,
                duration_s=N/SR,seed=SEED,clipped_samples=clips,peak_4x_dbfs=peak,
                gain_db=round(gain,3),levels=levels(y),cue_count=len(cues),cues=cues)
    (ROOT/'qa').mkdir(exist_ok=True)
    (ROOT/'qa/sfx.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8',newline='\n')
    print({k:v for k,v in report.items() if k!='cues'})

if __name__=='__main__':
    main()
