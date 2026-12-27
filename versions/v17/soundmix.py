"""40 s cut. Run python -B soundmix.py to rebuild mix.wav and qa/audio.json.

The only input is the existing stereo score. All weather, creature, physical
and magical effects are generated here on a 48 kHz sample clock. Schedule the
effects on the new clock before synthesis to preserve their frequencies.
Use the preroll only to restore the cannon's initial transient.
"""
import hashlib
import json
from pathlib import Path
import wave

import numpy as np
from pace import to40


ROOT = Path(__file__).resolve().parent
SR, FPS = 48000, 60
TRIM = SR*3
ATTACK = round(.08*SR)
N = SR*40
SOURCE_N = N+TRIM
TAU = 2*np.pi
SEED = 895360

# The effects and score automation run on the original production timeline.
SOURCE_CUES = {
    'rain':0., 'attraction':1.27, 'repulsion':1.99, 'purple_fusion':2.51,
    'double_cannon':2.94, 'tower_hit':3.85, 'arm_break':4.25,
    'fall':5.44, 'regrow':6.73,
    'dash_1':7.35, 'dash_2':7.96, 'dash_3':8.60, 'dash_4':9.32, 'dash_5':9.94,
    'ground':10.42, 'arc_counter':11.32, 'cosmic_pull':12.17, 'dual_domain':13.12,
    'cosmos':13.67, 'shrine_rise':15., 'shrine_lands':16.33, 'sphere_slashes':17.,
    'field_shatter':19.08, 'burnout':19.35, 'ambush':20.29, 'reverse_ticks':20.4,
    'restored':21.70, 'mini_sphere':22.05, 'rupture':23.49,
    'red_strike':24.55, 'blue_strike':25.41, 'thunder_fist':26.22,
    'summon':27.07, 'giant_lands':28.53, 'sword_swing':29.74,
    'orb_hits':30.55, 'adapt':31.58, 'orb_blocked':32.55,
    'sword_swipe':33.61, 'tower_collapse':33.89, 'crystal_beast':34.57,
    'vortex_crush':35.49, 'blue_regrow':36.32, 'blue_flash':37.17,
    'combo':38.01, 'red_fires':39.32, 'giant_leap':40.59, 'acceleration':41.33,
    'air_punch':42.13, 'needle':43.12, 'vortex_pull':44.12, 'intercept':44.74,
    'collision':45.92, 'compression':46.73, 'city_blast':47.85,
    'ringing':49.35, 'hidden_charge':50.64, 'space_cut':51.47,
    'separate':52.21, 'bounce':53.14,
}

def clock(t):
    """Production time including the 3 s preroll, mapped to the new cut."""
    return TRIM/SR+to40(t-TRIM/SR)


# Published cues omit preroll and use the same sample clock as the renderer.
CUES = {'double_cannon':0.}
CUES.update({key:(round(clock(t)*SR)-TRIM)/SR for key,t in SOURCE_CUES.items()
             if round(t*SR)>=TRIM})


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


def fader(points):
    """Cubic dB automation, common to the left and right channels."""
    level = np.zeros(SOURCE_N)
    for (a,x),(b,y) in zip(points,points[1:]):
        i,j = round(clock(a)*SR),round(clock(b)*SR)
        level[i:j] = x+(y-x)*smooth(np.arange(j-i)/(j-i))
    return 10**(level[:,None]/20)


