"""V20 effects stem. Rebuild with python -B effects.py.

All sounds are procedural. No movie, music or recorded stems are inputs.
Each local 30 Hz tick is 1,600 samples. Shot boundaries may move independently.
"""
import json
import wave
from pathlib import Path
import numpy as np
from edit import EDL, START

ROOT=Path(__file__).resolve().parent
SR=48000
N=SR*40
TAU=2*np.pi
SEED=831620
MASTER_DB=-3.851  # Keep the approved level through the unchanged action.

def sample(tick):
    for i,(first,last,_,_) in enumerate(EDL):
        if first<=tick<last:
            return round((START[i]+tick-first)*1600)
    raise ValueError(tick)


def city_tick(age):
    """Map the 3 s tower simulation to two shots around the reaction insert."""
    u=max(0.,age/3.)
    k=25+33*u/.594 if u<.594 else 88+21*(u-.594)/.406
    return round(k*2)/2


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
        cues.append(dict(event=name,tick30=m/1600,frame60=round(m/800),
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

    def pressure(f,d,k,side):
        # A dense moving low-frequency core with a rough, inharmonic wake.
        a=cue(f,'pressure')
        t=sec(d)
        u=t/t[-1]
        lift=smooth(u/.08)*smooth((1-u)/.15)
        p=phase(77+29*u+8*texture(t,59,.27))
        y=.59*np.sin(p)+.29*np.sin(2.67*p)+texture(t,139,.43)
        send(a,k*y*lift,side*(.55-.963*u))
        rush(a,d,(-.71*side,.56*side),.69*k,384,1177,.66)

    def grind(f,d,k):
        a=cue(f,'pavement_skid')
        # Continuous friction. Uneven resistance as the feet cut channels.
        for side in (-1,1):
            t=sec(d)
            u=t/t[-1]
            slip=.71+.17*texture(t,41,.646)+.14*np.sin(9.8*u+u*u*6.1)
            y=.67*texture(t,278)+.42*texture(t,942)+.118*texture(t,2114)
            send(a,k*y*slip*smooth(u/.064)*smooth((1-u)/.117),
                 .236*side+.119*np.sin(u*8.1))
            spray(a,.927*d,.282*side,.202,round(24*d),k*.84,'stone')
        for frac in (.082,.297,.388,.634,.85):
            off=a+d*frac
            thump(off,.283,uniform(-.354,.341),k*2.16,257,72)
            rush(off,.081,uniform(-.64,.66),k*.714,1210,389,.089)

    # Narrow streets under the approach, airy gaps at rooftop level.
    for side in (-1,1):
        for f,d in ((0,3.72),(101,3.96),(211,2.659),(429,5.28),(579,4.56),
                    (695,5.127),(822,4.68),(961,3.981),(1066,3.867)):
            rush(sample(f)/SR,d,.817*side,.021,167,581,.491)
            rush(sample(f)/SR,d,.59*side,.016,109,234,.73)

    # Gather the charge around one point and release two tightly coupled fronts.
    a=cue(0,'violet_charge')
    draw_in(a,.781,.086)
    volts(a+.083,.619,.142,.496,21,.048)
    sweep(a,.747,(.4,.107),.096,[159,254,511,1027],.79,.31)
    shot(25,-1,1.246,.713)
    thump(sample(25)/SR+.044,.739,.018,.58,159,46)
    pressure(26,2.563,.098,-1)

    # Match both rows of seven towers in breach19. Structure-borne thuds
    # follow the fracture front. The heavier roofs arrive well after the glass.
    for i in range(7):
        for side in (-1,1):
            code=2*i+(side>0)
            x=3.91*(i-3)+side*.616+.167*np.sin(code)
            width=1.322+.148*np.sin(3.79*code)
            arrival=(x-width-1.912+15.54)/12.98
            tick=city_tick(arrival)
            a=cue(tick,'facade_%02d'%(code+1))
            pan=side*(.694-.198*i/6.)
            rush(a,.124,pan,.097,1260,335,.076)
            thump(a,.312,pan,.277,uniform(235,338),uniform(59,104))
            spray(a,.212,pan,.217,18,.04,'glass')
            b=city_tick(arrival+.074+uniform(.565,.826))/30
            thump(b,.418,pan,.279,173,59)
            rush(b,.36,pan,.069,559,107,.213)
            spray(b,.216,pan,.221,12,.044,'stone')
    wind(city_tick(20/28),.736,1,.094)
    wind(city_tick(62/28),.649,-1,.097)

    # Pull back the city before the silent reaction, then catch it mid-fall.
    t=np.arange(sample(119))/1600
    bed=1-smooth((t-56.35)/1.65)+smooth((t-86.69)/1.31)
    fade=smooth((t-106.6)/4.2)*smooth((119-t)/7.)
    bus[:len(t)]*=(bed*(1-.85*fade))[:,None]
    a=cue(58,'eyes')
    sweep(a,.326,-.156,.009,[808,1414,1128,714],.11,.1)
    rush(a,.599,(-.216,.315),.004,497,169,.239)
    a=cue(127,'thrust')
    thump(a,.276,.072,.373,338,105)
    gel(a,.183,.132,.854)
    draw_in(a+.087,.458,.081)
    a=cue(146,'shield_contact')
    blast(a,1.004,.637)
    for side in (-1,1):
        shard(a+.011,.593,.344*side,.116,786+91*side)
        rush(a+.028,.472,(0.,.869*side),.154,313,1419,.204)
    pressure(147,2.268,.131,1)
    grind(151,2.15,.112)
    volts(a+.139,1.96,.015,.86,69,.056)
    for f,pan in ((162,-.29),(181,.27),(202,-.126),(212,.378)):
        a=cue(f,'stress_fracture')
        shard(a,.369,pan,.094,uniform(753,1168))
        rush(a,.17,pan,.117,1543,378,.157)
        spray(a,.18,pan,.347,12,.061,'glass')
    fracture(217,1.137,.702)
    flash(sample(217)/SR,-.179,.786)
    wind(221,.46,-1,.177)
    a=cue(239,'fall')
    thump(a,.407,.193,.499,212,68)
    gel(a+.027,.167,.213,.818)
    spray(a,.376,.219,.572,26,.084,'stone')
    a=cue(242,'arm_reforming')
    rush(a,.378,(-.613,.037),.076,159,941,.684)
    spray(a,.313,.04,.417,42,.057,'water')
    sweep(a+.052,.296,(.27,-.18),.113,[172,236,517,371,725],.739,.287)
    gel(cue(252,'regrow_snap'),-.14,.201,1.09)

    # Contrasting domains. A pair of seals, simultaneous expansion, hinged jaws.
    a=cue(286,'seals')
    for side in (-1,1):
        rush(a,1.121,(side*.91,side*.176),.086,147 if side<0 else 718,473,.804)
        sweep(a+.1,1.047,side*.416,.072,
              [88,142,237,311] if side<0 else [414,273,144,87],.778,.463)
    spray(a+.281,.747,-.561,.293,23,.055,'glass')
    volts(a+.174,.877,.547,.329,28,.049)
    a=cue(326,'simultaneous_domains')
    for side in (-1,1):
        thump(a,.726,.27*side,.496,212+86*side,76+21*side)
        rush(a,.811,(side*.12,side*.946),.149,216,711+473*side,.176)
    a=cue(351,'shrine_jaws')
    creature(a,.73,.08,.189,76)
    rush(a,.469,(-.187,.337),.097,296,82,.659)
    spray(a,.417,-.102,.591,27,.082,'stone')
    thump(cue(367,'jaw_lock'),.533,-.013,.612,311,59)
    for i,f in enumerate((388,402,409,418)):
        slice_air(f,(-1)**i,.965+.041*i)
        volts(sample(f)/SR,.102,.268*(-1)**i,.353,8,.041)
    wind(427,.54,-1,.16)
    pressure(437,.572,.068,1)
    blow(459,-.153,.885)
    shard(sample(459)/SR,.281,-.139,.123,874)
    blow(480,.251,.991)
    blow(501,-.094,1.171)
    thump(cue(519,'heel_stop'),.263,-.244,.39)
    grind(519,.417,.09)

    # Pull and ricochet. Separate the dry contact and the delayed electric arc.
    draw_in(cue(532,'attraction'),.913,.099)
    spray(sample(532)/SR,.719,-.113,.678,29,.065,'water')
    shot(562,-1,1.033,.692)
    a=cue(584,'red_ricochet')
    shard(a,.396,.62,.119,1081)
    thump(a,.289,.686,.394,316,81)
    sweep(a,.374,(.799,-.491),.148,[987,1497,562,179],.188,.388)
    rush(a,.496,(.96,-.334),.147,1285,312,.418)
    blow(600,-.226,.969)
    blow(616,.136,1.197,True)
    thump(sample(616)/SR+.05,.52,0.,.426,161,46)
    a=cue(635,'wheel')
    for i,d in enumerate((0,.149,.257,.337,.393,.434,.511)):
        thump(a+d,.154,.139*np.cos(i),.279,452,158)
        shard(a+d+.011,.187,-.174*np.cos(i),.093,807+17*i)
    thump(a+.523,.416,0.,.398,214,51)

    # Distinct throats, scale and presence for the two summons.
    a=cue(665,'giant_rise')
    creature(a,1.239,(-.787,-.171),.183,69)
    rush(a,1.156,-.492,.124,74,256,.37)
    spray(a,.886,-.524,.387,39,.078,'stone')
    thump(a+.867,.61,-.428,.437,148,47)
    a=cue(703,'beast_rise')
    creature(a,1.174,(.751,.213),.191,141)
    spray(a,.717,.462,.394,39,.073,'glass')
    rush(a+.068,1.142,.613,.097,297,799,.316)
    fracture(746,.704,.764)
    wind(766,.832,1,.121)
    creature(cue(782,'beast_charge'),.56,(.747,-.297),.173,164)
    blow(800,-.245,1.031)
    shard(sample(800)/SR,.356,-.171,.109,942)
    wind(816,.716,-1,.126)
    draw_in(cue(833,'swing'),.423,.077)
    slice_air(847,1,1.27)
    thump(sample(847)/SR,.496,-.173,.521,217,51)
    fracture(851,.93,1.337)
    wind(882,.65,-1,.154)
    creature(cue(891,'pursuit'),.72,(.737,-.141),.158,154)
    draw_in(cue(906,'blue_gather'),.797,.109)
    volts(sample(906)/SR,.714,-.226,.442,27,.057)
    fracture(932,1.083,.676)
    a=cue(934,'absorption')
    for side in (-1,1):
        rush(a,1.023,(side*.976,.021),.143,1329,91,.339)
        sweep(a,.871,(side*.717,.01),.119,[661,239,112,49],.228,.462)
    spray(a,.669,.062,.701,46,.073,'glass')
    thump(cue(966,'vacuum_close'),.221,.021,.322,477,118)

    # Overhead chase. Pan the orbit continuously until it collapses at centre.
    draw_in(cue(972,'red_charge'),1.384,.084)
    volts(sample(977)/SR,1.133,-.246,.342,29,.042)
    shot(1017,-1,.998,.776)
    a=cue(1047,'leap')
    thump(a,.527,.297,.603,219,59)
    spray(a,.39,.35,.468,31,.081,'stone')
    creature(a+.061,.677,(.467,.049),.148,89)
    wind(1056,.572,1)
    blow(1080,.182,1.092,True)
    pressure(1091,.721,.079,-1)
    a=cue(1112,'orbit')
    t=sec(1.578)
    u=t/t[-1]
    for side in (-1,1):
        pan=side*.909*np.cos(TAU*(.571*u+2.849*u*u))*(1.-u**4)
        send(a,(.122*texture(t,268+side*106)+.046*texture(t,934))*arch(t,.782),pan)
        volts(a,1.384,side*.338,.43,29,.061)
    draw_in(cue(1141,'compression'),.616,.116)
    final=cue(1162,'detonation')
    blast(final,1.348,1.41)
    thump(final+.112,.926,.074,.443,143,44)
    spray(final+.129,.643,.048,.894,53,.082,'glass')
    rush(final+.161,1.094,(.224,-.387),.177,138,54,.406)
    for side in (-1,1):
        rush(final+.326,.818,(0,side*.91),.117,192,633,.149)
        spray(final+.365,.638,side*.551,.376,27,.092,'stone')

    # Place new close-up layers last to keep the same deterministic random
    # sequence for the rest of the fight. Air and fabric replace the street.
    a=cue(74,'hands_lift')
    for side in (-1,1):
        rush(a,.346,(side*.262,side*.586),.027,339,768,.591)
    thump(a+.203,.159,-.031,.082,312,107)
    a=cue(88,'breach_return')
    rush(a,.658,(-.418,.589),.094,172,603,.183)
    thump(a,.476,.079,.324,196,54)
    a=cue(109,'guard_spread')
    for side in (-1,1):
        rush(a,.538,(side*.058,side*.888),.058,747,228,.44)
        rush(a+.219,.352,(side*.798,side*.123),.037,373,889,.721)
    thump(a+.131,.383,.036,.121,193,64)
    a=cue(136,'incoming_violet')
    rush(a,.165,(-.641,.076),.112,188,649,.728)
    sweep(a,.154,(-.51,.023),.065,[119,178,362],.718,.35)

    a=cue(1203,'settling_rubble')
    rush(a,.89,(-.35,.44),.065,234,74,.13)
    spray(a,.69,.1,.53,19,.057,'stone')

    # Short reflections model a narrow street. Roll off each successive
    # reflection in the opposite channel. Size the tail before mastering.
    y=bus.copy()
    for delay,amount,taps in ((.027,.139,7),(.056,.093,14),(.105,.06,27),(.157,.032,49)):
        off=round(delay*SR)
        for i in (0,1):
            y[off:,i]+=amount*np.convolve(bus[:,1-i],np.ones(taps)/taps,'same')[:-off]
    # Tame only the reflected tails across the hard cut to the eye.
    i,j=sample(57.5),sample(63.5)
    x=np.arange(j-i)/1600
    y[i:j]-=(y[i:j]-bus[i:j])*(smooth(x/.5)*smooth((6-x)/.5))[:,None]
    for frame in (25,146,217,326,616,847,932,1162):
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
    gain=min(MASTER_DB,-5.2-peak4(signal))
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
        assert k==round(1600*c['tick30']) and k==800*c['frame60']
        assert 0<=k<N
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
