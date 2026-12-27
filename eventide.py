"""Eventide / 引界. Self-contained direction layer over the Axiom renderer.
Master clock = 40 s at 60 fps, +Y up. Each frame can be rendered independently.
"""
import axiom as a
from pace import to40, to51
from math import sin,cos,pi,sqrt,exp
from pathlib import Path
import argparse, subprocess, json
from PIL import Image
import numpy as np
import imageio_ffmpeg
import slime as s
import night as n
import breach, ascent, keylight
from night import (aim, phase, bell, seed, impact, light, trail, beam, splinters,
                   V, O, L, R, UP, F, I, X, Y, Z, unit, fit, blend, smooth, window,
                   line, arc, bolt, ring, seal, EMBER, AQUA, ICE, SUN, MAGENTA, BOLT, PEARL)
QA=n.QA
S=s.S
VIOLET='a147ff'
GOLD='ffc15a'
INDIGO='201738'

from axiom import draw_general, wheel
ORIG_CAST=a.cast
LIFT=3.
HITS=[(7.35,1),(7.96,0),(8.60,1),(9.32,0),(9.94,1),(20.29,1),
      (24.55,0),(25.41,0),(26.22,1),(37.17,1),(38.01,1),(42.13,1)]
CUTS=[(53,.073,.378,.068),(96,.062,-.275,.021),(141,.052,.318,-.082),
      (177,.071,.77,-.034),(205,.029,.82,-.021),(222,.033,-.482,-.034),(250,.046,.26,.034),
      (308,.084,-.479,-.432),(364,.088,.29,-.299)]
CUTS.extend((k+180,b,x,y) for k,b,x,y in a.CUTS if 238<=k<=550)
CUTS.extend([(760,.035,.352,-.03),(787,.063,-.24,.13),(898,.088,.185,-.06),
             (958,.074,.041,.241),(1043,.055,-.113,.144),(1108,.051,-.323,.029),
             (1162,.051,.232,-.163),(1191,.065,-.322,.095),(1242,.082,.274,.024),
             (1296,.059,.166,.122),(1323,.081,.513,-.18)])
CUTS.extend((k+180,r,x,y) for k,r,x,y in a.CUTS if 1260<=k<=1804)
CUTS.extend([(2024,.039,-.861,.081),(2061,.069,.114,.135),(2124,.067,.08,.39),
             (2166,.048,.418,-.108),(2205,.055,-.61,.147),(2252,.048,.379,.124),
             (2305,.067,.033,-.228),(2373,.071,.661,.134),(2421,.052,.077,.117),
             (2479,.056,.118,.342),(2546,.065,-.21,.24),(2614,.071,-.14,.201),
             (2656,.064,.148,-.233),(2698,.063,-.231,.158)])
CUTS.extend((k+540,r,x,y) for k,r,x,y in a.CUTS if k>=2217)
# Keep the simulation clock for inertia and shared poses. Skip the wind-up.
HEAD=3.
SOURCE_CUTS=[(k-180,span,x,y) for k,span,x,y in CUTS if k>180]
# Keep the true fractional cut boundary for the camera. Thumbnail and QA
# indexes use the nearest display frame.
CAMERAS=tuple((to40(k/60.),(to40(k/60.+span)-to40(k/60.-span))*.5,x,y)
              for k,span,x,y in SOURCE_CUTS)
CUTS=[(round(t*60),span,x,y) for t,span,x,y in CAMERAS]+[(2322,0.,0.,0.)]
KICKS=[(2.51,.043),(2.94,.118),(3.85,.263),(4.25,.103),(5.33,.051),(10.42,.197),
       (13.12,.117),(17.05,.039),(17.91,.087),(18.72,.064),(19.08,.182),(23.49,.183),
       (28.53,.11),(29.74,.089),(30.55,.08),(31.58,.043),(32.55,.088),(33.61,.14),
       (34.01,.083),(35.49,.14),(39.32,.072),(43.12,.047),(44.73,.035),
       (45.92,.138),(47.85,.297),(51.47,.05),(53.14,.052)]
KICKS+=[(h,.172 if h in (20.29,26.22,42.13) else .104) for h,_ in HITS]
def stock(x):
    if x<7.:return x*4./7.
    if x<34.:return x-3.
    if x<46.:return (x-34.)*.5+31.
    return x-9.
def master(y):
    return round(y*1.75 if y<4. else y+3. if y<31. else (y-31.)*2.+34. if y<37. else y+9.,9)

def install():
    import ruins
    a.install()
    import seals
    seals.install()
    a.cast=n.cast=cast
    s.grove=ruins.city
    s.animate=lambda seconds:scene(master(seconds))
    s.story_time=s.output_time=lambda t:stock(to51(t)+HEAD)
    s.CUTS=CAMERAS
    # A colder horizon, brighter against a dark shell for the rim-lit takeover.
    f=s.FRAG.replace('float fog=1.-exp(-.00333*pow(max(d-5.,0.),2.));',
        'float fog=1.-exp(-(t<4.? .00056:.00282)*pow(max(d-5.,0.),2.));')
    f=f.replace('if(k==62)fog*=.21;',r"""
        if(k==114){
            float d=abs(dot(n,v));
            float rim=pow(1.-d,4.);
            float shards=fb(q.xy*4.+q.z*.75+.052*t);
            if(d>.268 && shards<.766)discard;
            h=C*(rim*1.79+.13)+pow(max(0.,shards-.713),2.)*9.;
            fog=.0;
        }
        if(k==115){
            float w=abs(sin(q.y*3.18+q.x*3.06+.426*t));
            h=C*(.245+w*.32)+pow(f,4.)*vec3(.102,.028,.048);
        }
        if(k==116){
            h=vec3(.003,.001,.009)+vec3(.728,.004,.018)*pow(f,6.);
            fog=0.;
        }
        if(k==62)fog*=.21;""")
    # The reflected violet projectile expands over each pupil in the reaction cut.
    key='lens+=white*disc(e-vec2(-.254*side,.351),.229);'
    assert key in f
    f=f.replace(key,r"""
        if(who==0 && t>1.88 && t<2.21){
            float arrive=smoothstep(1.932,2.155,t);
            vec2 v=e-vec2((-0.325+arrive*.275)*side,.05-.152*arrive);
            v.x*=1.12;
            float d=length(v), R=.091+arrive*arrive*.76;
            float orbit=length(vec2(v.x+.39*v.y,v.y*1.782));
            float glow=.21+.74*arrive;
            vec3 disk=vec3(.42,.054,.89)*disc(v,R)
                +vec3(1.13,.467,1.52)*exp(-19.7*abs(d-R))
                +vec3(.88,.351,1.61)*exp(-24.1*abs(orbit-1.53*R));
            lens=mix(lens,lens*vec3(.49,.264,.83)+disk,glow);
        }
        """+key)
    s.FRAG=f.replace('k==111||k==112)discard','k==111||k==112||k==114)discard')
    import afterglow
    afterglow.install()
    s.POST=s.POST.replace('pulse(2.752,9.)+pulse(16.08,8.)','pulse(1.68,12.)+pulse(2.20,13.)+pulse(16.08,8.)')
    fx=' + '.join('pulse(%.6f,%.3f)'%(stock(h),24. if h<34 else 46.) for h,_ in HITS)
    s.POST=s.POST.replace('    if(handoff!=0){',r"""
    float contact=clamp(IMPULSES,0.,1.);
    float wide=exp(-abs(play-1.675)*16.)+exp(-abs(play-10.12)*9.)+.7*exp(-abs(play-36.517)*4.);
    if(contact>.007){
        vec3 echo=textureLod(img,uv-.021*xy*contact,0.).rgb;
        c*=1.-.459*contact;
        c+=vec3(.341,.024,.036)*max(0.,echo.r-.141)*contact;
        c+=.097*contact*smoothstep(.5,.89,r)*vec3(.94,.04,.108);
    }
    c*=1.-.194*wide*smoothstep(.22,.86,r);
    if(handoff!=0){""".replace('IMPULSES',fx))
    s.POST=s.POST.replace('1393.&&flashFrame<=1399.', '1393.&&flashFrame<=1395.')
    s.POST=s.POST.replace('2329.&&flashFrame<=2334.', '2329.&&flashFrame<=2331.')
    keylight.install()