def stage():
    rng = np.random.default_rng(SEED)
    uniform = rng.uniform
    rain = np.zeros((54*SR,2))
    action = np.zeros((SOURCE_N,2))
    bus = rain
    c = SOURCE_CUES

    def span(at,d):
        # Keep continuous rain at real speed. Each gesture has its own
        # duration, including gestures that span more than one edit.
        return d if bus is rain else clock(at+d)-clock(at)

    def send(at,y,pan):
        start = round((at if bus is rain else clock(at))*SR)
        if isinstance(pan,tuple):
            pan = np.linspace(*pan,len(y))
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
        d = span(at,d)
        t = sec(d)
        u = smooth(t/d)*np.pi/2
        y = texture(t,lo)*np.cos(u)+texture(t,hi)*np.sin(u)
        send(at,k*y*arch(t,peak),pan)

    def sweep(at,d,pan,k,path,peak=.39,rough=.2):
        d = span(at,d)
        t = sec(d)
        hz = np.interp(t,np.linspace(0,d,len(path)),path)
        p = phase(hz)
        y = np.sin(p)+rough*(.54*np.sin(2.09*p)+.32*np.sin(3.17*p))
        send(at,k*y*arch(t,peak),pan)

    def thump(at,d,pan,k,hi=246,lo=62):
        d = span(at,d)
        t = sec(d)
        q = np.exp(-6.3*t/d)
        p = phase(lo+(hi-lo)*q)
        # Secondary modes give a small speaker something to carry above the bass.
        y = np.sin(p)+.26*np.sin(2.37*p)*q+.14*texture(t,hi*1.4)
        send(at,k*y*q*smooth(t/.0014)*smooth((d-t)/.005),pan)

    def shard(at,d,pan,k,hz):
        d = span(at,d)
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
        d = span(at,.459)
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
        d = span(at,d)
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

    def regrow(at,pan):
        rush(at-.14,.178,(pan*.5,pan),.082,374,1426,.884)
        sweep(at,.331,pan,.174,[138,294,573,386,296],.244,.295)
        gel(at+.033,pan,.223,1.21)
        spray(at,.313,pan,.253,24,.081,'water')
        shard(at+.021,.436,pan,.081,1282)

    def collapse(at,d,k,side):
        # Successive slab failures, then a broader plume of concrete dust.
        rush(at,d,(side*.367,-side*.372),.149*k,127,62,.427)
        for i,(delay,pan) in enumerate(((0,.25),(.13,.61),(.301,-.37),(.578,.72))):
            b = at+d*delay
            thump(b,.423*d,side*pan,k*(.407-.056*i),182-i*12,51)
            rush(b,.234*d,side*pan,.115*k,632,174,.119)
            spray(b,.261*d,side*pan,.36,14,.092*k,'stone')
        spray(at+.083,.641*d,side*.42,.532,37,.072*k,'glass')

    # Asphalt hiss, rain on signs and puddles. A separate bed lets the street
    # become audible again after the spatial cut.
    for side in (-1,1):
        for x in range(0,53,2):
            n = min(3.96,54-x)
            rush(x,n,side*.839,.018,1865,1169,.491)
            rush(x,n,side*.442,.012,413,242,.517)
        rush(0,.983,side*.711,.023,1017,2284,.15)
        rush(52.414,1.585,side*.874,.016,568,1691,.66)
    for _ in range(694):
        at,p = uniform(.016,53.908),uniform(-.943,.944)
        rush(at,uniform(.014,.084),p,uniform(.006,.032),uniform(1150,3838),854,.127)
    for _ in range(155):
        f = uniform(513,1589)
        thump(uniform(.01,53.839),.113,uniform(-.917,.917),uniform(.011,.041),f,f*1.63)
    # Remove 11 s from the steady rain during the muffled domain section.
    # The original rain profile at the start and end is untouched.
    bus = action
    x = smooth(np.linspace(0,1,2*SR))[:,None]*np.pi/2
    rain[13*SR:15*SR] = (np.cos(x)*rain[13*SR:15*SR]+np.sin(x)*rain[24*SR:26*SR])
    rain = np.vstack((rain[:15*SR],rain[26*SR:]))

    # Rooftop pressure. One field draws the rain inward while its opposite
    # opens outward. Fuse their paths into two offset fronts of one beam.
    rush(.017,1.264,(-.761,.432),.054,95,279,.352)
    rush(.16,1.122,(.828,-.193),.048,412,907,.72)
    volts(.694,.511,.426,.347,9,.041)
    a = c['attraction']
    for edge in (-1,1):
        rush(a,.598,(edge*.843,.327),.068,261,1481,.687)
    sweep(a,.607,(.613,.328),.082,[196,242,582,899],.744,.28)
    spray(a,.421,.382,.458,14,.047,'water')
    a = c['repulsion']
    thump(a,.393,.272,.427,285,72)
    for edge in (-1,1):
        rush(a,.413,(.281,edge*.891),.097,764,122,.198)
    spray(a,.284,.263,.398,17,.063,'ember')
    a = c['purple_fusion']
    thump(a,.275,.248,.469,419,85)
    sweep(a,.355,(.53,.139),.175,[739,164,241,963],.327,.38)
    draw_in(a+.032,.311,.089)
    volts(a,.32,.212,.228,15,.065)
    a = c['double_cannon']
    thump(a,.677,.308,.701,265,49)
    rush(a,.159,.27,.222,2153,528,.084)
    sweep(a,.447,(.746,-.383),.194,[1411,917,417,182],.114,.41)
    thump(a+.053,.537,-.121,.577,164,52)
    for side in (-1,1):
        rush(a+.041,.884,(.387,side*.931),.173,254,698,.181)
        rush(a+.08,.712,(side*.815,-.237),.073,1617,312,.711)
    volts(a,.741,.056,.839,31,.068)
    a = c['tower_hit']
    blast(a,.94,.916)
    spray(a,.719,-.192,.772,57,.091,'glass')
    collapse(a+.099,.929,.52,-1)
    a = c['arm_break']
    sweep(a-.13,.152,-.247,.146,[125,252,571],.728,.53)
    thump(a,.233,-.194,.381,346,94)
    rush(a,.077,(-.069,-.731),.213,1769,467,.116)
    gel(a+.019,-.377,.212,1.084)
    spray(a,.414,-.352,.511,29,.094,'water')
    a = c['fall']
    rush(a,1.176,(-.394,.187),.154,736,128,.638)
    sweep(a,.923,(-.363,.06),.107,[433,308,151,72],.491,.25)
    rush(a+.387,.294,(.711,-.788),.111,1371,432,.385)
    spray(a+.159,.857,-.083,.624,39,.071,'water')
    regrow(c['regrow'],-.287)

    # Accelerating punches leave short spray fans and distinct return paths.
    for j,(p,k,side) in enumerate(((-.24,.89,1),(.273,.99,-1),(-.42,1.06,1),
                                   (.19,1.04,-1),(-.18,1.15,1)),1):
        strike(c[f'dash_{j}'],p,k,side)
        flash(c[f'dash_{j}'],p,.714*k)
    a = c['ground']
    rush(a-.362,.364,(.499,-.133),.154,917,153,.719)
    blast(a,.83,.814)
    gel(a+.053,-.175,.203,.79)
    rush(a+.071,.498,(-.123,.811),.076,547,2034,.256)
    spray(a,.424,-.08,.74,39,.083,'water')
    a = c['arc_counter']
    rush(a-.364,.358,-.263,.082,214,862,.792)
    thump(a,.361,-.259,.451,282,73)
    rush(a,.743,(-.678,.756),.167,368,1078,.287)
    sweep(a,.671,(-.514,.763),.163,[148,351,834,529,226],.43,.51)
    spray(a,.585,-.179,.613,33,.056,'ember')

    # Outside the street. Let the low end continue travelling after all
    # high-frequency reflections disappear into the expanding blue sphere.
    a = c['cosmic_pull']
    draw_in(a,1.46,.086)
    for side in (-1,1):
        rush(a,.97,(side*.88,0.),.073,1087,79,.602)
        sweep(a+.08,1.41,(side*.61,-side*.34),.071,[161,92,51,115,526],.761,.42)
    a = c['dual_domain']
    # Both barriers open at the same sample on opposing sides of the frame.
    thump(a,.421,-.482,.412,203,58)
    rush(a,.671,(-.763,-.059),.117,119,496,.257)
    spray(a,.46,-.423,.419,23,.062,'ember')
    thump(a,.39,.488,.392,377,92)
    rush(a,.576,(.784,.083),.126,821,233,.27)
    spray(a,.364,.497,.319,21,.069,'glass')
    a = c['cosmos']
    thump(a,.95,.12,.531,153,41)
    for side in (-1,1):
        rush(a,2.65,(.15,side*.92),.091,114,411,.152)
        spray(a,.9,side*.44,.5,13,.041,'glass')
    a = c['shrine_rise']
    # The shrine sounds like a single large hide stretched over a deep body.
    t = sec(span(a,1.214))
    q = np.exp(-t*4.24)
    p = phase(62+64*np.exp(-t*38))
    membrane = np.sin(p)+.54*np.sin(p*1.593)+.231*np.sin(p*2.134)+.157*texture(t,393)
    send(a,.462*membrane*q*smooth(t/.002)*smooth((t[-1]-t)/.057),-.261)
    thump(a,.61,-.398,.426,277,72)
    creature(a,1.304,(-.55,-.16),.127,77)
    rush(a,1.33,(-.84,-.028),.131,79,432,.737)
    spray(a+.083,1.21,-.38,.51,54,.061,'stone')
    spray(a+.073,1.26,-.32,.52,49,.042,'ember')
    a = c['shrine_lands']
    blast(a,.84,.88)
    thump(a+.043,.86,-.26,.32,136,39)
    spray(a,.54,-.29,.736,32,.072,'stone')

    # Hard directional strokes roll around a hollow, resonating shell.
    a = c['sphere_slashes']
    for i,offset in enumerate((0,.265,.654,.796,1.09,1.34,1.51,1.62,1.86)):
        b = a+offset
        side = 1 if i%2 else -1
        p = .157+side*.29
        rush(b,.157,(side*.91,-side*.84),.137,2152,316,.21)
        sweep(b,.095,(side*.73,-side*.51),.11,[1386,556,162],.146,.29)
        thump(b+.033,.215,p,.329,346,86)
        shard(b+.038,.236,p,.087,uniform(716,1284))
        spray(b+.037,.114,p,.471,9,.055,'glass')
    a = c['field_shatter']
    blast(a,.837,.556)
    spray(a,.378,.056,.901,84,.087,'glass')
    a = c['burnout']
    sweep(a,.597,.234,.135,[639,247,135,57,43],.141,.56)
    rush(a,.683,(.413,.079),.083,1157,163,.137)
    volts(a,.37,.27,.241,14,.058)

    strike(c['ambush'],.246,.921,-1)
    flash(c['ambush'],.246,.978)
    # A rush of shards forms in reverse. Use increasingly close intervals
    # and moving sources so each small suction can be located in space.
    a = c['reverse_ticks']
    for offset in (0,.319,.534,.699,.845,.96,1.054,1.114,1.176,1.22):
        p = uniform(-.87,.87)
        f = uniform(799,1836)
        t = sec(span(a+offset,.104))
        y = np.sin(TAU*f*t*(1.027-.02*t))+.18*texture(t,2371)
        send(a+offset,.146*y*np.exp(-6*(1-t/t[-1]))*smooth((t[-1]-t)/.002),(p,p*.19))
    draw_in(a+.439,.828,.056)
    a = c['restored']
    shard(a,.91,.17,.227,1163)
    shard(a+.006,.681,.432,.109,1857)
    rush(a,.612,(.22,.832),.09,1749,443,.206)
    thump(a,.358,.09,.34,177,67)
    a = c['mini_sphere']
    for side in (-1,1):
        rush(a,1.378,(side*.91,.07),.087,153,1134,.748)
        sweep(a+.018,1.214,(side*.653,.015),.071,[126,259,488,612+side*13],.731,.38)
    volts(a+.64,.52,.017,.215,21,.055)
    thump(23.15,.318,.034,.324,343,81)
    blast(c['rupture'],.98,.98)
    spray(23.515,.525,.057,.917,44,.081,'glass')

    strike(c['red_strike'],.236,1.05,-1)
    strike(c['blue_strike'],-.321,1.124,1)
    flash(c['red_strike'],.236,.918)
    flash(c['blue_strike'],-.321,.964)
    a = c['thunder_fist']
    flash(a,-.13,1.08)
    draw_in(a-.451,.431,.094)
    volts(a-.38,.357,.458,.29,17,.069)
    strike(a,-.13,1.233,1)
    volts(a,.391,-.179,.671,22,.078)
    rush(a+.023,.741,(.23,-.817),.192,181,73,.203)
    thump(a+.051,.649,-.093,.363,129,41)

    # Giant. The mechanical wheel has paired high and low impacts for each
    # tooth, with a slower return on the final lock. The sword moves more
    # air near the camera than the brief cuts that broke the sphere.
    def wheel(at,k,pan):
        for i,t in enumerate((0,.146,.251,.333,.39,.449,.566)):
            p = pan+.132*np.cos(i)
            thump(at+t,.127,p,.247*k,471,157)
            rush(at+t,.061,p,.082*k,1165,322,.121)
            shard(at+t+.008,.174,p,.091*k,822+i*13)
            thump(at+t+.019,.084,p,.129*k,871,287)
        rush(at,.567,(pan+.28,pan-.24),.08*k,862,285,.622)
        thump(at+.588,.343,pan,.409*k,317,65)
        shard(at+.604,.487,pan,.103*k,683)

    def sword(at,side):
        rush(at-.289,.311,(side*.531,side*.899),.092,86,279,.773)
        thump(at,.486,side*.406,.483,165,57)
        rush(at,.481,(side*.897,-side*.843),.207,326,93,.413)
        rush(at+.071,.301,(side*.842,-side*.896),.133,1551,402,.233)
        sweep(at+.022,.318,(side*.842,-side*.91),.139,[1075,781,429,172,93],.381,.54)
        spray(at+.196,.244,-side*.41,.45,21,.063,'water')

    a = c['summon']
    draw_in(a,1.342,.083)
    creature(a+.172,1.505,(-.462,.038),.156,71)
    wheel(a+.344,.55,-.319)
    spray(a+.047,1.329,-.22,.711,42,.045,'stone')
    a = c['giant_lands']
    blast(a,1.,1.094)
    thump(a+.101,.649,-.214,.489,172,53)
    creature(a+.132,.868,(-.41,-.63),.131,92)
    spray(a+.038,.614,-.141,.699,36,.088,'water')
    sword(c['sword_swing'],-1)
    a = c['orb_hits']
    rush(a-.355,.375,(.87,-.26),.155,947,317,.633)
    thump(a,.481,-.28,.643,339,52)
    sweep(a,.313,(-.232,-.426),.197,[765,309,211,117],.087,.37)
    volts(a,.358,-.196,.381,24,.081)
    rush(a,.688,(-.139,-.834),.127,112,617,.257)
    creature(a+.121,.628,-.368,.127,88)
    wheel(c['adapt'],1.14,-.377)
    a = c['orb_blocked']
    rush(a-.259,.278,(.869,-.18),.149,845,303,.669)
    thump(a,.69,-.191,.61,315,58)
    rush(a,.132,-.177,.187,1483,376,.087)
    shard(a+.006,.675,-.107,.181,728)
    rush(a+.028,.544,(-.218,.931),.107,361,1124,.165)
    spray(a+.028,.384,.347,.578,33,.077,'glass')
    sword(c['sword_swipe'],1)
    a = c['sword_swipe']
    sweep(a,.193,(.918,-.73),.154,[2463,851,176],.192,.27)
    rush(a,.166,(.654,-.877),.127,1642,509,.093)
    spray(a+.042,.293,.173,.811,43,.074,'glass')
    collapse(c['tower_collapse'],1.29,.971,-1)

    a = c['crystal_beast']
    rush(a,.392,(-.819,-.142),.158,873,197,.314)
    creature(a,.798,(-.67,-.257),.225,144)
    shard(a+.015,.54,-.331,.109,864)
    spray(a,.545,-.334,.43,36,.069,'glass')
    a = c['vortex_crush']
    draw_in(a-.486,.459,.104)
    thump(a,.668,.129,.669,219,51)
    sweep(a,.337,(-.624,.197),.221,[927,371,115,77],.117,.516)
    spray(a,.432,-.084,.77,59,.092,'glass')
    for side in (-1,1):
        rush(a,.543,(side*.916,.186),.143,1342,103,.418)
    regrow(c['blue_regrow'],.398)
    a = c['blue_flash']
    strike(a,-.239,1.146,1)
    flash(a,-.239,1.094)
    a = c['combo']
    strike(a,.159,.983,-1)
    strike(a+.337,-.362,.878,1)
    strike(a+.758,.117,1.062,-1)

    # A small orb stays audible overhead, sweeping across the rising giant.
    a = c['red_fires']
    thump(a,.337,-.268,.416,259,84)
    sweep(a,.707,(-.316,.163),.164,[137,343,881,1215,768],.258,.271)
    rush(a,.538,(-.537,.591),.121,289,1341,.293)
    spray(a+.038,.529,-.131,.413,27,.052,'ember')
    a = c['giant_leap']
    thump(a,.562,-.463,.612,217,57)
    spray(a,.362,-.449,.451,31,.089,'stone')
    rush(a,.675,(-.776,.218),.171,132,572,.216)
    creature(a+.037,.598,(-.537,.017),.141,91)
    a = c['acceleration']
    draw_in(a-.219,.247,.077)
    rush(a,.647,(.881,-.658),.17,259,931,.297)
    sweep(a,.579,(.732,-.571),.134,[146,385,972,414],.407,.41)
    volts(a,.404,.137,.511,17,.054)
    strike(c['air_punch'],-.138,1.246,1)
    thump(c['air_punch']+.039,.537,-.27,.382,183,55)
    a = c['needle']
    sweep(a,.32,(-.913,.74),.151,[2323,1289,771,375],.109,.19)
    rush(a,.138,(-.817,.387),.123,2461,619,.159)
    thump(a,.293,-.47,.244,382,118)
    rush(a+.169,.893,(-.341,.734),.077,1341,586,.55)
    a = c['vortex_pull']
    draw_in(a,.754,.113)
    for side in (-1,1):
        rush(a,1.749,(side*.865,side*.065),.106,224,847,.543)
        volts(a+.132,1.457,side*.42,.346,29,.052)
    a = c['intercept']
    sweep(a,.184,(.571,-.072),.145,[1567,813,329,77],.143,.167)
    rush(a,.097,(.54,.11),.174,1936,771,.097)
    thump(a,.337,.087,.396,414,71)
    spray(a,.362,.114,.448,23,.067,'glass')
    draw_in(a+.287,.853,.079)
    a = c['collision']
    thump(a,.73,0.,.747,269,58)
    rush(a,.147,.021,.197,2123,718,.061)
    volts(a,.83,0.,.616,44,.07)
    for side in (-1,1):
        rush(a,.859,(0,side*.83),.118,193,951,.228)
    a = c['compression']
    draw_in(a,1.022,.135)
    thump(a,.461,0.,.476,167,44)
    volts(a,.819,0.,.231,29,.063)
    a = c['city_blast']
    blast(a,1.21,1.61)
    for side in (-1,1):
        rush(a+.116,1.38,(0,side*.892),.143,117,348,.237)
        spray(a+.241,.912,side*.477,.462,38,.099,'glass')
        spray(a+.393,.754,side*.517,.427,24,.115,'stone')
    collapse(a+.171,1.233,.839,1)
    collapse(a+.461,.857,.651,-1)
    rush(48.404,.921,(-.289,.207),.108,227,69,.36)

    # Keep the ringing unobtrusive. Near and far grit punctuate a muffled
    # return of the street, then a very low growl gives away red's ambush.
    a = c['ringing']
    t = sec(span(a,1.607))
    send(a,.025*np.sin(phase(2462-63*t))*smooth(t/.048)*np.exp(-2.62*t)*
         smooth((t[-1]-t)/.15),(-.069,.107))
    rush(a,1.412,(-.491,.17),.021,298,677,.233)
    spray(a+.038,1.051,.104,.862,19,.045,'stone')
    spray(a+.491,.683,-.173,.699,9,.026,'glass')
    a = c['hidden_charge']
    rush(a,.743,(-.731,-.128),.079,81,157,.608)
    creature(a+.058,.619,(-.48,-.174),.069,102)
    spray(a+.117,.413,-.361,.218,9,.019,'ember')

    # A dry, fast diagonal tear. No repeated strikes or pitched metal.
    a = c['space_cut']
    rush(a,.052,(.153,-.118),.292,2780,1171,.041)
    thump(a,.188,.008,.514,508,91)
    sweep(a,.104,(.627,-.699),.197,[2896,1024,373,176],.09,.122)
    rush(a+.003,.159,(.963,-.957),.176,1623,292,.256)
    rush(a+.059,.361,(-.62,-.24),.041,592,108,.127)
    a = c['separate']
    sweep(a,.306,.024,.162,[511,254,147,391,632],.461,.28)
    for side in (-1,1):
        rush(a,.307,(0,side*.381),.068,242,906,.507)
        thump(a+.114,.171,side*.281,.118,274,682)
        spray(a+.127,.352,side*.312,.137,10,.043,'water')
        rush(52.748,.394,(side*.231,side*.477),.054,583,183,.846)
        b = c['bounce']+(.026 if side>0 else 0.)
        thump(b,.176,side*.38,.23,257,82)
        gel(b,side*.394,.23,1.34+.11*side)
        spray(b,.182,side*.399,.191,15,.052,'water')
        thump(b+.228,.139,side*.462,.077,313,119)

    # Filtered early reflections from glass towers across a wet street.
    # The last bounce settles before the fade, leaving just the rain.
    reflected = np.zeros_like(action)
    for delay,amount,samples in ((.034,.129,7),(.061,.081,13),(.125,.049,21)):
        shift = round(delay*SR)
        for ch in (0,1):
            blurred = np.convolve(action[:,1-ch],np.ones(samples)/samples,'same')
            reflected[shift:,ch] += amount*blurred[:-shift]
    action += reflected
    weather = fader([(0,-3),(.322,2),(2.72,-1),(2.84,-8),(3.19,-5),
                     (12,-3),(12.92,-23),(22.68,-23),(23.96,-4),(27,-5),(46,-4),
                     (47.743,-22),(48.228,-13),(49.35,-21),(50.52,-6),(51.284,-4),
                     (51.44,-18),(51.71,-12),(52.11,-1),(53.59,3.3),(53.967,1.4),(54,-90)])
    dynamics = fader([(0,0),(2.81,0),(2.861,-15),(2.925,-15),(2.94,0),
                      (23.307,0),(23.408,-13),(23.479,-13),(23.49,0),
                      (47.675,0),(47.759,-21),(47.839,-21),(47.85,0),
                      (49.143,0),(49.332,-14),(49.377,0),
                      (51.32,0),(51.418,-19),(51.462,-19),(51.47,0),
                      (53.438,0),(53.663,-72),(54,-100)])
    return .612*np.tanh(1.37*(rain*weather+action*dynamics))


