"""Domain geometry, jaws, slashes and material passes."""
from math import cos, sin, pi, exp
import axiom as a
import slime as s
import night as n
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