def arm_scale(t,j):
    hit,back=(4.25,6.694) if not j else (33.639,36.383)
    if t<hit:return 1.
    return smooth(back-.494,back,t)

def cast(g,t,j,p,**kw):
    body=ORIG_CAST(g,t,j,p,**kw)
    # Joint-space arm cut and regrowth. Keep the opposite paw alive.
    scale=arm_scale(g.real,j)
    if scale<.9999:
        for name in ('drop','gem'):
            buf=g.parts[name]
            idx=-2 if j else -1
            val=list(buf[idx])
            if scale>.004:
                val[:9]=[x*scale for x in val[:9]]
                buf[idx]=tuple(val)
            else:buf.pop(idx)
            if name=='drop':
                at=V(*val[9:12])
        for k in range(9):
            angle=k*2.4+g.real*7.
            q=at+V(.163*cos(angle),.18*sin(angle),.096*cos(angle*3.))
            g.spark(q,.024+.047*scale,ICE if j else SUN,.287+.53*scale,1)
        if scale>.01:ring(g,at,.227*(1.-scale),ICE if j else SUN,Y(.787),108)
    return body

def black(g,t,when,p,power=1.):
    dt=t-when
    if not -.126<dt<.272:return
    # Red leader, delayed branching ink, then the pressure ring overtakes it.
    pre=window(dt,-.127,-.03,.028,.173)
    span=window(dt,-.053,.015,.079,.27)
    if span<.002:return
    g.geom('orb',p,.199*power*span,'0d0005',116)
    for i in range(8):
        a0=i*pi/4+.19*sin(i*5.11+when)
        d=V(cos(a0),sin(a0),.346*sin(i*3.793))
        ort=V(-d[1],d[0],0)
        prev=p
        for j in range(1,8):
            u=j/7.
            bend=sin(j*4.34+i*3.23+when+dt*16.)*.177
            q=p+(d*(1.214+.881*abs(cos(i*5.1+when)))*u+ort*bend)*span*power
            w=(1.12-u)*power*span
            line(g,prev,q,.084*w,'ff082d',113,'log')
            line(g,prev+F*.058*w,q+F*.058*w,.051*w,'0a010b',116,'log')
            if j==3 or j==5:
                end=q+(d*.271+ort*.476*sin(4.65*i+j))*span
                line(g,q,end,w*.069,'e00028',113,'log')
                line(g,end,end+(d*.337-ort*.16)*span,.026*w,'ff4d62',113,'log')
            if j%2:g.spark(q,.132*w,'ff112e',.611*pre)
            prev=q
    if dt>0.:
        ring(g,p,(.353+10.547*dt)*power,'f62445',X(1.057)@Y(.44),108)

def flow(g,t,origin,color,radius,*,inward=True,weight=1.,count=54):
    if weight<.003:return
    for k in range(count):
        a0=k*2.39996
        phase0=(k*.673+t*(.837+.344*(k%2)))%1.
        slope=(1.-phase0)**1.45 if inward else phase0**1.39
        th=a0+(.527 if inward else -.13)*slope
        d=V(cos(th),sin(th),.713*cos(3.83*a0))
        q=origin+d*radius*(.104+.913*slope)
        length=(.121+.062*slope)*radius*weight
        if k%5==0:
            size=(.014+.031*(k%7)/6)*weight*radius
            g.geom('block',q,V(.756,.431,1.)*size,'4a3b60',109,Z(t*4.1+k)@X(k-t*2.))
        else:
            line(g,q,q+d*length,.0093*radius*weight,color,108)
        g.spark(q,.052*weight,color,.697,3,th,2.214)


def tower(g,t,side):
    # Rooftop parapets, AC compressor fins, aerials, red aircraft warning lamps.
    # The right slab fails from its inside edge and keeps rotating under gravity.
    fall=smooth(3.883,6.02,t) if side>0 else 0.
    for i in range(7):
        j=6-i if side>0 else i
        x=side*(15.16+(i-3)*.948)
        f=fall*(1.481-.107*i)
        root=s.Rig(g,V(x+side*f*1.23,14.51-8.184*f,-.292+f*(.813*sin(i))),
                   X(f*.807)@Z(f*.675*(1.49-.17*i)))
        root.add((0,-.199,0),(.466,.182,3.612),'24264a',1,m='block')
        root.add((0,-.076,0),(.456,.073,3.58),'414864',109,m='block')
        root.add((0,-.357,3.607),(.473,.043,.046),'f26d42' if side>0 else '69f3fa',108,m='block')
        root.add((0,-1.086,0),(.463,.716,3.546),'161936',109,m='block')
        for h in range(3):
            root.add((0,-.582-.386*h,3.559),(.397,.124,.018),'397ccc' if (i+h)%3 else 'ff6583',108,m='block')
        root.add((0,.411,-3.249),(.018,.438,.018),'4e6795',1,m='block')
        root.add((0,.845,-3.249),(.495,.018,.018),'9eaff6',3,m='block')
        if i>=5:
            root.add((0,.177,-2.265),(.422,.176,.363),'b0bcdd',3,m='block')
            for k in range(4):
                root.add((0,.067+.064*k,-1.895),(.349,.017,.014),'201c3b',1,m='block')
            if i==6:
                root.add((0,1.612,-2.853),(.039,1.61,.039),'9aa7c3',3,m='log')
                root.add((0,3.217,-2.853),.098,'ff1736',108,m='bead')
                g.spark(root.world((0,3.217,-2.853)),.381,EMBER,.56+.342*sin(7.*t))
    height=12.732-4.6*fall
    g.geom('block',V(side*15.19,.5*height,-.261),V(3.206,height*.5,3.676),'171637',1)
    for i in range(9):
        y=(i+.39)*height/9.
        for j in range(6):
            p=V(side*15.19+(j-2.5)*1.046,y,3.443)
            col=('80569c','365bab','ff8c59','83638e')[(i*3+j*7+(i+j)%3)%4]
            g.geom('block',p,V(.477,.031*height,.031),col,108 if (i+j)%5 else 109)
            g.geom('block',V(side*11.95,y,(j-2.5)*1.138),V(.026,.031*height,.489),col,108)
    if side>0 and t>3.86:
        splinters(g,t,3.89,V(14.51,14.632,.247),2.016,'cc99ff',105,1.578)
        for i in range(97):
            dt=t-3.85-.36*(i*.671%1.)
            if dt<=0:continue
            r=i*2.399
            p=V(14.52+1.798*cos(r),14.975,.271)+V(4.31+3.513*sin(i*5.81),1.798+6.733*sin(i*6.167),3.875*cos(r))*dt-UP*(6.767*dt*dt)
            if p[1]<.201:continue
            g.geom('block',p,V(.215,.091,.446)*(.387+.75*(i*.45%1.)),'55506a',109,Y(3*dt+i)@X(.481*i+dt*4.879))

def missing(g,t,when,p,d,col):
    dt=t-when
    if dt<0 or dt>1.12:return
    v=p+d*dt-UP*(5.216*dt*dt)
    if v[1]<=.05:return
    g.geom('drop',v,V(.193,.32,.193),col,44,Z(-3.55*dt-.147))
    ring(g,v,.189,GOLD,X(1.291)@Y(.127))
    for i in range(21):
        ang=i*2.4
        q=v+V(sin(ang),cos(ang),.26*sin(i*7.1))*(.134+.966*dt)-d*dt*(i%5)*.029
        g.geom('bead',q,(.031+.038*(.319*i%1.))*(1.-.69*dt),col,44)
    if dt<.299:g.spark(p,.521,PEARL,1.-dt/.3,1)