def read(path, samples=N):
    with wave.open(str(path),'rb') as f:
        if f.getparams()[:4] != (2,2,SR,samples):
            raise ValueError(f'{path.name} must be {samples/SR:g} s of stereo 48 kHz PCM16')
        return np.frombuffer(f.readframes(samples),'<i2').reshape(samples,2)/32768.


def score_mix(source):
    # A single equal-power overlap covers the field burnout.
    # Each passage uses only the existing stereo recording, at native speed.
    def overlap(track, offset, start, end):
        a,b = round(start*SR),round(end*SR)
        x = smooth(np.linspace(0,1,b-a))[:,None]*np.pi/2
        return np.vstack((track[:a],np.cos(x)*track[a:b]+np.sin(x)*track[a-offset:b-offset],
                          track[b-offset:]))
    source = overlap(source,SOURCE_N-len(source),clock(19.26),clock(20.18))
    bed = fader([(0,-9),(.32,1.5),(1.23,2),(2.54,.9),(2.87,-11),(3.15,-1),
                 (3.96,-2.6),(4.27,-4.1),(5.4,.9),(7,-.2),(9.44,.4),(10.42,-1),
                 (11.16,1),(12.89,-.4),(14.31,-3.5),(15.74,-3.1),(16.29,-7),
                 (16.66,-1.7),(17.849,-.3),(19.25,-3.4),(19.63,-23),(20.32,-18),
                 (21.55,-6),(22.29,2.6),(23.42,-10),(23.73,1.9),(25.85,1.7),
                 (27.33,.6),(28.74,-2.3),(30.96,-3.7),(32.14,-1.1),(33.81,-6.7),
                 (34.61,-3.4),(36.32,-1.7),(37.23,-3.9),(39.16,-1.2),(40.75,-3.3),
                 (41.827,-4.1),(42.382,3.7),(43.96,4.3),(45.83,4.2),
                 (46.754,3.5),(47.215,-1.9),(47.679,-3.2),(47.752,-26),
                 (47.84,-26),(48.042,-2.4),(48.996,-4.6),(49.337,-27),
                 (49.946,-25),(50.622,-19.4),(51.13,-17.4),(51.435,-36),
                 (51.493,-39),(51.735,-66),(52.06,-110),(54,-110)])
    bed[round(clock(52.06)*SR):] = 0
    duck = np.zeros(SOURCE_N)
    for name,t in SOURCE_CUES.items():
        if not t or t>=49.35:
            continue
        depth = 3.3 if name.startswith('dash') else 2.5
        if name in ('double_cannon','tower_hit','ground','blue_flash','ambush','field_shatter','rupture','thunder_fist','giant_lands','collision','city_blast'):
            depth = 4.1
        i = round((clock(t)-.094)*SR)
        x = sec(.322)-.094
        dip = .5+.5*np.cos(np.pi*x/np.where(x<0,.094,.228))
        duck[i:i+len(x)] = np.maximum(duck[i:i+len(x)],depth*dip)
    f = np.fft.rfftfreq(SOURCE_N,1/SR)
    presence = (1-1/(1+(f/299)**4))/(1+(f/4310)**4)
    source_fft = np.fft.rfft(source,axis=0)
    middle = np.fft.irfft(source_fft*presence[:,None],axis=0,n=SOURCE_N)
    return bed*((source-middle)*10**(-.39*duck[:,None]/20)
                +middle*10**((-.79-duck[:,None])/20))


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


