"""Slime Duel. Rebuild the original 30-second effects stem without sample files."""
from pathlib import Path
import wave

import numpy as np


SR = 48000
N = SR * 30
TAU = 2*np.pi

# Match the animation's scene clock to presentation time without stretching
# the completed mix. Short transients and animal voices keep their own pitch.
CUT_FRAME = 1152
BREAK_FRAME = 1172
# Insert every edit into screen_time's original curve before composing it
# with the new camera clock. No timings are read from a previous movie.
KEYS = (0,1.5,2.35,3.67,4.92,7.18,8.95,9.73,13.917,19.61,19.913,20.23,30)
SCREEN = (0,1.5,2.08,3.13,4.12,6.38,8.95,9.73,13.267,18.96,19.45,20.23,30)
EDIT = (0,6.25,9.73,19.45,20.23,20.516,21.353,22.114,23.97,30)
PLAY = (0,6.25,8.78,18.50,CUT_FRAME/60,BREAK_FRAME/60,1213/60,1349/60,23.97,30)
_knots = np.union1d(SCREEN,EDIT)
SCENE = np.interp(_knots,SCREEN,KEYS)
FILM = np.interp(_knots,EDIT,PLAY)


def film_time(t):
    return float(np.interp(t,SCENE,FILM))


def ramp(t):
    t = np.clip(t, 0., 1.)
    return t*t*(3-2*t)


def clock(seconds):
    return np.arange(round(seconds*SR))/SR


def phase(frequency):
    return np.cumsum(frequency)*(TAU/SR)


def shape(t, peak=.32):
    u = t/t[-1]
    return np.sin(.5*np.pi*np.minimum(u/peak, (1-u)/(1-peak)))**1.62