def highrise(g,t):
    tower(g,t,-1);tower(g,t,1)
    fire=smooth(2.883,3.184,t)
    blast=window(t,2.83,3.061,3.94,4.331)
    hit=bell(t,3.962,.145)
    fall=smooth(5.012,6.82,t)
    jump=smooth(5.641,6.811,t)
    charge=window(t,.83,1.654,2.533,2.713)
    guard=window(t,3.361,3.817,4.19,4.456)
    red=blend(V(14.184+.813*hit,15.382+.128*sin(6.*t)-.381*hit,.112),V(5.23,1.37,-.096),fall)
    blue=blend(V(-14.396-.454*fire,15.385+.083*sin(t*4.)+.294*charge,.041),V(-4.947,1.144,.086),jump)
    red[1]+=1.919*sin(pi*fall)
    blue[1]+=1.713*sin(pi*jump)
    cast(g,t,1,blue,yaw=.696-.459*charge,roll=-.138*charge+.113*fire,
         shut=bell(t,1.306,.09),look=.586-.372*bell(t,2.811,.181),mouth=.092+.438*blast,
         stretch=1.-.142*charge+.162*fire,flap=charge,hands=.373+.86*charge+.571*blast)
    cast(g,t,0,red,yaw=-.576+.303*guard,roll=-.22*hit+.362*sin(pi*fall),
         stretch=1.-.247*hit+.117*fall,hands=.237+guard,up=.121*guard,flap=guard,
         look=.868-.611*guard,mouth=.12+.457*guard+.152*fall,smile=.874-.857*guard,
         shut=.512*hit,anger=.943-.533*guard)
    if t<2.95:
        jitter=sin(t*6.5)*.117
        core=V(-13.376,15.897,.766)
        f=smooth(1.915,2.562,t)
        b=blend(V(-15.976,16.019,.493),core,f)
        r=blend(V(-12.57,15.917,.23),core,f)
        w=window(t,.903,1.415,2.514,2.662)
        w2=window(t,1.551,1.973,2.512,2.662)
        if w>.01:
            seed(g,t,b,.559*w,AQUA,t)
            flow(g,t,b,AQUA,1.942,weight=w)
        if w2>.01:
            seed(g,t,r,.238*w2,EMBER,-t)
            flow(g,t,r,EMBER,1.325,inward=False,weight=w2,count=32)
        power=window(t,2.419,2.592,2.941,3.196)
        if power>.02:
            seed(g,t,core,(.882+jitter)*power,'ab2cff',t)
            light(g,core,power*1.12,True)
            for i in range(2):
                for j in range(8):
                    h=j*.785+i*.283+sin(t*3.04)
                    q=core+V(.832*i,2.176*cos(h),2.176*sin(h))
                    bolt(g,t,core,q,MAGENTA,.013,.094,j)
    launch=V(-13.51,15.776,.521)
    front=blend(launch,V(14.079,15.543,.016),phase(t,2.936,3.846)**1.34)+R*.516*(1.-phase(t,3.,3.846))
    if 2.479<t<3.87:
        for i in range(2):
            f=window(t,2.49+i*.121,2.665+i*.117,3.391,3.868)
            seal(g,t+i,launch+R*(1.004+2.37*i),(1.815+.846*i)*f,False,Y(1.314),12)
            ring(g,launch+R*(1.004+2.37*i),(1.939+.891*i)*f,MAGENTA,Y(1.314),108)
    if blast>.006:
        beam(g,t,launch,front,VIOLET,blast*1.807)
        seed(g,t,front,blast*(1.269+.3*sin(13.*t)),MAGENTA)
        for i in range(44):
            k=(t*1.831+i*.631)%1.
            r=2.839*blast
            q=blend(launch,front,k)+V(.0,r*cos(i*2.4),r*sin(i*2.4))
            line(g,q,q+R*(.518+1.68*k),.013,ICE if i%3 else MAGENTA,108)
        light(g,front,1.079*blast,True)
        if t>3.81:
            impact(g,t,3.85,V(13.823,15.392,.18),VIOLET,2.582)
            g.flash=.431*hit
    if guard>.039:
        seal(g,t,red+V(-.721,.091,.286),guard*1.246,True,Y(-1.132),9)
    missing(g,t,4.25,V(14.55,15.496,.574),V(3.981,2.973,.423),'ff436e')
    if t>4.25:splinters(g,t,4.25,V(14.43,15.407,.398),.812,MAGENTA,38,.639)
    if t>4.46:keylight.collapse(g,t)
    if 5.25<t<6.837:
        trail(g,t,red,V(-.63,-1.,0.),EMBER,1.27,.737)
        if t>5.798:trail(g,t,blue,V(.711,-1.,0.),AQUA,1.216,.764)
    if t<53/60:
        f=phase(t,0.,.9)
        return aim(V(-.214,13.32+f,.0),V(-6.842+7.415*f,9.918-3.32*f,27.879-2.763*f),43.44,.061-.093*f)
    if t<1.6:return aim(blue+V(-.351,.172,.0),V(.013,.474,5.216-.851*smooth(.88,1.6,t)),39.72,-.127)
    if t<2.35:return aim(blue+V(.566,.164,.19),V(1.203,-.296,5.651-.921*smooth(1.59,2.35,t)),37.4,.054)
    if t<2.95:return aim(blue+V(1.457,.233,.231),V(-2.93,.546,6.686),39.34,-.116)
    if t<205/60:
        return keylight.fire(g,t,blue,front,launch)
    if t<3.7:
        catch=smooth(3.394,3.754,t)
        return aim(red+V(-.244,.047,.598),V(-.775+.425*catch,.133-.148*catch,2.037-.56*catch),33.8,.103-.208*catch)
    if t<250/60:
        return keylight.rooftop(g,t,red,front)
    if t<308/60:
        f=smooth(4.166,5.136,t)
        return aim(red+V(.494+.472*f,.093,0),V(1.83-.952*f,.745,4.089+2.218*f),37.8,-.182+.161*f)
    if t<364/60:
        u=smooth(5.13,6.06,t)
        return aim(red+V(.23,-.618,.0),V(-4.825+1.435*u,7.955-6.428*u,7.815+2.31*u),44.5,-.288+.426*u)
    return aim((red+blue)*.5,V(-1.64,5.234-3.41*fall,22.147-8.31*fall),43.6,.218-.309*fall)


