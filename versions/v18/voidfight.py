"""Three beats in the void. All choreography is in source frames at 30 fps."""
from math import cos, sin, pi, exp
import axiom as a
import slime as s
import night as n
from seals import _disc
from night import V, O, UP, F, R, X, Y, Z, aim, smooth, blend, line, unit


def install():
    # A red cyclorama, a matte for the cutaway silhouettes and a broken tile floor.
    mark = 'pixel=vec4(h,1);'
    if 'voidCyclorama' in s.FRAG:
        return
    assert mark in s.FRAG
    s.FRAG=s.FRAG.replace(mark, r"""
    if(k==125){
        vec2 uv=gl_FragCoord.xy/resolution;
        float voidCyclorama=.065+.89*pow(1.-uv.y,1.3);
        float mistNoise=fb(uv*vec2(4.,7.)+t*.095);
        h=C*(voidCyclorama+.117*mistNoise-.045)*(.56+.65*sin(3.14*uv.x));
    }
    if(k==126)h=C*(.71+.27*max(n.y,0.)+.25*pow(f,3.));
    if((k==40||k==41) && eclipsed>.80 && eclipsed<.92){
        vec2 r=vec2(abs(q.x)-.333,q.y-.017);
        float iris=1.-smoothstep(.125,.23,length(r));
        float bright=(eclipsed-.81)*10.;
        h*=.018+.21*bright+.95*iris+.19*pow(f,3.);
    }
    if(k==127){
        vec2 tile=P.xz*vec2(.96,1.36);
        tile.x+=.5*mod(floor(tile.y),2.);
        vec2 seam=abs(fract(tile)-.5);
        float brick=1.-.59*smoothstep(.489,.5,max(seam.x,seam.y));
        h=C*(.18+.71*fb(P.xz*.76))*brick*(.28+.71*sh);
        h*=1.-.73*smoothstep(3.,12.,length(P.xz));
    }
    """+mark)


def _matte(g, con, color=None, gain=.22):
    """Adjust only the meshes added since the previous group."""
    for key,arr in g.parts.items():
        for i in range(con.get(key,0),len(arr)):
            el=arr[i]
            c=color or tuple(x*gain for x in el[12:15])
            arr[i]=(*el[:12], *c,126)


def _mark(g):
    return {k:len(v) for k,v in g.parts.items()}


def _sky(g):
    g.geom('block',V(0,1,-6),V(50,50,.11),'bd0010',125)


def _sign(g,f):
    blue=f<1527
    d=1 if blue else -1
    dt=(f-(1512 if blue else 1527))/30.
    rise=smooth(.0,.24 if blue else .399,dt)
    p=V(.0,2+.068*rise,0)
    g.eclipse=.81+.09*rise
    con=_mark(g)
    a.cast(g,f/30,int(blue),p,yaw=-.38*d+.176*d*rise,tilt=.14-.108*rise,
           roll=.115*d-.056*d*rise,hands=.22,anger=.81 if blue else .98,
           smile=.49 if blue else 1.,mouth=.104 if blue else .231,look=.77)
    # Leave the actual refractive face and iris shader intact under the backlight.
    shell=g.parts.pop('jelly')
    _matte(g,con,gain=.05+.65*rise)
    g.parts['jelly']=shell
    tint='33e4ff' if blue else 'ff3979'
    sigil=p+V(-d*(1.012-.063*rise),-.96+.723*rise,.79)
    if dt>.018:
        _disc(g,f/30,sigil,blue,.281*rise,rise)
    for j in range(29):
        ang=2.4*j
        q=p+V(.902*cos(ang),.817*sin(ang),-.21)
        g.spark(q,.185,tint,(.037+.071*rise)*(.56+.44*cos(ang+.3*d)),1)
    g.spark(p+V(.735*d,.093,.774),.032,tint,.29+.39*rise,3,0.,25.)
    return aim(p+V(-d*.371,-.043,.603),V(.22*d,.116-.14*rise,2.31-.131*rise),
               37.8,-.034*d,.47)


