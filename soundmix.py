"""Rain duel. Run python -B soundmix.py to rebuild mix.wav and qa/audio.json.

The only input is the existing stereo score. All weather, creature, physical
and magical effects are generated here on a 48 kHz sample clock.
"""
import hashlib
import json
from pathlib import Path
import wave

import numpy as np


ROOT = Path(__file__).resolve().parent
SR, FPS = 48000, 60
N = SR*45
TAU = 2*np.pi
SEED = 895360

# Presentation seconds. A cue is tied to the beginning of its sound, not to
# the peak that follows a fraction later in a pressure wave or takeoff.
CUES = {
    'rain':0., 'rail_launch':1.70, 'shield':2.75, 'glass':3.36,
    'dash_1':4.35, 'dash_2':4.96, 'dash_3':5.60, 'dash_4':6.32, 'dash_5':6.94,
    'ground':7.42, 'arc_counter':8.32, 'cosmic_pull':9.17, 'cosmos':10.67,
    'shrine_rise':12., 'shrine_lands':13.33, 'sphere_slashes':14.,
    'field_shatter':16.08, 'burnout':16.35, 'reverse_ticks':17.4,
    'restored':18.70, 'mini_sphere':19.05, 'rupture':20.49,
    'red_strike':21.55, 'blue_strike':22.41, 'thunder_fist':23.22,
    'summon':24.07, 'giant_lands':25.53, 'sword_swing':26.74,
    'orb_hits':27.55, 'adapt':28.58, 'orb_blocked':29.55,
    'sword_swipe':30.61, 'blue_pull':31.31, 'giant_hit':32.41,
    'orb_arc':33., 'red_fires':34.09, 'intercept':35.65, 'collision':36.92,
    'compression':37.73, 'city_blast':38.85,
    'ringing':40.35, 'hidden_charge':41.64, 'space_cut':42.47,
    'separate':43.21, 'bounce':44.14,
}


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
    level = np.zeros(N)
    for (a,x),(b,y) in zip(points,points[1:]):
        i,j = round(a*SR),round(b*SR)
        level[i:j] = x+(y-x)*smooth(np.arange(j-i)/(j-i))
    return 10**(level[:,None]/20)