def synthesize():
    rng = np.random.default_rng(671391)
    rnd = rng.uniform
    out = np.zeros((N, 2))
    # Render the jet with its original pan and pressure envelope through the
    # recoil. Only compress the part after the camera catches up at 18.50 s.
    jet = False
    jet_scene = (13.917,19.61,19.913,20.23,30)
    jet_screen = (12.317,18.01,18.50,19.28,29.05)

    def add(at, sound, pan, live=False):
        i = round((at if live else film_time(at))*SR)
        if isinstance(pan, tuple):
            pan = np.linspace(*pan, len(sound))
        theta = (1+pan)*np.pi/4
        pivot = round(18.50*SR)-i
        if jet and 0<=pivot<len(sound):
            # Hold the start of each pan fixed while shortening its tail.
            index = np.arange(len(sound))
            target = np.arange(pivot+round((len(sound)-pivot)*.70/.78))
            source = target+np.maximum(0,target-pivot)*(.78/.70-1)
            sound = np.interp(source,index,sound)
            if np.ndim(theta):
                theta = np.interp(source,index,theta)
        out[i:i+len(sound),0] += sound*np.cos(theta)
        out[i:i+len(sound),1] += sound*np.sin(theta)

    def grain(t, hz, width=.52):
        # Band-limited friction or turbulence, normalized independently of duration.
        f = np.fft.rfftfreq(len(t), 1/SR)
        mask = np.exp(-.5*(np.log(np.maximum(f,1)/hz)/width)**2)
        mask *= ramp(f/60)*ramp((10000-f)/5160)
        x = np.fft.irfft(mask*np.exp(1j*rnd(0,TAU,len(f))), n=len(t))
        return x/(x.std()+1e-12)

    def whoosh(at, d, pan, amp, start, end, peak=.4, flutter=0, live=False):
        t = clock(d)
        u = ramp(t/d)
        y = (1-u)*grain(t,start)+u*grain(t,end)
        if flutter:
            y *= .71+.29*np.sin(TAU*flutter*t+.6*np.sin(15*t))
        y = amp*y*shape(t,peak)
        if not live and d>.17:
            # Follow each speed change within a long rush of air. Leave the
            # first 80 ms of the cannon at normal speed before the slow flight.
            scene,screen = (jet_scene,jet_screen) if jet else (SCENE,FILM)
            a,b = np.interp((at,at+d),scene,screen)
            if abs(b-a-d)>.5/SR:
                sample_at = np.interp(a+clock(b-a),screen,scene)-at
                y = np.interp(sample_at,t,y)
        add(at, y, pan, live)

    def glide(at, d, pan, amp, path, peak=.3, buzz=0, live=False):
        # Continuously bending pitch comes from a stretching membrane.
        if not live and d>.17:
            d=(np.interp(at+d,jet_scene,jet_screen) if jet else film_time(at+d))-film_time(at)
        t = clock(d)
        hz = np.interp(t, np.linspace(0,d,len(path)), path)
        p = phase(hz)
        y = np.sin(p)+buzz*(.52*np.sin(2.04*p)+.23*np.sin(3.08*p))
        add(at, amp*y*shape(t,peak), pan, live)

    def knock(at, d, pan, amp, start, end, live=False):
        t = clock(d)
        q = np.exp(-6*t/d)
        y = np.sin(phase(end+(start-end)*q)) + .09*grain(t, max(start,end)*1.2)
        add(at, amp*y*q*ramp(t/.0016)*ramp((d-t)/.006), pan, live)

    def glass(at, d, pan, amp, f, live=False):
        # The short unpitched edge leads two inharmonic resonances.
        t = clock(d)
        y = np.sin(TAU*f*t*(1+.011*t/d))
        y += (.54*np.sin(TAU*f*1.67*t)+.29*grain(t,2910))*np.exp(-9*t/d)
        add(at, amp*y*ramp(t/.003)*np.exp(-5*t/d)*ramp((d-t)/.012), pan, live)

    def particles(at, d, pan, spread, count, amp, kind, live=False):
        for _ in range(count):
            onset = at+d*rnd(0,1)**1.5
            p = np.clip(pan+rnd(-spread,spread),-.96,.96)
            k = amp*rnd(.32,1.)
            if kind=='water':
                f = rnd(312,1490)
                knock(onset,rnd(.045,.134),p,k,f,f*rnd(1.36,2.14),live)
            elif kind=='fire':
                whoosh(onset,rnd(.012,.064),p,k,rnd(824,3230),638,.13,live=live)
            elif kind=='rock':
                knock(onset,rnd(.042,.158),p,k,rnd(219,590),rnd(78,144),live)
                whoosh(onset,.046,p,k*.42,rnd(679,1918),375,.12,live=live)
            else:
                glass(onset,rnd(.123,.413),p,k,rnd(1269,3097),live)

    def landing(at, pan, scale=1., body=1.):
        # Compression, overshoot and two diminishing wobbles of the gel.
        knock(at,.214,pan,.34*scale,217*body,64*body)
        whoosh(at,.145,pan,.095*scale,690,223,.12)
        t = clock(.469)
        damp = np.exp(-6.8*t)
        wobble = np.sin(TAU*(6.4*body*t-2*t*t))
        pitch = body*(201+82*damp*wobble+287*np.exp(-41*t))
        p = phase(pitch)
        y = (np.sin(p)+.24*np.sin(2*p))*(1+.31*wobble)
        add(at, .28*scale*y*damp*ramp(t/.005)*ramp((.469-t)/.08),pan)
        particles(at+.013,.156,pan,.12,8,.07*scale,'water')

    def quip(at, d, pan, amp, body, contour):
        # Different sizes of air pocket for the red, blue and newborn slimes.
        source = clock(d)
        duration = min(d,film_time(at+d)-film_time(at))
        t = clock(duration)
        pitch = body*np.interp(t,np.linspace(0,duration,len(contour)),contour)
        p = phase(pitch*(1+.031*np.sin(88*t)+.005*grain(source,84)[:len(t)]))
        y = np.sin(p)+.23*np.sin(2*p+.33)+.092*grain(source,1190)[:len(t)]
        if body < 1.2:
            y += .145*np.sin(p*.5)
            y *= .87+.13*np.sin(215*t)
        add(at,amp*y*shape(t,.36),pan)
        whoosh(at+d*.53,d*.58,pan,.115*amp,830,395,.27)

    def splash(at, pan, strength):
        knock(at,.284,pan,.338*strength,242,97)
        whoosh(at,.344,pan,.134*strength,581,1793,.104)
        whoosh(at+.056,.529,pan,.069*strength,2284,933,.248)
        particles(at,.397,pan,.269,31,.078*strength,'water')

    def pause(a,b,c,d,minimum):
        a,b,c,d = map(film_time,(a,b,c,d))
        t = clock(d-a)
        down = ramp(t/(b-a))
        up = ramp((t-(c-a))/(d-c))
        i = round(a*SR)
        out[i:i+len(t)] *= (1-(1-minimum)*down*(1-up))[:,None]

    # Open air and distant currents. The arena floats above the clouds.
    for side in (-1,1):
        for i in range(9):
            whoosh(3*i+rnd(0,.32),5.63,side*.86,.019,rnd(123,268),408,rnd(.28,.7),live=True)
            whoosh(3*i+rnd(0,.34),5.27,side*.73,.007,817,1422,.64,2.1,live=True)
    whoosh(.035,2.172,(-.59,.48),.071,113,584,.29)
    particles(.126,1.79,0,.79,18,.043,'light')
    for at,pan,body in ((1.02,-.48,1.),(1.42,.48,1.32)):
        whoosh(at-.431,.465,(pan*1.62,pan),.096,912,211,.733)
        glide(at-.324,.339,pan,.119,[653*body,521*body,172*body],.62)
        landing(at,pan,1.,body)
    glass(1.954,.523,.14,.063,1797)

    # Give this sequence its own random stream. Advance the original stream
    # by the 386738 draws of its first attack, preserving the downstream foley.
    tail_rng = rng
    tail_rng.bit_generator.advance(386738)
    rng = np.random.default_rng(951384)
    rnd = rng.uniform

    # Red lifts its head. A small elastic breath gives way to real flame.
    glide(1.63,.324,-.328,.139,[211,335,427,359],.59,.39,live=True)
    whoosh(1.656,.661,(-.72,-.19),.093,269,1091,.718,8,live=True)
    particles(1.847,.602,-.255,.338,38,.05,'fire',live=True)
    whoosh(1.916,.624,-.222,.112,88,217,.707,6,live=True)
    knock(2.32,.381,-.194,.361,224,69,live=True)
    whoosh(2.32,.249,-.235,.117,536,135,.126,live=True)

    # A throat rumble opens into two rough vocal folds with different pitch
    # curves. The brighter upper formant races ahead of the flame's low roar.
    t = clock(1.026)
    f = np.interp(t,[0,.132,.36,.59,.82,1.026],[113,167,128,202,155,89])
    f *= 1+.051*np.sin(71*t)+.031*grain(t,79,.55)
    p = phase(f)
    flutter = .77+.23*np.sin(TAU*34*t+.83*np.sin(35*t))
    throat = np.sin(p)+.52*np.sin(2.06*p)+.23*np.sin(3.39*p)
    breath = .374*grain(t,493,.28)+.18*grain(t,963,.39)
    roar = np.tanh((throat+breath)*1.38)*flutter
    add(2.32,.181*roar*shape(t,.375),(-.34,.393),live=True)
    glide(2.56,.631,(-.33,.46),.124,[304,513,399,247,192],.28,.79,live=True)
    knock(2.57,.39,-.26,.572,242,58,live=True)
    whoosh(2.57,.188,-.233,.161,1597,426,.091,live=True)
    whoosh(2.573,.932,(-.451,.527),.157,152,472,.223,9,live=True)
    particles(2.578,1.064,.03,.65,68,.062,'fire',live=True)

    # Blue inflates. A rubbery pitch drop and two outward-moving streams
    # leave the midline clear for the dragon passing through the ring.
    knock(3.2,.174,.476,.213,421,923,live=True)
    glide(3.224,.199,.419,.128,[631,795,541,346],.357,.13,live=True)
    glide(3.33,.362,.224,.244,[574,411,183,114,207,148],.464,.66,live=True)
    knock(3.673,.224,.102,.268,209,87,live=True)
    for side in (-1,1):
        whoosh(3.325,.401,(.23,side*.867),.109,467,1546,.653,live=True)
        particles(3.371,.318,side*.48,.283,18,.073,'water',live=True)
        whoosh(3.828,.384,(side*.38,side*.921),.089,1371,653,.169,live=True)
        particles(3.844,.228,side*.67,.207,14,.055,'water',live=True)
    whoosh(3.643,.417,(-.83,.89),.189,1242,168,.472,live=True)
    knock(3.84,.239,.041,.234,408,94,live=True)
    glide(3.691,.36,(-.58,.74),.093,[674,782,349,246],.462,.39,live=True)
    particles(3.757,.562,.167,.667,34,.056,'fire',live=True)
    whoosh(4.117,.373,(-.62,.718),.135,2041,394,.51,live=True)
    whoosh(4.31,.523,(.41,-.142),.144,368,129,.619,live=True)
    whoosh(4.427,.426,(-.734,.38),.097,681,2159,.767,live=True)

    # The glowing ridge splits first. Pressure vents from inside the rock
    # a fraction later, then the rubble falls behind the next spell.
    knock(4.88,.816,-.018,.662,168,43,live=True)
    knock(4.889,.202,.058,.413,517,141,live=True)
    whoosh(4.88,.143,.04,.186,1726,413,.069,live=True)
    for side in (-1,1):
        whoosh(4.89,.695,(0,side*.857),.181,216,80,.152,live=True)
        whoosh(4.937,.387,(.041,side*.751),.092,915,289,.142,live=True)
    particles(4.901,.462,0,.832,51,.128,'rock',live=True)
    particles(4.94,.467,0,.684,36,.047,'fire',live=True)
    particles(5.325,.446,-.057,.726,22,.049,'rock',live=True)
    whoosh(5.17,.78,(-.052,.179),.055,121,69,.234,live=True)
    whoosh(4.696,.189,(.197,-.016),.079,173,944,.688,live=True)
    whoosh(4.88,.133,(-.202,.488),.128,1725,588,.146,live=True)
    knock(5.03,.564,.036,.641,198,53,live=True)
    for side in (-1,1):
        whoosh(5.03,.393,(0,side*.862),.131,375,112,.134,live=True)
    particles(5.042,.286,0,.752,22,.083,'rock',live=True)

    rng = tail_rng
    rnd = rng.uniform
    # The two circles and the upward counterattack.
    whoosh(6.481,.495,(-.67,.41),.227,798,136,.549)
    glide(6.554,.384,(-.48,.36),.138,[711,494,178],.587,.28)
    whoosh(6.719,.261,.03,.137,127,62,.771)
    knock(7.02,.462,.018,.767,204,53)
    whoosh(7.02,.081,.016,.192,991,242,.073)
    splash(7.03,.036,.944)
    quip(7.159,.378,(.052,-.74),.278,1.,[487,891,713,347])

    # Water converges on the glowing circle. All times in this extra layer
    # are presentation seconds, with the centred collision exactly at 6.22.
    state = rng.bit_generator.state
    for side in (-1,1):
        whoosh(5.65,.53,(side*.84,.018),.063,807,191,.72,9,live=True)
    t = clock(.43)
    pressure = np.sin(phase(72+115*(t/.43)**2))
    add(5.75,.139*pressure*shape(t,.759),.04,live=True)
    glass(5.756,.246,.196,.092,1536,live=True)
    t = clock(.136)
    thump = np.sin(phase(128+369*np.exp(-40*t)))
    add(6.22,.338*thump*shape(t,.058),.02,live=True)
    # Pitch and spray brightness rise together as the fountain accelerates.
    whoosh(6.221,.335,.012,.176,102,393,.238,live=True)
    whoosh(6.26,.28,.028,.121,367,1924,.598,live=True)
    t = clock(.28)
    add(6.26,.107*shape(t,.53)*np.sin(phase(158+647*(t/.28)**1.42)),0,live=True)
    # Pressure expands from the centre into the upper spray. Several
    # overlapping wakes spread outwards as the camera accelerates skyward.
    knock(6.222,.55,0,.419,139,46,live=True)
    whoosh(6.223,.346,.04,.19,237,879,.109,live=True)
    for side in (-1,1):
        whoosh(6.241,.441,(0,side*.962),.127,127,285,.25,live=True)
        whoosh(6.312,.706,(side*.12,side*.83),.083,441,2146,.313,live=True)
    whoosh(6.478,.853,(-.29,.25),.101,369,1442,.474,live=True)
    # The foamy spray turns to falling droplets below red.
    for side in (-1,1):
        whoosh(6.55,.72,(side*.19,side*.82),.036,2109,714,.164,live=True)
    for _ in range(47):
        t = clock(rnd(.031,.097))
        f = rnd(386,1734)
        q = np.exp(-6*t/t[-1])
        drip = np.sin(phase(f*(1.65-.78*q)))*q*ramp(t/.0015)*ramp((t[-1]-t)/.005)
        add(6.55+.615*rnd(0,1)**1.65,rnd(.019,.058)*drip,rnd(-.87,.87),live=True)
    rng.bit_generator.state = state

    # Save the meteor's noise stream while replacing the airborne action.
    rng.bit_generator.advance(593887)
    state = rng.bit_generator.state
    # The first braking jet slips sideways. A short strained squeak and
    # thinning exhaust give way to the free rush of air again.
    whoosh(6.342,1.954,(.34,-.67),.143,447,106,.406,live=True)
    whoosh(6.699,1.124,(-.69,.247),.094,171,1075,.613,live=True)
    whoosh(7.487,.659,(.668,-.778),.114,1008,289,.531,live=True)
    whoosh(7.54,.39,(-.534,.337),.157,238,1194,.338,live=True)
    glide(7.571,.313,(-.41,.24),.183,[334,441,545,271,211],.464,.58,live=True)
    particles(7.572,.29,-.11,.505,17,.059,'fire',live=True)
    whoosh(7.813,.268,(.381,-.418),.114,1074,337,.48,live=True)
    # A stronger sustained shove arrests the tumble. The gel overshoots
    # and recoils once before red turns to counterattack.
    whoosh(8.07,.48,(-.53,-.117),.19,163,642,.423,live=True)
    whoosh(8.089,.437,(.526,-.168),.094,1397,512,.68,live=True)
    glide(8.087,.433,-.236,.182,[248,324,476,529,408,303],.602,.52,live=True)
    particles(8.089,.369,-.241,.417,29,.055,'fire',live=True)
    knock(8.28,.203,-.187,.284,237,95,live=True)
    glide(8.315,.237,-.221,.137,[198,101,284,229],.361,.27,live=True)
    glide(8.541,.306,-.283,.138,[197,271,403,337],.632,.45,live=True)
    whoosh(8.687,.729,(-.427,.131),.133,371,156,.534,live=True)
    # Cracks travel outward across the first air seal. Only the second
    # seal holds, spreading a deeper jet down both sides of the tumbling gel.
    whoosh(7.85,.167,(-.316,.41),.124,1768,433,.165,live=True)
    for at,p in ((7.853,-.119),(7.879,.327),(7.921,-.54),(7.957,.708)):
        glass(at,.103,p,.096,rnd(1392,2486),live=True)
        whoosh(at,.046,p,.053,2449,757,.09,live=True)
    knock(8.08,.267,-.166,.349,189,73,live=True)
    for side in (-1,1):
        whoosh(8.08,.35,(-.103,side*.741),.123,142,637,.368,live=True)
    # A tiny rubbery smile and one glint as red turns to counter.
    glide(9.017,.165,-.237,.112,[361,618,589,413],.483,.233,live=True)
    glass(9.104,.176,-.163,.086,2147,live=True)
    rng.bit_generator.state = state

    # The meteor forms overhead. Cloud break, close pass, then growing tremors.
    quip(10.354,.482,-.26,.22,1.,[373,452,529,645,527])
    whoosh(10.36,2.535,(-.54,.178),.139,135,476,.524,7)
    whoosh(10.651,1.614,(.67,-.217),.108,1019,167,.713)
    particles(10.594,2.291,-.209,.693,71,.049,'fire')
    particles(11.081,.987,0,.734,16,.071,'rock')
    knock(12.18,.729,.017,.572,152,54)
    for side in (-1,1):
        whoosh(12.18,.831,(0,side*.912),.146,319,927,.148)
    whoosh(12.896,.892,(.87,-.844),.185,514,82,.289)
    whoosh(12.995,.506,(.739,-.784),.093,1257,269,.309)
    whoosh(13.408,2.214,(-.431,.31),.165,128,311,.794,11)
    whoosh(13.898,1.698,(.172,-.108),.188,72,117,.873,6)
    particles(13.291,2.236,.08,.762,69,.055,'fire')
    for j, at in enumerate((13.971,14.338,14.64,14.891,15.103,15.271,15.416)):
        knock(at,.309,.039,.112+.026*j,112,49)

    # Long atmospheric drag, with a rough low core and an irregular wake
    # of ablating rock. Stop before the close-up of blue's eye.
    state = rng.bit_generator.state
    t = clock(3.48)
    travel = ramp(t/3.48)
    rumble = (.079*(1-travel)*grain(t,141,.52)+.116*travel*grain(t,76,.48))
    add(10.52,rumble*ramp(t/.37)*ramp((3.48-t)/.277),(.21,-.178),live=True)
    whoosh(10.52,2.47,(.477,-.483),.074,244,888,.51,live=True)
    whoosh(11.741,2.211,(-.638,.548),.077,837,212,.723,live=True)
    particles(10.535,3.211,.039,.813,77,.048,'fire',live=True)
    particles(10.863,2.843,-.052,.706,29,.057,'rock',live=True)
    # Pressurized gas rolls along the meteor's leading edge. Cavities in
    # the melt open with a low wet burble before turning to dry crackles.
    t = clock(3.233)
    heat = ramp(t/.688)*ramp((t[-1]-t)/.39)
    drag = .071*grain(t,76,.32)+.034*grain(t,169,.36)
    add(10.702,heat*drag,(-.158,.112),live=True)
    for at in rnd(10.94,13.649,26):
        p = rnd(-.64,.61)
        f = rnd(102,239)
        knock(at,rnd(.095,.189),p,rnd(.054,.132),f,f*1.87,live=True)
        whoosh(at+.017,.075,p,.038,491,1576,.228,live=True)
    rng.bit_generator.state = state

    # The pupil contracts. Air pockets rise inside the water slime and gather
    # around a low, pulsing pressure sound. Keep the extra bubbles independent
    # of the random seed used for the later impacts and the other slimes.
    pause(15.504,15.571,18.813,18.98,.092)
    glide(15.56,.166,.104,.197,[1537,711,412],.114,.19)
    glass(15.568,.357,.051,.136,2624)
    whoosh(15.861,.334,.244,.037,482,273,.701)
    knock(16.18,.112,.139,.131,227,594)
    knock(16.211,.346,.128,.163,128,309)
    t = clock(1.14)
    p = phase(115+77*t+13*np.sin(47*t)+7*np.sin(31*t))
    add(16.18,.061*shape(t,.714)*(.71+.29*np.cos(39*t))*np.sin(p),.109)
    bubble = np.random.default_rng(184624).uniform
    for u in np.linspace(0,1,27):
        at = 16.236+.967*(1-(1-u)**1.48)+bubble(0,.012)
        d = bubble(.069,.146)*(1-.34*u)
        f = (204+292*u)*bubble(.77,1.31)
        glide(at,d,bubble(-.061,.263),bubble(.049,.126),
              [f*.78,f,f*1.54,f*1.79],.196,.283)
    knock(17.171,.117,.079,.109,372,871)

    # The elastic cavity fills in one long pull. Unvoiced turbulence travels
    # inward from either cheek while the focused slime holds its mouth open.
    state = rng.bit_generator.state
    t = clock(.592)
    u = ramp(t/.592)
    intake = (.052*grain(t,414,.39)*(1-u)+.073*grain(t,1127,.33)*u)
    add(16.10,intake*shape(t,.713)*(.91+.09*np.sin(34*t)),.086)
    # Keep the two intake layers in their original random draw order.
    whoosh(16.10,.592,(-.51,.086),.027,776,1641,.672)
    # One wisp from the screen-right corner and a faint pressure leak there.
    pan = (.12,.31)
    whoosh(16.754,.221,pan,.036,2427,1021,.156)
    whoosh(16.903,.388,pan,.019,1938,807,.224,11.)
    whoosh(19.26,.165,pan,.017,2120,3018,.531)
    whoosh(16.10,.592,(.51,.086),.027,776,1641,.672)
    rng.bit_generator.state = state

    # A light gust carries one dry leaf. Its edge brushes the lake gently,
    # followed by two small outward ripples, with no heavy splash.
    whoosh(17.32,.613,(-.48,.17),.019,344,927,.397,6.7)
    whoosh(17.781,.565,(.17,-.023),.014,1017,415,.514,8.4)
    # Let the approach fall nearly silent, leaving the leaf contact itself.
    pause(18.031,18.244,18.386,18.674,.207)
    knock(18.346,.329,.003,.089,259,477)
    knock(18.35,.158,-.021,.051,668,973)
    for side in (-1,1):
        whoosh(18.346,.561,(0,side*.46),.016,966,356,.066)
        particles(18.362,.237,side*.088,.106,6,.009,'water')
    knock(18.512,.197,-.051,.032,334,589)
    knock(18.678,.119,.093,.017,418,702)

    # Eye flash, followed by an intake that narrows toward the mouth.
    knock(18.98,.315,.121,.47,312,88)
    whoosh(18.98,.162,.104,.163,2073,529,.083)
    for i in range(14):
        at = 18.981+i*.029+rnd(0,.017)
        p = rnd(-.533,.683)
        glide(at,.053,p,.086,[rnd(800,2200),226,1242,381],.17,.43)
        whoosh(at,.041,p,.074,1818,2944,.194)
    glass(19.026,.468,.27,.119,2148)
    whoosh(19.08,.327,(.724,.138),.128,361,1438,.819,11)
    glide(19.124,.307,.117,.187,[111,141,175,274,491],.84,.53)
    glide(19.326,.111,.112,.108,[361,517,882],.675,.28)
    pause(19.407,19.43,19.529,19.541,.024)

    # A short seal rupture, low pressure surge and narrow water jet. Keep
    # the initial crack near the centre so it survives playback in mono.
    splash(19.69,.324,1.131)
    knock(19.53,.537,.067,.816,218,51)
    glide(19.53,.069,.043,.432,[1534,578,376,236,168],.048,.61)
    t = clock(.22)
    p = phase(71+153*np.exp(-33*t))
    shell = .35*np.sin(2.12*p)+.29*np.sin(3.86*p)+.18*np.sin(6.27*p)
    add(19.531,shell*ramp(t/.002)*np.exp(-20*t)*ramp((.22-t)/.043),.03)
    # Turbulence is bright at the nozzle, then thins to droplets. The back
    # wash fans outward a little later as the caster recoils.
    t = clock(.679)
    spray = grain(t,2315,.436)*(.82+.18*np.sin(239*t))
    add(19.53,.173*spray*shape(t,.031),(.21,-.483))
    for u in np.linspace(0,1,24):
        f = bubble(393,1056)
        glide(19.539+.517*u,bubble(.033,.084),.33-.633*u,
              bubble(.036,.084),[f*.91,f*1.22,f*1.69],.176)
    jet = True
    whoosh(19.53,.714,(.321,-.487),.203,494,205,.101)
    whoosh(19.631,.588,(.684,-.431),.108,1742,642,.423)

    # Keep this extra spray independent of the later rock and liquid debris.
    state = rng.bit_generator.state
    whoosh(19.53,.054,.024,.34,2486,1014,.048)
    whoosh(19.535,.172,-.08,.198,891,339,.079)
    for side in (-1,1):
        whoosh(19.69,.309,(.22,side*.841),.127,218,1043,.168)
        particles(19.705,.232,side*.374,.264,13,.058,'water')
    knock(19.69,.294,.223,.343,159,62)
    # 17.93 s launch, 18.50 s end of recoil. The camera then follows the blade.
    whoosh(19.84,.32,(.947,-.965),.213,1261,312,.48)
    whoosh(19.886,.222,(.843,-.901),.144,3117,1173,.441)
    glide(19.891,.218,(.84,-.846),.112,[1448,1331,722,438],.418,.184)
    # The extended flight has its own high-frequency spray to keep the leading
    # edge crisp as the camera pulls alongside. These are presentation times.
    whoosh(18.13,.427,(.42,.91),.081,562,1831,.261,14,live=True)
    whoosh(18.46,.809,(.63,-.78),.107,2341,876,.477,17,live=True)
    jet = False
    whoosh(18.889,.311,(-.24,-.85),.129,308,111,.752,live=True)
    whoosh(18.996,.198,(.197,-.76),.078,817,2610,.804,live=True)
    rng.bit_generator.state = state
    # The water blade keeps cutting through a single continuous fracture.
    pause(20.17,20.22,20.512,20.534,.19)
    # Preserve the noise sequence of the later stone debris and liquid burst.
    rng.bit_generator.advance(22834)
    state = rng.bit_generator.state
    at = CUT_FRAME/60
    t = clock((BREAK_FRAME-CUT_FRAME)/60)
    u = t/t[-1]
    window = ramp(t/.019)*ramp((t[-1]-t)/.119)
    # A broad spray tracks the blade. Its high edge recedes into the rock.
    spray = .056*grain(t,922,.67)+.031*grain(t,2260,.47)
    add(at,window*spray*(.38+.91*np.exp(-4*u)),(.39,-.31),live=True)
    # Overlapping bands of airflow and grinding stone evolve freely, with
    # roughness driven by random pressure instead of a repeating envelope.
    load = ramp((u-.045)/.648)
    bed = .057*grain(t,124,.55)+.023*grain(t,337,.46)
    add(at,window*(.69+.32*load)*bed,0.,live=True)
    for side in (-1,1):
        friction = np.tanh(.74*grain(t,96,.51))
        rubble = grain(t,358,.58)*(.034+.017*friction)
        air = grain(t,691,.57)*.031
        add(at,window*(air*(1-.48*load)+rubble*load),(.67*side,.28*side),live=True)
    rng.bit_generator.state = state

    # 20.516 scene seconds maps exactly to presentation frame 1172.
    knock(20.516,.946,0,.919,154,44)
    knock(20.537,.361,.081,.398,447,127)
    for side in (-1,1):
        whoosh(20.516,.879,(0,side*.846),.226,232,89,.112)
        whoosh(20.53,.361,(0,side*.76),.129,1057,358,.131)
    particles(20.535,.948,.014,.879,76,.134,'rock')
    particles(20.56,.746,0,.797,29,.067,'light')
    # Keep the preceding cut intact. A broad wake of hot fragments follows
    # the initial break and falls away as the camera turns back toward red.
    state = rng.bit_generator.state
    start = BREAK_FRAME/60
    whoosh(start,.237,.019,.136,1029,284,.137,live=True)
    for side in (-1,1):
        whoosh(start+.048,.489,(.02,side*.932),.149,127,356,.38,live=True)
        whoosh(start+.082,.431,(side*.28,side*.91),.084,1491,694,.308,live=True)
        particles(start+.071,.384,side*.517,.35,20,.089,'rock',live=True)
    whoosh(start+.117,.504,(.131,-.143),.132,104,66,.457,live=True)
    # The rock shell gives way. A tumbling fragment crosses the lens as
    # the debris opens onto red's face. Keep the continuous cut untouched.
    knock(start+.026,.378,-.071,.317,236,61,live=True)
    whoosh(start+.004,.272,(.097,.426),.116,594,142,.124,live=True)
    whoosh(19.966,.279,(-.948,.962),.143,1156,171,.584,live=True)
    glide(20.052,.15,(-.865,.831),.084,[527,491,247,168],.506,.337,live=True)
    whoosh(20.094,.096,(-.491,.566),.071,2533,976,.386,live=True)
    rng.bit_generator.state = state
    # Keep the later vortex and the ending independent of this close-up.
    rng.bit_generator.advance(48881)
    state = rng.bit_generator.state
    # The reflection fills the eye. A narrow blade rushes past red's cheek
    # and parts the clouds farther away, leaving a wide hollow in the wind.
    whoosh(1213/60,.812,(.472,-.163),.088,212,1321,.856,live=True)
    whoosh(20.414,.628,(.063,-.104),.089,110,468,.843,live=True)
    whoosh(20.904,.331,(.934,-.928),.174,1411,274,.491,live=True)
    glide(20.975,.198,(.751,-.817),.105,[2131,1855,811],.43,live=True)
    t = clock(.184)
    add(1264/60,.097*shape(t,.074)*grain(t,2247,.42),(-.316,-.782),live=True)
    for side in (-1,1):
        whoosh(21.32,.513,(0.,side*.96),.136,282,1017,.141,live=True)
        whoosh(21.347,.404,(side*.29,side*.817),.062,1921,617,.186,live=True)

    # Red takes a quick breath and breaks into a headlong, uneven laugh.
    # Short airy onsets lead a rubbery voiced throat and a falling last exhale.
    whoosh(21.764,.171,-.312,.068,652,1439,.678,live=True)
    for at,d,base,strength,pan in (
            (21.94,.148,416,.34,-.23), (22.066,.126,458,.31,-.25),
            (22.168,.109,423,.287,-.217), (22.26,.204,384,.345,-.185)):
        t = clock(d)
        u = t/d
        hz = base*np.interp(u,[0,.198,.38,.716,1],[.82,1.31,1.17,.831,.647])
        p = phase(hz*(1+.034*np.sin(136*t)+.015*grain(t,84)))
        vowel = np.sin(p)+.364*np.sin(2*p+.36)+.136*np.sin(3*p+.67)+.182*np.sin(.5*p)
        breath = grain(t,1137,.477)*shape(t,.116)
        voice = vowel*shape(t,.372)*(.899+.101*np.sin(174*t))
        add(at,strength*(voice+.257*breath),pan,live=True)
    whoosh(22.335,.214,-.197,.037,896,323,.251,live=True)
    rng.bit_generator.state = state

    # Counter-rotating water and fire columns meet and burst into a tidal wave.
    whoosh(22.081,1.883,(.68,.079),.171,314,692,.633,6)
    whoosh(22.211,1.718,(-.673,-.063),.197,117,286,.69,8.4)
    particles(22.15,1.607,.419,.38,82,.071,'water')
    particles(22.271,1.494,-.413,.388,68,.068,'fire')
    # Save the ending's noise stream while replacing the contact motion.
    rng.bit_generator.advance(94280)
    knock(23.26,.491,0,.714,242,69,live=True)
    whoosh(23.26,.321,.041,.191,457,1436,.162,live=True)
    state = rng.bit_generator.state
    # One continuous front: fire pushes right, water forces it back left,
    # then both streams compress at the centre before bursting.
    origin = 23.26
    t = clock(1.107)
    times = [23.26,23.347,23.54,23.668,23.86,23.993,24.16,24.367]
    positions = [0,.071,.59,.532,-.573,-.511,0,0]
    pan = np.interp(origin+t,times,positions)
    pressure = ramp(t/.025)*ramp((1.107-t)/.147)
    core = .121*grain(t,152,.45)+.071*grain(t,427,.52)
    add(origin,pressure*core,pan,live=True)
    whoosh(23.208,.256,(-.459,.246),.173,1338,236,.261,live=True)
    whoosh(23.314,.47,(-.284,.715),.143,194,578,.529,live=True)
    particles(23.356,.322,.364,.282,21,.059,'fire',live=True)
    whoosh(23.643,.467,(.728,-.654),.155,619,237,.494,live=True)
    particles(23.705,.331,-.364,.283,31,.065,'water',live=True)
    for side in (-1,1):
        whoosh(23.964,.345,(side*.76,.018),.114,333,1286,.624,live=True)
    for at in rnd(23.264,24.247,41):
        p = np.clip(np.interp(at,times,positions)+rnd(-.174,.174),-.85,.85)
        whoosh(at,rnd(.011,.042),p,rnd(.019,.054),rnd(1840,3490),976,.166,live=True)
    # The fire dragon surfaces inside the left vortex. Its rough lower
    # voice rises through the wind and tails off before the caster cuts.
    t = clock(.396)
    pitch = np.interp(t,[0,.064,.18,.325,.396],[124,182,152,91,79])
    p = phase(pitch*(1+.054*grain(t,71,.39)))
    snarl = np.sin(p)+.58*np.sin(2.068*p)+.28*np.sin(3.447*p)
    snarl += .39*grain(t,593,.46)+.156*grain(t,1247,.38)
    add(22.93,.249*np.tanh(snarl*1.45)*shape(t,.343),(-.596,-.117),live=True)
    # The close-ups have different timbres: a fierce throaty push and
    # the airy, higher answer of the water slime.
    glide(23.33,.195,-.42,.223,[303,461,418,239],.359,.613,live=True)
    whoosh(23.35,.146,-.34,.069,587,314,.219,live=True)
    glide(23.70,.17,.428,.173,[632,843,718,532],.362,.146,live=True)
    particles(23.725,.153,.374,.194,11,.074,'water',live=True)
    for at in rnd(22.864,24.085,19):
        p = rnd(-.688,.726)
        whoosh(at,.123,p,.044,890,1652,.22,live=True)
        glass(at+.016,.093,p,.045,rnd(1212,2287),live=True)
    # A tearing hiss and fine electrical arcs follow the rim as it breaks.
    whoosh(24.18,.122,(-.553,.607),.121,1728,671,.115,live=True)
    for at in rnd(24.18,24.243,11):
        p = rnd(-.667,.713)
        glide(at,.027,p,.047,[2361,807,2032,539],.14,.234,live=True)
        glass(at,.115,p,.063,rnd(1326,2644),live=True)
    rng.bit_generator.state = state
    pause(24.178,24.317,24.365,24.395,.128)
    knock(24.39,.831,0,.924,178,47)
    for side in (-1,1):
        splash(24.396,side*.293,1.12)
        whoosh(24.39,1.168,(0,side*.916),.204,182,862,.137)
        whoosh(24.457,.921,(side*.247,side*.893),.083,922,1755,.241)
        particles(24.542,1.072,side*.47,.448,46,.074,'water')

    # Two soft landings followed by the little star's spring and a shared laugh.
    for at,pan,body in ((25.807,-.43,1.),(26.194,.414,1.32)):
        whoosh(at-.404,.411,(pan*1.69,pan),.097,685,142,.743)
        landing(at,pan,.986,body)
        knock(at+.274,.144,pan,.129,151*body,311*body)
    knock(26.77,.176,0,.223,423,1099)
    landing(26.77,0,.769,1.71)
    glass(26.777,.501,.062,.142,2091)
    particles(26.785,.426,.033,.419,13,.069,'light')
    quip(26.91,.399,.012,.193,2.02,[411,643,579,439])
    # Two turning glances travel across the frame. The baby's first hop
    # lands on soft gel, then the little crown rocks on its hinge.
    whoosh(27.26,.198,(-.412,-.19),.052,371,863,.58)
    knock(27.358,.077,-.268,.102,672,332)
    whoosh(27.454,.186,(.398,.171),.047,493,1137,.463)
    knock(27.559,.08,.256,.094,841,441)
    quip(27.712,.173,.011,.138,1.92,[427,493,617,582])
    glide(27.886,.349,(.017,-.313),.143,[382,646,846,665,391],.34,.243)
    whoosh(27.895,.337,(.025,-.364),.059,1027,361,.514)
    landing(28.24,-.326,.464,1.687)
    glass(28.299,.261,-.292,.109,1748)
    quip(28.379,.179,-.283,.139,1.,[457,664,478,413])
    glide(28.594,.246,(-.314,.02),.113,[458,783,712,371],.389,.194)
    whoosh(28.609,.237,(-.268,.011),.053,942,418,.463)
    landing(28.85,.017,.426,1.733)
    # Red laughs first, blue answers more softly as the camera pulls away.
    quip(28.942,.179,-.245,.19,1.,[328,496,441,279])
    quip(29.102,.151,-.222,.18,1.,[389,538,408,322])
    quip(29.246,.228,-.173,.135,1.,[344,476,351,252])
    quip(29.315,.322,.218,.142,1.37,[393,537,506,437,318])
    whoosh(29.05,.914,(.371,-.264),.024,351,173,.419)
    glass(29.492,.432,.013,.044,2054)

    out[:SR//5] *= ramp(clock(.2)/.2)[:,None]
    out[-SR//3:] *= ramp(clock(1/3)[::-1]*3)[:,None]
    out = np.tanh(1.39*out)
    return out*(10**(-5/20)/np.max(np.abs(out)))


def main():
    audio = synthesize()
    assert audio.shape == (N,2) and np.isfinite(audio).all()
    pcm = np.rint(audio*32767).astype('<i2')
    path = Path(__file__).with_suffix('.wav')
    with wave.open(str(path),'wb') as wav:
        wav.setparams((2,2,SR,N,'NONE','not compressed'))
        wav.writeframes(pcm.tobytes())
    with wave.open(str(path),'rb') as wav:
        assert wav.getparams()[:4] == (2,2,SR,N)
        samples = np.frombuffer(wav.readframes(N),'<i2').reshape(N,2)
    assert np.array_equal(samples,pcm) and not samples[[0,-1]].any()
    assert not np.array_equal(samples[:,0],samples[:,1])
    print(f'{path.name}: {N/SR:.3f} s, {SR} Hz stereo PCM16')
    for name,x in zip('LR',samples.T/32768.):
        peak,rms = 20*np.log10([np.max(np.abs(x)),np.sqrt(np.mean(x*x))])
        print(f'{name} peak {peak:.3f} dBFS, RMS {rms:.3f} dBFS')


if __name__ == '__main__':
    main()