def _teeth(g,f):
    gap=smooth(1551,1556.5,f)
    root=s.Rig(g,V(0,2,0),Z(.024*sin(.41*f)))
    for top in [-1,1]:
        jaw=root.joint((0,top*(.001+.619*gap),0),X(-top*gap*.287))
        for k in range(-5,6):
            phi=(k+.5)*.251
            h=.186+.037*cos(3*phi)+.061*(abs(k+.5)==3.5)
            x=sin(phi)*.969
            y=h*.94+.041*abs(phi)+.116*gap*cos(phi)
            z=.596*cos(phi)-.57
            tooth=jaw.joint((x,top*y,z),Y(phi*.721)@Z(-top*phi*.27))
            tooth.add((0,0,0),(.126,h,.106),'d5fff9',126)
            tooth.add((0,top*.143,-.056),(.135,.149,.11),'244446',126)
            g.spark(tooth.world((0,0,.124)),.095,'72fdfc',.129,1)
    return aim(V(0,2,0),V(0,0,4.514-.862*gap+1.414*smooth(1556,1566,f)),39.2,0,.2)


def _temple(g,f,dark=False):
    con=_mark(g)
    a.shrine(g,14.+(f%51)/30)
    # Indigo timber and bone spurs form one silhouette against the empty sky.
    for d in [-1,1]:
        for j in range(6):
            p=V(3.47+d*(.81+j*.51),4.6+.068*j*j,-1.47)
            for k in range(5):
                v=V(d*(.24-.054*k),.19+.04*k,-.045)
                line(g,p,p+v,.139-.023*k,'afafb6',1,'gem')
                p+=v
        for j in range(48):
            x=d*(.53+j*.173)
            q=V(3.49+x,.06+.313*sin(j*1.78),-.33-.711*cos(j*3.48))
            g.geom('stone',q,V(.866,.591+.18*sin(j),.845),'363047',1,Z(j*.735))
    _matte(g,con,gain=.584 if dark else .961)
    g.sparks.clear()


def _reveal(g,f):
    _temple(g,f)
    reveal=1.-exp(-.097*(f-1566))
    scale=smooth(1572,1590,f)
    if f>=1571:
        a.cast(g,f/30,0,V(3.558,6.854,.09),scale=.55*max(.007,scale),
               yaw=-.82,anger=.843,smile=1.)
    if f>=1582:
        u=smooth(1582,1593,f)
        p=V(-3.385+1.849*u,1.34+.994*u+.194*sin(.4*f),4.64-.673*u)
        a.cast(g,f/30,1,p,yaw=2.467-.145*u,tilt=.04-.34*u,
               roll=.276-.534*u,hands=.33+.648*u,flap=sin(.4*f))
    power=smooth(1593,1604,f)
    for j in range(9+int(74*power)):
        ang=2.4*j
        z=(j*.716+f*.043)%1.
        start=V(-1,2.67,-8)+V(4.11*cos(ang),3.75*sin(ang),0)
        v=V(cos(ang),sin(ang),1.16)
        p=start+v*5.99*z
        line(g,p,p+v*(1.38+2.54*z),.011+.027*power,'c624ff',108,'log')
    target=V(3.54-1.899*reveal,2.523+.862*reveal,-.669+1.668*reveal)
    return aim(target,V(-.701-1.83*reveal,-.241-1.87*reveal,3.76+6.553*reveal),
               47.8,.127-.082*reveal,.46)