def stage():
    rng = np.random.default_rng(SEED)
    uniform = rng.uniform
    rain = np.zeros((N,2))
    action = np.zeros_like(rain)
    bus = rain
    c = CUES

    def send(at,y,pan):
        start = round(at*SR)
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
        t = sec(.459)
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

    # Asphalt hiss, rain on signs, puddles under the camera. A separate bed
    # lets the street become audible again after the spatial cut.
    for side in (-1,1):
        for j in range(14):
            x = 2*j
            n = min(3.96,30-x)
            rush(x,n,side*.839,.018,1865,1169,.491)
            rush(x,n,side*.442,.012,413,242,.517)
        rush(0,.983,side*.711,.023,1017,2284,.15)
        rush(28.414,1.585,side*.874,.016,568,1691,.66)
    for _ in range(385):
        at,p = uniform(.016,29.908),uniform(-.943,.944)
        rush(at,uniform(.014,.084),p,uniform(.006,.032),uniform(1150,3838),854,.127)
    for _ in range(86):
        f = uniform(513,1589)
        thump(uniform(.01,29.839),.113,uniform(-.917,.917),uniform(.011,.041),f,f*1.63)
    # Overlap the existing rain bed while the fields silence the city. The
    # opening and final street scenes retain their original droplet timing.
    def extend(x, start, end):
        a,b = round(start*SR),round(end*SR)
        phi = smooth(np.linspace(0,1,b-a))[:,None]*(np.pi/2)
        return np.vstack((x[:a],np.cos(phi)*x[a:b]+np.sin(phi)*x[a-15*SR:b-15*SR],
                          x[b-15*SR:30*SR]))
    rain = extend(rain,15.5,18.9)
    bus = action

    # Lightning crawls along the rail, then the beam crosses right to left.
    rush(.009,1.41,(-.64,.07),.064,88,322,.217)
    volts(.106,1.356,.419,.376,31,.068)
    draw_in(.303,1.331,.095)
    sweep(.717,.932,(.818,.33),.095,[174,304,778,1246],.819,.53)
    a = c['rail_launch']
    thump(a,.56,.421,.659,233,49)
    rush(a,.141,.312,.224,2162,629,.056)
    sweep(a,.482,(.599,-.482),.184,[1511,947,374,182],.103,.42)
    rush(a,1.061,(.83,-.76),.17,244,831,.191)
    rush(a+.119,.949,(.77,-.661),.108,1679,315,.72)
    volts(a,.916,.022,.89,25,.059)
    a = c['shield']
    thump(a,.681,-.247,.719,274,63)
    rush(a,.173,-.323,.192,1182,413,.053)
    for side in (-1,1):
        shard(a+.005,.553,-.224+.176*side,.147,933+side*63)
        rush(a+.018,.524,(-.24,side*.866),.125,156,544,.244)
    for at,p in ((3.061,-.286),(3.208,-.545),(3.305,.121)):
        rush(at,.051,p,.089,2531,731,.095)
    a = c['glass']
    thump(a,.291,-.195,.381,339,83)
    rush(a,.239,(-.41,.446),.154,1326,2347,.117)
    spray(a,.579,-.122,.83,82,.099,'glass')
    spray(a+.09,.467,-.012,.62,34,.052,'water')

    # Accelerating punches leave short spray fans and distinct return paths.
    for j,(p,k,side) in enumerate(((-.24,.89,1),(.273,.99,-1),(-.42,1.06,1),
                                   (.19,1.04,-1),(-.18,1.15,1)),1):
        strike(c[f'dash_{j}'],p,k,side)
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
    a = c['cosmos']
    thump(a,.95,.12,.531,153,41)
    for side in (-1,1):
        rush(a,2.65,(.15,side*.92),.091,114,411,.152)
        spray(a,.9,side*.44,.5,13,.041,'glass')
    a = c['shrine_rise']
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

    # A rush of shards forms in reverse. Use increasingly close intervals
    # and moving sources so each small suction can be located in space.
    a = c['reverse_ticks']
    for offset in (0,.319,.534,.699,.845,.96,1.054,1.114,1.176,1.22):
        p = uniform(-.87,.87)
        f = uniform(799,1836)
        t = sec(.104)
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
    thump(20.15,.318,.034,.324,343,81)
    blast(c['rupture'],.98,.98)
    spray(20.515,.525,.057,.917,44,.081,'glass')

    strike(c['red_strike'],.236,1.05,-1)
    strike(c['blue_strike'],-.321,1.124,1)
    a = c['thunder_fist']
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
    a = c['blue_pull']
    draw_in(a,1.017,.104)
    rush(a,.575,(.617,.139),.143,182,722,.249)
    volts(a+.266,.681,.219,.417,24,.061)
    blast(c['giant_hit'],.857,.822)
    spray(c['giant_hit'],.402,.035,.643,31,.076,'stone')

    # Two orbs follow opposite arcs. A narrow bolt cuts through the rotating
    # air, then the two paths collapse at centre before the city-wide wave.
    a,b = c['orb_arc'],c['collision']
    for side in (-1,1):
        t = sec(b-a)
        u = t/t[-1]
        p = side*(.766-.28*smooth(u))*np.cos(TAU*(.11+u*1.318))
        strain = np.sin(phase(126+side*41+u**2*277+texture(t,62)*4))
        y = .066*texture(t,211+side*65)+.077*strain+.039*texture(t,884)
        send(a,y*smooth(u/.138)*smooth((1-u)/.113),p)
        volts(a+.224,3.37,side*.506,.352,37,.056)
        rush(b-.418,.416,(side*.716,0),.157,1514,194,.716)
    a = c['red_fires']
    thump(a,.519,-.368,.584,245,56)
    rush(a,.857,(-.716,.533),.164,254,881,.229)
    spray(a+.046,.741,-.11,.641,44,.048,'ember')
    a = c['intercept']
    sweep(a-.163,.204,(.93,-.811),.148,[1197,1914,716,321],.604,.18)
    rush(a,.099,(-.38,.62),.182,2308,682,.105)
    shard(a,.378,-.063,.141,1347)
    thump(a,.325,-.067,.462,382,78)
    spray(a,.358,-.102,.811,23,.078,'glass')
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
    rush(39.404,.921,(-.289,.207),.108,227,69,.36)

    # Keep the ringing unobtrusive. Near and far grit punctuate a muffled
    # return of the street, then a very low growl gives away red's ambush.
    a = c['ringing']
    t = sec(1.607)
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
        rush(43.748,.394,(side*.231,side*.477),.054,583,183,.846)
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
    weather = fader([(0,-3),(.322,2),(1.45,-1),(1.7,-5),(9,-3),(9.92,-23),
                     (19.68,-23),(20.96,-4),(24,-5),(37,-4),(38.743,-22),
                     (39.228,-13),(40.35,-21),(41.52,-6),(42.284,-4),(42.44,-18),
                     (42.71,-12),(43.11,-1),(44.59,3.3),(44.967,1.4),(45,-90)])
    dynamics = fader([(0,0),(1.58,0),(1.633,-14),(1.684,-14),(1.7,0),
                      (20.307,0),(20.408,-13),(20.479,-13),(20.49,0),
                      (38.675,0),(38.759,-21),(38.839,-21),(38.85,0),
                      (40.143,0),(40.332,-14),(40.377,0),
                      (42.32,0),(42.418,-19),(42.462,-19),(42.47,0),
                      (44.438,0),(44.663,-72),(45,-100)])
    return .612*np.tanh(1.37*(rain*weather+action*dynamics))