def domains(g,t):
    # Expanding both on exactly one beat is important: the attack's support
    # extends outside the closed shell, not just to a second half of the street.
    q=t-3.
    awake=smooth(13.12,13.718,t)
    first=awake*(1.-smooth(19.04,19.28,t))
    crush=window(t,18.72,19.06,19.308,19.797)
    dim=window(t,19.043,19.619,20.287,20.991)
    recover=window(t,20.287,20.8,21.66,21.992)
    lunge=window(t,19.837,20.289,20.393,20.954)
    fly=smooth(20.307,20.988,t)
    shrink=smooth(22.125,22.963,t)
    second=window(t,22.076,22.257,23.461,23.683)
    push=smooth(23.452,23.989,t)
    blue=V(-3.486+.695*awake+1.879*lunge+1.763*shrink-2.776*push,
           .926+1.218*awake-1.123*dim-.468*lunge-.21*shrink-1.076*push+.084*sin(6.*t),.092)
    red=V(3.512-.742*awake-1.97*dim+1.61*fly-2.281*shrink-1.634*smooth(21.239,22.125,t)+2.914*push,
          .96+1.143*awake-.884*dim+1.294*bell(t,20.666,.283)-.153*shrink-1.075*push+.068*cos(4.*t),-.018)
    # Cross on the last step of the dash. The new barrier closes round both.
    blue[0]+=.653*recover
    red[0]-=.156*dim
    red[0]+=.714*shrink
    strong=bell(t,20.299,.067)
    cast(g,t,0,red,yaw=-.623+.485*window(t,12.349,12.597,13.079,13.658),
         stretch=1.-.213*strong-.19*push,roll=-.077-.317*strong+.33*push+.26*fly*(1.-shrink),
         hands=.397+.815*awake-.525*dim,shut=.784*strong+.73*push,smile=.906-.846*fly,mouth=.315+.239*sin(t*4.17),look=.963-.46*fly)
    focus=window(t,20.53,20.754,21.924,22.049)
    cast(g,t,1,blue,yaw=.647-.492*window(t,12.093,12.353,12.963,13.627)-.633*focus,
         tilt=.161*dim-.146*awake+.159,roll=-.18*crush-.116*shrink+.271*lunge,
         stretch=1.-.238*crush-.103*dim+.077*bell(t,21.971,.162),
         shut=max(bell(t,12.308,.101),window(t,20.753,20.953,21.383,21.62),.753*crush),look=.716-.482*bell(t,19.624,.163),
         hands=.401+.716*awake-.925*dim+.693*lunge,anger=.911-.571*bell(t,19.63,.19),mouth=.109+.23*crush+.294*dim,
         smile=.01+.433*window(t,21.526,21.753,22.973,23.476))
    if t>13.12:a.shrine(g,12.077+(t-13.12)*1.408 if t<14.06 else min(18.65,13.4+(t-14.06)*.618) if t<23.354 else 20.341+t-23.354)
    # The two radii follow a single deployment clock. The red attack extends
    # across the road, past the optical edge of the blue sphere.
    g.boundary=V(-.017,2.157,.0)
    g.shell_r=4.719*first+second*(4.783-2.346*shrink)
    g.open_r=11.89*awake*(1.-smooth(23.417,23.853,t))
    if g.open_r>.01:
        radius=g.open_r
        for i in range(3):
            arc(g,V(1.13,.079,.0),radius*(.69+.128*i),'ff2c47',.91,X(pi*.5),102,.052)
        for i in range(14):
            a0=i*pi/7+.088*t
            d=V(cos(a0),0,sin(a0))
            line(g,V(1.13,.083,0)+d*radius*.39,V(1.13,.083,0)+d*radius,.014,EMBER,113)
        k=window(t,13.107,13.723,14.972,15.888)
        if k>.01:
            # The portal extends from one point behind both bodies. Far
            # particles move inward, while the nearest set flies past camera.
            anchor=V(-.441,.631,-2.782)
            a.event_horizon(g,10.81+(t-13.11)*.364,anchor)
            for j in range(73):
                u=(t*.545+j*.615)%1.
                x=3.513*cos(j*2.4)*(1.+u)
                y=2.728*sin(j*2.4)*(1.+u)
                g.spark(g.boundary+V(x,y,5.*u-1.49),.052,ICE,k*.795,3,j*2.4,7.)
    if g.shell_r>.02:
        c=g.boundary
        radius=g.shell_r
        g.geom('orb',c,radius,AQUA,114)
        ring(g,c,radius,ICE,Z(.254),108)
        for i in range(2+int(3*second)):
            m=Z(.156*i+.167*t)@Y(.319+.206*sin(1.461*t+i))@X(.201*i+.128*sin(t))
            ring(g,c,radius*(.989+.008*i),ICE if i%2 else '3864ff',m,108)
        for j in range(143):
            th=j*2.399+.163*t
            y=(.665*j%1.)*2.-1.
            a0=radius*sqrt(1.-y*y)
            p=c+V(cos(th)*a0,y*radius,sin(th)*a0)
            g.spark(p,.031 if j%4 else .061,AQUA,.63)
        if second>.2:
            for i in range(38):
                angle=i*2.4+t*1.891
                h=V(cos(angle),sin(angle),0.)
                g.geom('shard',c+h*radius,V(.052,.281,.075),ICE,108,Z(angle)@X(.376))
    if 13.28<t<23.544:
        # Slice from all quadrants. Trails end on the outside of the barrier.
        rate=smooth(15.416,17.212,t)
        for j in range(22):
            u=(t*1.293+j*.619)%1.
            if 19.24<t<22.11 and j%5:continue
            a0=j*2.4+.032*t
            span=2.224 if t>22.886 else 4.744
            d=V(cos(a0),sin(a0)*.971,-.28+.453*sin(j*4.043))
            p=g.boundary+unit(d)*(span+6.511*(1.-u)**2)
            tangent=V(-sin(a0),cos(a0),.041)
            if p[1]<0.:continue
            length=u*(.615+1.172*rate)
            line(g,p-length*tangent,p+length*tangent,.034,'ff224b',113,'log')
            line(g,p-length*tangent*.789,p+length*tangent*.789,.018,'ffdada',108,'log')
            g.spark(p,.184,EMBER,.691,3,a0+pi*.5,9.62)
            if u>.91:g.spark(p,.436,PEARL,.75,1)
    if 17.95<t<19.88:
        cracks=smooth(17.91,19.071,t)
        for i in range(11):
            angle=i*2.4
            foot=g.boundary+V(4.46*cos(angle),4.46*sin(angle),1.31)
            if t<=19.114:
                for j in range(3):
                    p=blend(foot,g.boundary+F*4.799,(.148+.193*j)*cracks)
                    head=blend(foot,p,.931)
                    line(g,foot,head,.018,PEARL,108)
                    tip=head+V(.322*sin(i),.346*cos(i),.104)*cracks
                    line(g,head,tip,.012,'62d4ff',108)
                    foot=head
            splinters(g,t,19.051+.012*(i%3),foot,.832,AQUA,21,.647)
        impact(g,t,19.08,g.boundary+F*.642,AQUA,1.791)
    if 19.832<t<20.832:
        c=(red+blue)*.5+F*.415
        n.punch(g,t,1,blue,c,window(t,20.147,20.271,20.381,20.573),PEARL)
        black(g,t,20.29,V(-.193,1.127,.832),.89)
        impact(g,t,20.29,V(-.177,1.142,.5),EMBER,1.078)
        trail(g,t,blue,R,ICE,.971,lunge)
    if 19.251<t<21.912:
        core=g.glyph
        for i in range(46):
            u=(i*.617+.797*t)%1.
            angle=i*2.4+t*2.167
            r=(u if t<20.3 else 1.-u)+.172
            p=core+V(.604*cos(angle),.613*sin(angle),.151*sin(3.*angle))*r
            g.spark(p,.016,EMBER if t<20.3 else ICE,.266*(1.-u),3,angle,2.8)
        heal=window(t,20.391,20.761,21.602,21.901)
        for i in range(2):
            r=.147+.231*i*(1.-a.charge(q))+.034*cos(t*4.7+i)
            ring(g,core,heal*r,'56ffdf',Z(-t)@X(i*.72),108)
            for j in range(6):
                theta=-7.*t+j*1.047
                g.geom('shard',core+V(r*cos(theta),r*sin(theta),.053),V(.008,.043,.008)*heal,'6dffde',108,Z(theta+.27))
        g.spark(core,.181,ICE,.457*bell(t,21.632,.061),1)
    if t>23.232:
        impact(g,t,23.49,V(.05,1.948,.38),AQUA,2.21)
        splinters(g,t,23.473,V(.17,1.55,.061),2.07,EMBER,105)
    rig=domain_view(g,t,blue,red,lunge=lunge,shrink=shrink,push=push)
    return breach.shot(g,t,blue,red,rig)