def _cuts(g,f,p,spread,inverse=False):
    # Blades entering on staggered planes with distinct sweep times.
    for j in range(13):
        progress=((f-1722)*.077+.641*j)%1.
        theta=(.374+.292*(j%4))*(-1 if j%2 else 1)
        along=V(cos(theta),sin(theta),-.099*sin(j))
        normal=V(-sin(theta),cos(theta),0.)
        c=p+spread*(normal*(progress-.5)*1.69+F*((j*.383)%1.-.5)*.39)
        w=spread*(.00112+.00236*sin(progress*pi))
        if f<1725:w*=.65
        for side in (-1,1):
            mid=c+side*normal*w
            line(g,mid-along*spread*1.51,mid+along*spread*1.51,w*.571,
                 '090008' if inverse else 'ffe6e6',126,'log')
        if not inverse:
            g.spark(c+along*(progress-.47)*spread,w*8.,'ffd9ec',.82,3,theta,8.)


def _barrage(g,f):
    if 1722<=f<1725:
        _cuts(g,f,V(0,3,0),4.92)
        return aim(V(0,3,0),V(0,0,6),37.,0,.0)
    reverse=f>=1757
    white=1725<=f<1730
    if white:g.geom('block',V(0,2,-10),V(32,25,.1),'ffffff',126)
    else:_sky(g)
    if not reverse:
        _temple(g,f,True)
        g.geom('block',V(0,-2,-.421),V(15,2,.19),'160823',126)
        damage=smooth(1723,1730,f)
        p=V(-1.92+damage*.34,1.668+.131*sin(f*.591),2.214)
        con=_mark(g)
        a.cast(g,f/30,1,p,yaw=2.512,roll=-.18+.19*sin(.71*f)*damage,
               tilt=-.253,hands=.84,scale=1.248,stretch=1.+.118*cos(.719*f)*damage)
        if damage:
            _matte(g,con,(.002,.001,.007))
            for i in range(90):
                u=(i*.683+f*.052)%1.
                v=V(cos(i*2.4),sin(i*2.4),.21*cos(i*2.63))
                g.geom('gem',p+v*(.643+1.489*u),V(.055,.213,.061)*(1.-u),'070107',126,s.fit(v))
            _cuts(g,f,p+V(1.55,.69,1.767),5.,white)
        u=smooth(1704,1714,f)
        v=smooth(1750,1757,f)
        return aim(V(2.66-2.99*u-2.339*v,2.613-.383*u,.8),
                   V(-1.1-.582*u,-1.41,6.76+1.89*u-3.676*v),44.,.036+.015*sin(f),.354)
    p=V(1.429,2.165,2.091)
    for i in range(21):
        g.geom('log',p+V((i-9)*.272,-1.817+.061*i,-.181-i*.055),
               V(.154,1.063,.143),'5a2030',1,X(-.956))
    a.cast(g,f/30,0,p,yaw=-2.38,tilt=.081,hands=.463,roll=.04)
    q=V(-2.21,3.78,-1.427)
    con=_mark(g)
    a.cast(g,f/30,1,q,yaw=.43,roll=.22*sin(f*.62),scale=.76)
    _matte(g,con,(.002,.001,.007))
    _cuts(g,f,q+V(.477,.043,1.616),3.74)
    u=smooth(1757,1765,f)
    return aim(V(1.61-1.396*u,2.413,1.0),V(.878,1.12,5.706+1.21*u),43.,.157-.098*u,.193)