def read(path, samples=N):
    with wave.open(str(path),'rb') as f:
        if f.getparams()[:4] != (2,2,SR,samples):
            raise ValueError(f'{path.name} must be {samples/SR:g} s of stereo 48 kHz PCM16')
        return np.frombuffer(f.readframes(samples),'<i2').reshape(samples,2)/32768.


def score_mix(source):
    # Crossfade two unmodified passages of the existing 30 s recording at
    # the burnout. No pitch change or time stretching in the long version.
    a,b = round(16.39*SR),round(17.27*SR)
    x = smooth(np.linspace(0,1,b-a))[:,None]*np.pi/2
    source = np.vstack((source[:a],np.cos(x)*source[a:b]+np.sin(x)*source[a-15*SR:b-15*SR],
                        source[b-15*SR:]))
    bed = fader([(0,-9),(.32,1.5),(1.53,2),(1.674,-8),(1.876,.5),
                 (2.41,.4),(3.08,-2),(4.084,-.4),(5.4,.9),(7,-.2),
                 (7.42,-1),(8.16,1),(9.89,-.4),(11.31,-3.5),(12.74,-3.1),
                 (13.29,-7),(13.66,-1.7),(14.849,-.3),(16.25,-3.4),
                 (16.63,-23),(17.32,-18),(18.55,-6),(19.29,2.6),
                 (20.42,-10),(20.73,1.9),(22.85,1.7),(24.33,.6),
                 (25.74,-2.3),(27.96,-3.7),(29.14,-1.1),(31.75,-3.3),
                 (32.827,-4.1),(33.382,3.7),(34.96,4.3),(36.83,4.2),
                 (37.754,3.5),(38.215,-1.9),(38.679,-3.2),(38.752,-26),
                 (38.84,-26),(39.042,-2.4),(39.996,-4.6),(40.337,-27),
                 (40.946,-25),(41.622,-19.4),(42.13,-17.4),(42.435,-36),
                 (42.493,-39),(42.735,-66),(43.06,-110),(45,-110)])
    bed[round(43.06*SR):] = 0
    duck = np.zeros(N)
    for name,t in CUES.items():
        if not t or t>=40.35:
            continue
        depth = 3.3 if name.startswith('dash') else 2.5
        if name in ('shield','ground','field_shatter','rupture','thunder_fist','giant_lands','collision','city_blast'):
            depth = 4.1
        i = round((t-.094)*SR)
        x = sec(.322)-.094
        dip = .5+.5*np.cos(np.pi*x/np.where(x<0,.094,.228))
        duck[i:i+len(x)] = np.maximum(duck[i:i+len(x)],depth*dip)
    f = np.fft.rfftfreq(N,1/SR)
    presence = (1-1/(1+(f/299)**4))/(1+(f/4310)**4)
    source_fft = np.fft.rfft(source,axis=0)
    middle = np.fft.irfft(source_fft*presence[:,None],axis=0,n=N)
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