def domain_view(g,t,blue,red,*,lunge,shrink,push):
    if t<760/60:
        f=smooth(12.17,12.632,t)
        return aim(blue+UP*.084,V(.743-.693*f,.026,3.509-.53*f),36.61,-.051)
    if t<787/60:return aim(red+UP*.089,V(-.291,-.112,3.022),35.28,.076)
    if t<898/60:
        f=smooth(13.115,14.923,t)
        return aim(V(0,2.31,0),V(-2.06+3.36*f,.396+2.408*f,11.82+3.817*f),43.31,-.054+.116*f)
    if t<958/60:
        f=smooth(14.96,15.967,t)
        return aim(V(1.148,2.581,-.12),V(-4.297+2.435*f,-.719,14.125-.931*f),43.1,.073)
    if t<1043/60:
        f=smooth(15.967,17.367,t)
        return aim(g.boundary,V(2.968+1.627*f,10.95+3.629*f,11.562-3.724*f),52.,-.09+.251*f)
    if t<1108/60:
        return aim(g.boundary+UP*.387,V(-4.646+4.347*phase(t,17.39,18.472),1.743,14.55),42.4,-.066)
    if t<1162/60:
        return aim(blue+V(1.213,.203,.0),V(1.086,.167,10.476-4.*smooth(18.552,19.345,t)),40.7,.051)
    if t<1191/60:return aim(blue+UP*.135,V(1.096,.159,3.568-.743*smooth(19.37,19.85,t)),36.1,-.097)
    if t<1242/60:
        pull=smooth(20.304,20.69,t)
        return aim((red+blue)*.5+UP*.118,V(-.98+1.339*pull,.476-.607*lunge,5.616-2.03*lunge+3.48*pull),40.,.125-.198*pull)
    if t<21.6:
        f=smooth(20.818,21.443,t)
        return aim(blend(blue+UP*.169,g.glyph,.928*f),V(.212-.191*f,.411,.026+3.484-2.374*f),38.4,-.029)
    if t<22.05:return aim(blue+UP*.169,V(.215,.223,3.414),39.,-.019)
    return aim(V(.064,2.17,0),V(-3.028+4.174*shrink,4.71-3.811*shrink,12.65-4.075*shrink+3.311*push),42.68,-.023+.119*shrink)

def whirlwind(g,t,hit,root):
    # Sword arc from the shoulder to the pavement. The trail follows the
    # actual swept path of the tip, including its return toward the lens.
    import general
    if not hit-.145<t<hit+.295:return
    last=g.guardian['tip']
    for i in range(1,10):
        u=t-.016*i
        m=general.draw(s.Scene(),u,root,yaw=-1.26,slash=strike(u,hit))
        tip=m['tip']
        line(g,last,tip,(.092-.0086*i),PEARL if i<4 else EMBER,113,'log')
        for j in range(3):
            q=blend(last,root+UP*2.97,.077*j)
            g.spark(q,.137-.008*i,EMBER,.771,3,u,2.61)
        last=tip
    if t>hit+.061:
        impact(g,t,hit+.102,root+V(-1.79,.215,1.071),EMBER,1.11)
        g.ripple(root+L,t-hit-.061,1.)

def strike(t,k):
    return .374*smooth(k-.644,k-.179,t)+.416*smooth(k-.173,k+.098,t)+.21*smooth(k+.091,k+.34,t)

def tandem(g,real):
    t=real-3.
    from axiom import rise_orb
    # Red circles past Blue's blind side. A low sweep commits Blue to a jump.
    # The general waits for this exact height before releasing its second swing.
    cross=smooth(26.144,27.184,t)
    back=smooth(27.591,28.198,t)
    lift=smooth(29.775,30.615,t)
    drop=smooth(30.637,31.613,t)
    summon=smooth(24.674,25.533,t)
    turn=smooth(25.773,26.439,t)
    duck=window(t,26.443,26.71,26.935,27.217)
    strike1=bell(t,27.719,.21)
    first=window(t,27.157,27.336,27.534,27.799)
    immune=smooth(28.498,28.731,t)
    guard=window(t,29.002,29.37,29.84,30.203)
    block=bell(t,29.594,.087)
    evade=window(t,30.292,30.573,30.801,31.322)
    pull=0.
    rush=smooth(32.019,32.421,t)
    recoil=smooth(32.41,32.946,t)
    hit=26.74 if t<29.7 else 30.61
    x=2.47-2.42*turn+.574*strike1-.373*evade+.677*drop
    red=V(4.6+.46*turn-10.938*(cross-back)-2.941*lift+1.711*drop,
          1.297+.213*sin(4.38*t)+.925*turn-.774*(cross-back)+2.061*sin(pi*back)-1.12*lift+.628*drop,
          -.44-1.716*sin(pi*cross)-1.449*sin(pi*back)+1.441*lift-.981*drop)
    blue=V(-3.3-.68*duck-.273*guard-.777*evade+1.426*pull+.297*rush-.336*recoil,
           1.084+.097*sin(t*4.43)-.687*duck+.791*guard+.915*evade+4.061*pull-1.423*rush+.345*recoil,.323+.449*pull)
    blue[1]+=(3.173-blue[1])*lift
    blue=blend(blue,V(-4.227,1.32,.283),drop)
    cast(g,t,0,red,yaw=-.74+.271*(1.-turn)+1.651*(cross-back),smile=.929-.73*pull,mouth=.318+.547*(1.-summon),
         hands=1.19-.61*turn,stretch=.96+.14*bell(t,24.622,.137),flap=.781,look=.748-.36*pull,up=.159)
    cast(g,t,1,blue,yaw=.827-.692*lift,stretch=1.-.566*duck+.187*pull-.291*bell(t,32.407,.084),
         tilt=-.311+.383*pull,shut=.843*duck+.74*bell(t,30.68,.065),mouth=.17+.487*first+.229*block,
         hands=.482+.721*max(first,guard,pull)+1.071*lift,look=.814-.473*block,smile=.073+.514*evade,
         roll=.103*duck+.256*pull-.303*rush-.141*evade,up=.276-.436*pull)
    root=V(x,3.25*(1.-summon)+.014,-.243+.217*turn)
    if summon>.005:
        angle=-.084-1.176*turn+.32*recoil
        scale=.536+.464*summon
        m=draw_general(g,t,root,yaw=angle,scale=scale,slash=strike(t,hit),stride=turn*6.281,
                       guard=guard,turn=wheel(t),hurt=.862*strike1+.911*recoil)
        if turn>.5:whirlwind(g,t,hit,root)
        if t>=28.14:
            w=m['wheel']
            q=bell(t,28.594,.103)
            for j in range(8):
                a=j*pi/4+wheel(t)
                pos=w+V(.918*cos(a),.11*sin(a),.918*sin(a))
                g.spark(pos,.106+.112*q,GOLD,(.144+.901*q)*immune,1)
                if q>.11:
                    g.spark(pos,.476*q,GOLD,.86*q,3,a,3.8)
            if q>.025:ring(g,w,1.094+.651*phase(t,28.421,28.805),GOLD,X(1.57),108)
    if t<26.48:
        p=V(2.491,.09,-.222)
        openfx=window(t,24.134,24.866,25.62,26.416)
        seal(g,t,p,2.698*openfx,True,X(pi/2),15)
        for i in range(64):
            a=i*2.4-t*.44
            u=(i*.372+.746*t)%1.
            q=p+V(cos(a)*2.19,4.71*u,sin(a)*2.12)
            g.spark(q,.076,EMBER,openfx*(1.-u),3,pi*.5,4.93)
        impact(g,t,25.53,p,EMBER,1.142)
        if t>25.53:g.ripple(p,t-25.53,1.611)
    if first>.003:
        dst=m['face']-UP*.59
        p=blend(blue+V(.588,.238,.049),dst,smooth(27.265,27.555,t))
        seed(g,t,p,.553*first,AQUA)
        trail(g,t,p,unit(dst-blue),AQUA,.588,.479)
    if 27.52<t<28.243:impact(g,t,27.55,m['face']-UP*.567,AQUA,1.251)
    if 28.944<t<30.49:
        p=blend(blue+V(.667,.321,.161),m['hand'],smooth(29.08,29.55,t))
        u=smooth(29.596,30.28,t)
        p=blend(p,rise_orb(t),u)
        p[1]+=sin(u*pi)*.47
        size=smooth(28.94,29.231,t)
        seed(g,t,p,.406*size*(1.-smooth(30.151,30.464,t)),AQUA)
        if t>29.453:
            impact(g,t,29.555,m['hand'],GOLD,.77)
            ring(g,m['hand'],.576*guard,GOLD,Y(-.842),108)

    if 26.139<t<29.23:
        if cross<.998:trail(g,t,red,L,EMBER,.953,.855)
        elif .02<back<.99:trail(g,t,red,R,EMBER,1.13,.728)
    if 26.561<t<27.236:
        # Blade and the flanking sweep are both above the compressed target.
        f=window(t,26.559,26.758,26.944,27.227)
        start=red+V(-.368,.11,.102)
        end=blend(start,blue+V(-1.419,1.03,.282),f)
        line(g,start,end,.054,EMBER,113,'log')
        g.spark(end,.216,EMBER,f,1)
    if 29.632<t<30.799:
        low=window(t,29.636,29.926,30.421,30.786)
        p=red+V(-.49,-.452,.168)
        end=blend(p,V(-6.681,.683,.474),low)
        line(g,p,end,.037,PEARL,113,'log')
        line(g,p+UP*.109,end+UP*.109,.062,EMBER,113,'log')
        for j in range(26):
            point=blend(p,end,(t*2.241+j*.471)%1.)
            g.spark(point,.089,EMBER,low,3,.056,5.16)
        trail(g,t,blue,UP,AQUA,.595,.491*lift)
    if 30.358<t<30.639:
        reach=smooth(30.358,30.589,t)
        line(g,blue+V(-.462,.386,.724),blue+V(-.439,.843*reach,.663),.144*reach,AQUA,44)
    if t>=30.527:
        cut=window(t,30.528,30.641,30.717,31.215)
        p=V(0,3.3,.418)
        tip=V(-22.19,8.404,-11.27)
        end=blend(p,tip,smooth(30.552,30.713,t))
        for i in range(4):
            off=V(.0,.057*(i-1.61),-.019*i)
            line(g,p+off,end+off,cut*(.027 if i==2 else .049),PEARL if i==2 else EMBER,113,'log')
        if cut>.01:
            for j in range(54):
                point=blend(p,end,j/54.)
                g.spark(point,.153*cut,EMBER,.605,3,-.245,6.48)
            # A second edge on the same cutting plane intersects Blue's raised paw.
            line(g,p+F*.34,V(-9.,5.37,.913),.034*cut,PEARL,113,'log')
        missing(g,real,33.639,V(-4.336,4.014,.91),V(-2.645,2.091,1.117),'47d6ff')
        if t>30.636:splinters(g,t,30.636,V(-4.338,4.042,.71),.647,ICE,49)
        if t>30.64:impact(g,t,30.641,V(-7.22,4.93,-9.672),EMBER,.831)
    if t<25.0:
        if t>=24.48:return keylight.summoning(g,t)
        return aim(red+V(-.422,.124,0),V(-1.692,.043,4.8),37.,-.056)
    if t<26.2:
        f=smooth(25.,26.2,t)
        center=blend(m['face'],V(x,2.576,-.156),smooth(25.194,25.987,t))
        return aim(center,V(1.736-2.058*f,-.833-.36*f,3.22+5.388*f),39.6,.159-.242*f)
    if t<27.1:
        return aim(V(-1.981,2.794-.87*duck,.271),V(-1.038,-1.388,10.636),44.7,-.112)
    if t<1690/60:
        dive=smooth(27.096,27.87,t)
        return aim(blend(blue,m['face'],.475)+UP*.064,V(-3.431+1.73*dive,7.671-8.224*dive,6.401+1.895*dive),44.6,.286-.441*dive)
    if t<29:
        a=smooth(28.16,28.999,t)
        return aim(blend(m['face'],m['wheel'],.115+.818*a),V(-2.201+.644*a,.104+2.367*a,1.393+.298*a),36.,-.192+.315*a)
    if t<1804/60:
        return aim(V(-1.76,2.658,.533),V(-2.146+1.34*guard,2.631-3.244*guard,6.353-.872*guard),44.9,.159-.267*guard)

    if real<2024/60:
        return aim(V(-1.311,2.753,.24),V(.616,-.656,10.125),43.9,-.043)
    f=smooth(33.744,34.274,real)
    return aim(V(-8.461-2.449*f,5.322+.858*f,-7.197),V(4.385, -2.977,16.318+1.65*f),41.,-.013)