def audit_cues(mix,fx,score):
    result = []
    for event,t in CUES.items():
        start = round(t*SR)
        stop = start+round(.1*SR)
        y = mix[start:stop]
        before = rms(mix[start-round(.075*SR):start]) if start else None
        peak_at = int(np.argmax(np.max(np.abs(y),axis=1)))+start
        result.append(dict(event=event,sec=t,nearest_frame=round(t*FPS),
                           sample=start,pre_75ms_rms_dbfs=before,
                           first_100ms_rms_dbfs=rms(y),peak_dbfs=db(np.max(abs(y))),
                           peak_at_s=round(peak_at/SR,6),effects_rms_dbfs=rms(fx[start:stop]),
                           score_rms_dbfs=rms(score[start:stop])))
    return result


def main():
    source = ROOT/'score.wav'
    target = ROOT/'mix.wav'
    original = read(source,30*SR)
    music = score_mix(original)
    effects = stage()
    combined = music+effects
    # Fade only the edges. All interior dynamics share a linked master gain.
    combined[:2400] *= smooth(sec(.05)/.05)[:,None]
    combined[-2400:] *= smooth(sec(.05)[::-1]/.05)[:,None]
    gain_db = min(-20.35-rms(combined),-2.35-peak4(combined))
    # Crossfade the missed 60 ms of attack into the first 80 ms of the cut.
    # Keep the score in place under that short pickup.
    onset = round(SOURCE_CUES['double_cannon']*SR)
    attack = effects[onset:onset+ATTACK].copy()
    effects,music,combined = effects[TRIM:],music[TRIM:],combined[TRIM:]
    u = np.arange(ATTACK)[:,None]/(ATTACK-1)
    blend = smooth((u-.314)/.686)
    effects[:ATTACK] = attack*(1-blend)+effects[:ATTACK]*blend
    combined[:ATTACK] = (effects[:ATTACK]+music[:ATTACK])*smooth(u/.019)
    mix = combined*10**(gain_db/20)
    assert np.isfinite(mix).all() and np.max(abs(mix))<.79
    with wave.open(str(target),'wb') as f:
        f.setparams((2,2,SR,N,'NONE','not compressed'))
        f.writeframes(np.rint(mix*32767).astype('<i2').tobytes())
    y = read(target)
    peak = peak4(y)
    clips = int(np.count_nonzero(abs(y)>=32767/32768))
    assert not clips and peak < -2.25 and not y[[0,-1]].any()
    assert np.max(abs(y-mix))<5e-5 and not np.array_equal(y[:,0],y[:,1])
    report = dict(sample_rate=SR,frames=len(y),channels=2,bits=16,duration_s=len(y)/SR,
                  trim_samples=TRIM,attack_crossfade_samples=ATTACK,
                  fps=FPS,seed=SEED,clipped_samples=clips,master_4x_peak_dbfs=peak,
                  gain_db=round(gain_db,3),levels=dict(score_source=levels(original),
                  score_after_eq=levels(music),effects=levels(effects),master=levels(y)),
                  sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (source,target)},
                  cues=audit_cues(y,effects,music))
    (ROOT/'qa').mkdir(exist_ok=True)
    (ROOT/'qa/audio.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(f'{target.name}: {len(y)/SR:.3f}s, stereo PCM16 at {SR} Hz, {len(CUES)} cues')
    print(f'RMS {rms(y):.3f} dBFS, 4x peak {peak:.3f} dBFS, {clips} clipped samples')


if __name__=='__main__':
    main()