def _strike(g,f):
    _sky(g)
    if f>=1859:
        g.geom('block',V(0,-.165,0),V(26,.165,26),'730321',127)
    if f<1847:
        u=smooth(1820,1828,f)
        slip=smooth(1831,1845,f)
        q=V(.564+.381*slip,1.913-.451*slip,0)
        p=q+V(-.15-1.28*u+1.876*slip,.451+.695*u,-1.43+1.319*slip)
        a.cast(g,f/30,0,q,yaw=-.39-.68*slip,roll=.129-.545*slip,
               stretch=1.138-.424*slip,smile=.214,mouth=.361,hands=.744)
        a.cast(g,f/30,1,p,yaw=.476+1.404*slip,roll=-.457+.632*slip,
               stretch=1.026+.14*sin(f*.337),hands=.899)
        target=blend(p,q,.52)
        if f>=1828:
            energy=smooth(1828,1834,f)
            c=p+V(-.798+1.755*slip,.258,.489)
            _frost(g,f,c,.77*energy)
        return aim(target+UP*.172,V(.257+1.11*slip,.46+.223*slip,
                   20.32-15.333*u),41.5,-.283+.386*u-.263*slip,.245)
    if f<1859:
        u=smooth(1847,1859,f)
        p=V(.0,2.767-.518*u,.0)
        a.cast(g,f/30,1,p,yaw=.419-.261*u,roll=.238-.923*u,tilt=.282+.153*u,
               anger=1.,mouth=.317,hands=1.123,stretch=.951+.352*u)
        c=p+V(-.749,.209+.724*u,.459)
        _frost(g,f,c,.994)
        return aim(p+V(-.287,.316,.524),V(.239,.37,2.912-.17*u),42.6,-.184*u,.21)
    lift=smooth(1874,1885,f)
    hit=smooth(1859,1862,f)
    p=V(-.036-2.376*lift,2.889-1.288*hit-.694*lift,1.193*lift)
    q=V(.0+2.138*lift,.421+.598*lift+1.69*sin(pi*lift),-.061-2.346*lift)
    if f>=1889:p+=V(2.673,.833,-1.818)*smooth(1889,1896,f)
    a.cast(g,f/30,0,q,yaw=-.452-.795*lift,roll=-.261+.283*lift,
           tilt=-.287+.642*lift,stretch=.541+.438*lift,anger=.72,shut=1.-lift,mouth=.33)
    a.cast(g,f/30,1,p,yaw=.384+1.885*lift,roll=-.219+.177*lift,tilt=.671-.538*lift,
           stretch=1.32-.549*hit+.276*lift,hands=1.12)
    if f<1865:_frost(g,f,p+V(.244,-.56,.618),1.-smooth(1861,1865,f))
    if f>=1861:
        for i in range(28):
            d=V(cos(i*2.4),0.,sin(i*2.4))
            line(g,UP*.023,d*(1.297+.681*sin(i*1.8))+UP*.024,.018,'16000a',126,'log')
            dt=(f-1861)/30
            v=d*(2+i%9)+UP*(.982+i%5)
            loc=v*dt-UP*9.8*dt*dt
            if loc[1]>0:g.geom('stone',loc,.088,'23091b',126,Z(i+dt*12))
    if 1861<=f<1864:
        if f<1863:
            _matte(g,{},(.003,.003,.005))
            g.geom('block',V(0,.045,0),V(14,.012,14),'ffffff',126)
            for k in range(27):
                d=V(cos(k*2.4),0.,sin(k*2.4))
                line(g,d*.503+UP*.096,d*(1.46+.86*abs(sin(k*5)))+UP*.039,.051,'020103',126)
        n.impact(g,f/30,1861/30,V(0,.617,.91),'efffff',.956)
    pull=smooth(1874,1880,f)
    return aim(V(0,1.139-.412*pull+.52*(1.-hit),.0),V(-1.027-.116*pull,3.294+4.042*pull,
               4.43+3.103*pull),42.,-.087+.211*pull,.353)


def _frost(g,f,c,power):
    if power<.02:return
    for j in range(3):
        d=V(.249*cos(f*.41+j*2.4),.219*sin(f*.41+j*2.4),.177)
        n.bolt(g,f/30,c-d,c+d+UP*.174,'58ecff',.014*power,.097,j)
        g.spark(c+d,.256,'01a7ff',.74*power,1)
    n.ring(g,c,.195*power,'54eaff',Y(.55)@Z(f*.01),108)


def draw(g,f):
    """Draw one pose and return camera parameters for the stage renderer."""
    if 1512<=f<1548:return _sign(g,f)
    if 1548<=f<1566:return _teeth(g,f)
    if 1566<=f<1605:return _reveal(g,f)
    if 1704<=f<1776:return _barrage(g,f)
    if 1820<=f<1895:return _strike(g,f)
    raise ValueError(f'Outside the void shots: {f}')