# A single world point survives after the summoned decoy is crushed. Every
# pull, intercept and camera target below is referenced to this same point.
ANCHOR=V(.18,6.012,-.279)
def small_red(t):
    if 38.565<=t<39.31:
        f=smooth(38.605,39.27,t)
        origin=path(t,BLUE)+V(.095,.561,.826)
        return blend(origin,V(-1.576,2.268,.678),f)+V(0,.439*sin(pi*f),0.)
    u=phase(t,39.31,45.929)
    k=.306*smooth(39.307,40.675,t)+.345*u+.349*phase(t,45.20,45.934)**2.
    return blend(V(-1.576,2.268,.678),ANCHOR,k)+V(-1.516*sin(k*pi),0.,.272*sin(k*pi))

def needle(t):
    # First bear directly on Red's path; pull the shot upward before contact.
    u=phase(t,43.101,44.34)
    p=blend(V(3.218,4.417,.67),small_red(44.34),u)
    f=smooth(44.085,44.748,t)
    return blend(p,ANCHOR,f)+V(-.28*sin(f*pi),.938*sin(f*pi),.371*sin(f*pi))

def fuse_beast(g,t):
    import pack
    # Reuse the project's own horned hound. Its parts contract and then
    # spiral individually into the singularity, which stays behind.
    if t>35.943:return
    f=smooth(34.317,34.978,t)
    pull=smooth(35.009,35.536,t)
    centre=blend(V(5.294,3.011,-.288),V(-.419,5.039,.098),f)
    p=blend(centre,ANCHOR,pull)
    temp=s.Scene()
    root=s.Rig(temp,p,Y(.17)@Z(-.164+.311*pull-.196*sin(6.*t))@S(1.272))
    pack._hound(root,t,.755,pull)
    for side in (-1,1):
        wing=root.joint((-.119,.285,.121*side),X(side*(.812+.48*sin(t*12.46))))
        for k in range(6):
            feather=wing.joint((.107*k,.233,.047*side*k),Z(-.387-.167*k))
            feather.add((0.,.329,0),(.121,.972-.08*k,.063),'ffc47c' if k%2 else 'ff4066',72,m='bud')
    for name,rows in temp.parts.items():
        out=g.parts.setdefault(name,[])
        for j,row in enumerate(rows):
            lag=.184*(j*.618%1.)
            u=smooth(35.057+lag,35.566+lag,t)
            if u>.998:continue
            d=V(*row[9:12])-p
            q=p+Y(3.726*u)@Z(2.812*u)@d*(1.-u)
            out.append((*(np.asarray(row[:9])*(1.-u)),*q,*row[12:]))
    if 35.227<t<35.822:
        for i in range(43):
            k=phase(t,35.166+.27*(i*.472%1.),35.678+.128*(i*.162%1.))
            ang=i*2.4+2.776*k
            q=ANCHOR+V(cos(ang)*2.84,sin(ang)*1.796,.986*sin(i))*(1.-k)
            g.spark(q,.071,EMBER,1.-k,3,ang,4.31)

def path(t,keys):
    for (t0,x,y,z),(t1,u,v,w) in zip(keys,keys[1:]):
        if t<t1:
            f=phase(t,t0,t1)
            return blend(V(x,y,z),V(u,v,w),f*.181+.819*f*f*(3.-2.*f))
    return V(*keys[-1][1:])

# Distinct paths maintain left-to-right handoffs during the two intercepts.
BLUE=[
    (34.35,-4.21,1.327,.28),(35.519,-3.58,2.284,.014),(36.49,-3.069,1.24,.18),
    (36.86,-3.117,1.131,.192),(37.163,-1.276,3.412,.36),(37.39,-.458,3.083,.91),
    (37.69,.123,1.313,.849),(38.001,1.037,1.917,.855),(38.285,.28,1.529,.617),
    (38.714,-2.54,1.763,.206),(39.33,-2.84,1.634,.12),(39.71,-3.186,1.293,.107),
    (40.62,-3.813,1.524,.146),(41.034,-3.261,1.467,.326),(41.367,-2.647,2.637,.952),
    (41.819,.034,5.179,.734),(42.122,.61,5.231,.463),(42.46,-.77,4.799,-.33),
    (43.248,1.017,3.227,-.59),(43.736,-.974,3.243,.692),(44.531,-1.237,3.087,.885),
    (45.271,-1.729,3.278,.761),(46.,-2.311,3.464,.768)]
RED=[
    (34.35,3.858,1.514,.012),(35.37,3.197,2.771,-.631),(36.563,3.948,2.045,-1.21),
    (37.312,3.941,2.028,-.971),(38.011,2.754,2.028,.137),(38.351,5.113,2.671,-.466),
    (39.413,4.163,1.346,-.761),(40.62,4.004,1.717,-.221),(41.885,3.71,2.866,-.732),
    (42.58,3.716,4.186,.42),(43.105,3.991,4.291,.47),(43.613,4.193,3.329,-.472),
    (45.,3.825,3.02,-.211),(46.,4.47,2.738,-.433)]
GENERAL=[
    (34.35,.75,.014,-.13),(35.611,.341,.014,-1.431),(36.81,.426,.014,-.358),
    (37.17,.368,.018,-.319),(37.638,2.633,.017,-1.171),(38.,3.893,.011,-1.548),
    (38.396,3.716,.014,-2.741),(39.633,1.55,.014,-2.349),(40.366,1.761,.011,-1.582),
    (40.737,1.193,.678,-1.08),(41.248,.859,1.165,-.706),(41.681,1.223,1.392,-.741),
    (42.123,2.009,1.636,-.443),(42.545,4.974,.548,-2.083),(43.648,3.742,.012,-1.373),
    (46.,2.998,.012,-1.182)]

def convergence(g,t):
    b=path(t,BLUE);r=path(t,RED);m=path(t,GENERAL)
    ghost=window(t,35.879,36.268,36.428,36.767)
    beckon=window(t,38.407,38.887,39.611,39.916)
    instant=window(t,43.459,43.736,44.176,44.516)
    blackbeat=max(bell(t,h,.067) for h in (37.164,38.002,42.128))
    pull=window(t,41.061,41.446,41.881,42.157)
    heal=smooth(35.927,36.377,t)
    guard=window(t,39.891,40.479,42.096,42.294)
    daze=max(bell(t,37.304,.147),bell(t,42.379,.201))
    absorb=window(t,44.016,44.422,44.749,45.152)
    prog=smooth(45.734,45.923,t)
    cast(g,t,1,b,yaw=.673-.792*ghost-.519*beckon-.427*instant,
         roll=.074+.212*pull-.417*blackbeat-.126*instant,tilt=-.283+.128*ghost+.086*beckon,
         mouth=.076+.571*blackbeat+.327*beckon+.244*instant,
           smile=.17+.468*heal*(1.-beckon)-.486*instant,anger=.974-.115*instant,
           up=.239-.37*blackbeat,shut=max(bell(t,36.061,.089),bell(t,43.608,.063)),
         look=.668-.313*instant,flap=pull,hands=.736+.371*ghost-.644*beckon+.413*instant,stretch=1.-.179*blackbeat+.173*pull)
    if 38.565<=t<40.35:
        import seals
        seals.raise_red(g,t,b)
    cast(g,t,0,r,yaw=-.806+.272*instant,tilt=-.154,roll=.188-.547*bell(t,38.112,.182),
         mouth=.278+.371*bell(t,43.113,.161),smile=.917-.799*smooth(43.175,44.528,t),
         hands=.625+.616*window(t,42.536,42.959,43.411,43.686),look=.672-.382*absorb,
         stretch=1.-.22*bell(t,38.039,.089),up=.181,shut=bell(t,38.081,.112))
    joint=draw_general(g,t,m,yaw=-1.116-.149*guard,guard=max(guard,smooth(45.281,45.955,t)),
                  stride=3.1415*smooth(40.32,40.66,t)+3.1415*smooth(42.171,42.737,t),
                  turn=wheel(t),hurt=daze,slash=.091*pull)
    if t<35.94:fuse_beast(g,t)
    if 35.925<t<36.478:
        pos=b+V(-.581,.064,.617)
        ring(g,pos,.284*(1.-heal),ICE,Y(.986),108)
        g.spark(pos,.284,AQUA,bell(t,36.248,.086),1)
    for h,j in [(37.17,0),(38.01,1),(42.13,0)]:
        if not h-.321<t<h+.562:continue
        end=joint['face']-UP*.225 if not j else r
        p=blend(end,b,.411)+F*.351
        reach=window(t,h-.141,h-.022,h+.034,h+.146)
        n.punch(g,t,1,b,end,reach,PEARL)
        impact(g,t,h,p,EMBER,.991)
        black(g,t,h,p,1.026)
        if h-.26<t<h+.08:trail(g,t,b,unit(end-b),ICE,.771,.71)
    if 40.495<t<41.592:
        if t<41.2:g.ripple(V(1.625,0.,-.83),t-40.495,1.521)
        splinters(g,t,40.604,V(1.706,.172,-.819),1.272,EMBER,54,.743)
        trail(g,t,m+UP*1.829,UP,GOLD,.818,.541)
    if pull>.01:
        trail(g,t,b,unit(ANCHOR-b),AQUA,.934,.791*pull)
        for i in range(39):
            u=(i*.619+2.23*t)%1.
            p=blend(b,ANCHOR,u)+V(.251*sin(i),.129*cos(i*2.),.266*cos(i))*(1.-u)
            g.spark(p,.046,ICE,.945*pull,3,1.03,3.84)
    # Contraction and repulsion are deliberately opposite in particle travel.
    red_point=small_red(t)
    live=window(t,34.866,35.448,45.911,46.031)
    sustain=smooth(35.583,36.37,t)*(1.-smooth(43.968,44.417,t))
    blue_size=(.725-.292*sustain+.176*absorb)*live
    red_size=.273*window(t,38.603,39.213,45.881,46.019)
    g.poles=(ANCHOR.copy(),red_point,blue_size,red_size)
    if live>.002:
        seed(g,t,ANCHOR,blue_size,AQUA,t)
        flow(g,t,ANCHOR,AQUA,1.91+1.116*absorb,inward=True,weight=live*(.906-.554*sustain),count=51)
        if t<36.063:
            light(g,ANCHOR,1.024*live,True)
            impact(g,t,35.487,ANCHOR,AQUA,.919)
    if red_size>.003:
        seed(g,t,red_point,red_size,'ff1838',-t)
        flow(g,t,red_point,'ff3b4f',1.127,inward=False,weight=red_size*2.714,count=22)
        if t<39.729:
            ring(g,red_point,smooth(39.248,39.649,t)*1.217,EMBER,X(.849),113)
        for i in range(25):
            pos=small_red(max(38.605,t-i*.025))
            g.spark(pos,.083*(1.-i/28.),EMBER,.715*smooth(38.61,38.966,t),3,1.18,1.329)
    if 42.636<t<43.233:
        q0=r+V(-.746,.094,.214)
        g.spark(q0,.214,EMBER,smooth(42.661,43.114,t),1)
        for j in range(12):
            k=2.399*j-t*4.
            d=V(0,cos(k),sin(k))
            line(g,q0,d*.44+q0+R*.239,.014,EMBER,108)
    if 43.101<t<44.967:
        g.needle=needle(t)
        p=needle(t)
        for i in range(1,47):
            u=max(43.101,t-i*.024)
            q=needle(u)
            w=(1.-i/49.)*.045
            line(g,p,q,w,'ec0b25',113,'log')
            line(g,p+F*.041,q+F*.041,.4*w,PEARL,108,'log')
            g.spark(q,.07,EMBER,.577)
            p=q
        g.spark(g.needle,.212,GOLD,1.,1)
    if instant>.01:
        for j in range(3):
            p=g.glyph
            ring(g,p,(.236+.039*j)*instant,ICE,Y(.599+j*.617),108)
            q=blend(p,ANCHOR,smooth(43.986,44.398,t))
            if t>43.986:line(g,p+L*(.042*j),q+R*(.042*j),.011,AQUA,108)
    if absorb>.01:
        light(g,ANCHOR,1.428*absorb,True)
        for i in range(3):
            ring(g,ANCHOR,(1.+.449*i)*(1.277-.657*absorb),ICE,Y(.543*i)@X(t+.24*i),108)
    if t>45.027:
        center=blend(ANCHOR,red_point,.5)
        light(g,center,.47+.64*prog,True)
        for j in range(4):
            p=V(cos(j*1.57),sin(j*1.57),.12)
            bolt(g,t,red_point+p*.138,ANCHOR+p*.236,'f494ff',.011,.089,j)
        if prog>.008:seed(g,t,center,.483*prog,'c72bff',.748)
    rig=last_cameras(t,b,r,m,joint,red_point)
    return ascent.shot(g,t,b,r,m,joint,red_point,rig)

def last_cameras(t,b,r,m,joint,small):
    if t<35.4:
        f=smooth(34.388,35.418,t)
        return aim(blend(V(.462,3.431,-.161),ANCHOR,.728*f),V(-1.714,1.926-2.491*f,12.81-5.83*f),44.3,-.091+.161*f)
    if t<36.1:
        return aim(ANCHOR-UP*.159,V(.693,-1.029,5.934),42.,.073)
    if t<36.75:
        return aim(b+V(-.361,.071,.274),V(-.614,.391,3.893),38.4,.113)
    if t<2252/60:return aim(blend(b,joint['face'],.517),V(-.379,-1.324,5.236+.811*bell(t,37.481,.207)),43.,-.141)
    if t<2305/60:return aim((b+r)*.5,V(-1.236,.726,7.461-.871*bell(t,37.994,.126)),42.1,.099)
    if t<2373/60:
        f=smooth(38.567,39.359,t)
        return aim(b+V(.491,.235,0.),V(-.904+.896*f,-.317,4.067+.989*f),37.8,.12-.16*f)
    if t<2421/60:
        return aim(V(.04,3.323,0.),V(-1.16,1.936,11.811),42.1,.015)
    if t<2479/60:
        return aim(V(-.319,3.17,.011),V(-1.721,-1.33,11.63),43.7,-.062)
    if t<2546/60:
        f=smooth(41.308,42.113,t)
        return aim(V(-.02,4.35+.677*f,.15),V(.711,-1.163,9.841-3.236*f),43.5,-.085+.193*f)
    if t<2614/60:
        f=smooth(42.713,43.452,t)
        return aim(blend(r,small,.253*f),V(-1.481,.624,4.276+4.817*f),39.7,.072)
    if t<2656/60:
        focus=smooth(43.58,44.209,t)
        return aim(b+V(.149,.133,.213),V(.523,.376,2.393+1.147*focus),34.87,-.139+.123*focus)
    if t<2698/60:
        return aim((small+ANCHOR)*.5,V(.681,1.134,5.296),39.7,.033)
    f=smooth(45.016,45.983,t)
    return aim((small+ANCHOR)*.5,V(1.864-3.277*f,1.296-1.941*f,6.066-1.811*f),41.72,-.159+.192*f)

def finale(g,t):
    rig=a.detonate(g,t-9.)
    return keylight.resolve(g,t-9.,rig)


def scene(t):
    import ruins
    g=s.Scene()
    g.clock=q=stock(t)
    g.real=t
    g.bore=0.;g.spine=None
    g.flame=g.ice=V(0,-99,0)
    g.star=V(0,0,0);g.glow=.0;g.flashlight=.0;g.flash=.0
    ruins.draw(g,t)
    if t<418/60:rig=highrise(g,t)
    elif t<12.1666666666:rig=keylight.alley(g,q,n.melee(g,q))
    elif t<13.12:
        import seals
        rig=seals.domain(g,t)
    elif t<24:rig=domains(g,t)
    elif t<1624/60:rig=n.melee(g,q-7.5,True)
    elif t<34.35:rig=tandem(g,t)
    elif t<46.:rig=convergence(g,t)
    elif t<49.45:rig=finale(g,t)
    else:
        rig=n.ending(g,q-15.)
        if q<41.3:
            import afterglow
            rig=afterglow.shot(g,q)
    for stamp,j in HITS:
        if (stamp<11 or 24<stamp<27) and abs(t-stamp)<.282:
            pa,pb=n.fight_curve(n.FIGHTS if stamp<11 else n.DUEL2,stamp-(3. if stamp<11 else 10.5))
            # Let the first guard catch the incoming force before the arc fans out.
            lag=.076 if stamp==7.35 else .0
            black(g,t,stamp+lag,(pa+pb)*.5+F*.695,(.682 if lag else .903) if j else .778)
    if t>=10.42:n.crater(g,t,4.61,.0,10.42,1.05)
    if t>=47.85:n.crater(g,t,.31,-.732,47.85,2.11)
    eye,at,lens,bank,focal,ap=rig
    if not 13.1<t<15.:n.rain(g,q if q<23.57 else q-15.,at,eye)
    for when,power in KICKS:
        dt=t-when
        if 0<=dt<.511:
            kick=power*exp(-dt*8.8)
            at+=V(sin(94*dt),cos(122*dt),.177)*kick
            bank+=.286*kick*sin(dt*87.)
            lens-=kick*12.6
    return g,eye,at,lens,bank,focal,ap

def render():
    ap=argparse.ArgumentParser()
    ap.add_argument('--width',type=int,default=1920)
    ap.add_argument('--still',type=float,nargs='+')
    ap.add_argument('--sheet',default='study')
    ap.add_argument('--out',default='visual.mp4')
    ap.add_argument('--crf',type=int,default=18)
    ap.add_argument('--first',type=int,default=0)
    ap.add_argument('--end',type=int,default=2400)
    args=ap.parse_args()
    install()
    app=s.Render(args.width)
    coda=None
    def capture(seconds,measure=False):
        nonlocal coda
        if seconds<38.7:
            return app.frame(seconds,measure=measure)
        if coda is None:
            from coda import Ink
            coda=Ink(app,ORIG_CAST)
        return coda.frame(seconds-38.7),0
    if args.still:
        out=Image.new('RGB',(4*352,198*((len(args.still)+3)//4)))
        for i,t in enumerate(args.still):
            raw,count=capture(t,measure=True)
            image=Image.frombytes('RGB',app.size,raw).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            image.save(QA/('f%04d.jpg'%round(t*100)),quality=96)
            out.paste(image.resize((352,198),Image.Resampling.LANCZOS),(352*(i%4),198*(i//4)))
        out.save(QA/(args.sheet+'.jpg'),quality=94)
        print('Delivered',len(args.still),'renders')
        return
    cmd=[imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-y','-f','rawvideo','-pixel_format','rgb24',
        '-video_size','%dx%d'%app.size,'-framerate','60','-i','pipe:0','-vf','vflip','-c:v','libx264','-threads','5',
        '-preset','veryfast','-pix_fmt','yuv420p','-crf',str(args.crf),'-maxrate','13600k','-bufsize','17000k',
        '-movflags','+faststart',args.out]
    enc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for j in range(args.first,args.end):
            enc.stdin.write(capture(j/60.)[0])
            if j%60==0:print('Frame',j,flush=True)
    finally:
        enc.stdin.close()
        assert enc.wait()==0
if __name__=='__main__':render()
