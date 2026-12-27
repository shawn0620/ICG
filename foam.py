"""Foam on the blue vortex. Local forward = -X."""
from math import sin,cos,pi,atan2
import numpy as np
import sys
s=sys.modules.get('slime') or sys.modules['__main__']
if __name__ != '__main__' and not hasattr(s,'Rig'):
    import slime as s
V,X,Y,Z,I,O=s.V,s.X,s.Y,s.Z,s.I,s.O
fit,unit,blend,ease,window=s.fit,s.unit,s.blend,s.smooth,s.window
SILVER='cce7ff'
WHITE='f3ffff'
ICE='78ccff'
BLUE='336bca'
INK='101939'
GOLD='f6c467'
AQUA='45faff'

PROFILES={
'whead':[(-.794,-.073,.041,.066),(-.721,-.072,.103,.134),(-.496,-.036,.129,.157),(-.34,.049,.199,.228),(-.226,.045,.309,.323),(.015,.037,.383,.371),(.226,.023,.329,.319),(.351,-.01,.171,.232),(.412,.02,.014,.013)],
'wfur':[(-.11,0,.05,.04),(.05,0,.48,.462),(.31,.015,.55,.47),(.69,.089,.327,.264),(.94,.27,.08,.063),(1.,.32,.007,.007)],
'wear':[(-.08,0,.051,.04),(.0,0,.158,.132),(.41,.003,.14,.085),(.75,.021,.072,.046),(1.,.063,.005,.005)]}
def loft(rows):
    m,n=5*(len(rows)-1),32
    ctrl=np.array(rows)
    diff=np.gradient(ctrl,axis=0)
    a=np.linspace(0,len(rows)-1,m+1)
    j=np.minimum(len(rows)-2,a.astype(int))
    u=(a-j).reshape(-1,1)
    x,y,ry,rz=((1.-u)**2*((1.+2*u)*ctrl[j]+u*diff[j])+u**2*((3.-2*u)*ctrl[j+1]+(u-1.)*diff[j+1])).T[:,:,None]
    th=np.arange(n+1)[None,:]*2*pi/n
    vertices=np.stack([x+0.*th,y+np.cos(th)*ry,np.sin(th)*rz],-1)
    dx,dtheta=np.gradient(vertices,axis=(0,1))
    dtheta[:,0]=dtheta[:,-1]=.5*(vertices[:,1]-vertices[:,-2])
    normal=np.cross(dtheta,dx)
    normal/=np.maximum(.00001,np.linalg.norm(normal,axis=2,keepdims=True))
    idx=(np.arange(m)[:,None]*(n+1)+np.arange(n)).reshape(-1,1)+[0,1,n+1,1,n+2,n+1]
    return np.dstack([vertices,normal]).astype('f'),idx.astype('i')

SURFACE="""
    if(k>=91 && k<=94){
        float rim=pow(1.-max(.0,dot(v,n)),2.35);
        float light=dot(n,normalize(vec3(-.45,.81,.43)));
        float silver=smoothstep(-.14,.11,light)*(.59+.41*sh);
        float comb=sin(q.x*15.+q.y*65.+q.z*25.);
        if(k==91){
            h=C*mix(vec3(.32,.455,.735),vec3(.81,.911,.98),.18+.82*silver);
            h+=vec3(.04,.225,.39)*rim+vec3(.38,.24,.13)*rim*max(.0,n.y);
            float crest=fb(P.xy*3.677+P.z*2.97+vec2(-6.21*t,3.91*t));
            float foamEdge=smoothstep(.52,.78,crest);
            h=mix(h,h*vec3(.14,.77,1.135),.38*(1.-foamEdge));
            h+=.21*vec3(.33,.98,1.09)*foamEdge*(rim+.32)+.015*comb*C;
        }
        if(k==92)h=C*mix(vec3(.43,.54,.91),vec3(.835,1.,1.),.4+.6*silver)+rim*vec3(.026,.16,.29);
        if(k==93)h=C*vec3(1.,1.28,1.44)+vec3(.175,.51,.65)*rim;
        if(k==94)h=C*(.22+silver*.77)+vec3(.73,.58,.18)*pow(max(light,.0),9.)+vec3(.37,.16,.06)*rim;
    }
"""
def install():
    if SURFACE in s.FRAG:return
    old=s.geometry
    s.geometry=lambda name:loft(PROFILES[name]) if name in PROFILES else old(name)
    mark='    pixel=vec4(h,1);'
    assert mark in s.FRAG
    s.FRAG=s.FRAG.replace(mark,SURFACE+mark)

def long(r,start,end,w,c=SILVER,k=91,depth=1.):
    a=V(*start);b=V(*end);d=b-a
    r.add((a+b)*.5,(w,np.linalg.norm(d)*.586,w*depth),c,k,fit(d))
def lock(r,base,delta,w,c=WHITE,k=91):
    a=V(*delta)
    forward=unit(a)
    side=unit(np.cross(forward,V(0,1,0)))
    up=np.cross(side,forward)
    r.add(base,(np.linalg.norm(a),w,.68*w),c,k,np.array([forward,up,side]).T,'wfur')

def face(r,openjaw,lift,t):
    r.add(O,1.,WHITE,91,I,'whead')
    r.add((-.744,-.023,0),(.096,.074,.119),INK,92,Z(-.03),'gem')
    r.add((-.782,.026,.021),(.046,.011,.064),'8eafd4',91)
    # The upper and lower fangs move with their respective jaws.
    jaw=r.joint((-.229,-.125,0),Z(.052+.59*openjaw))
    long(jaw,(.02,.0,0),(-.47,-.047,0),.077,WHITE,91,1.49)
    long(jaw,(.0,.042,.0),(-.452,.014,0),.052,'331c49',92,2.31)
    long(jaw,(-.184,.063,0),(-.368,.04,0),.036,'e67e9c',92,1.76)
    for d in (-1,1):
        long(r,(-.728,-.152,d*.067),(-.267,-.122,d*.189),.019,INK,92,1.78)
        if openjaw>.13:
            r.add((-.606,-.189,.091*d),(.038,.077,.024),WHITE,91,Z(3.),'thorn')
            jaw.add((-.37,.07,.086*d),(.025,.072,.017),WHITE,91,Z(.38),'thorn')
        # Pointed ears with a thick outer rim and a recessed sapphire interior.
        er=r.joint((.042,.261,.227*d),X(.27*d)@Z(1.33-.18*lift+.05*cos(t*7+d)))
        er.add(O,(.457,1.,1.),SILVER,91,I,'wear')
        er.add((.013,.034,.019*d),(.353,.713,.89),'263e78',92,I,'wear')
        er.add((.057,.102,.041*d),(.241,.334,.536),ICE,91,I,'wear')
        # Eyelids, iris, pupil and specular pin follow one socket tangent.
        eye=r.joint((-.284,.079,.27*d),Y(-d*.65)@Z(-.025))
        eye.add(O,(.147,.072,.035),INK,92,Z(.354),'gem')
        eye.add((-.01,-.006,.027*d),(.11,.045,.023),AQUA,93,Z(.354))
        eye.add((-.033,-.008,.049*d),(.027,.043,.009),INK,92,Z(.118))
        eye.add((-.052,.013,.058*d),(.013,.013,.01),WHITE,93)
        lock(eye,(.021,.066,.011*d),(.19,.064,.02*d),.071,BLUE,92)
        long(eye,(-.139,-.015,.035*d),(.07,.075,.025*d),.013,INK,92)
        for j in range(3):
            lock(r,(-.164+.056*j,.012-.069*j,.328*d),(.398+.038*j,-.016-.113*j,.108*d),.155,WHITE if j!=1 else ICE)
        r.add((-.119,-.037,d*.363),(.082,.015,.018),BLUE,92,Z(-.33))
        r.add((-.052,-.084,d*.368),(.041,.011,.018),BLUE,92,Z(-.33))
    # Frost diamond and swept V markings on the forehead.
    r.add((-.313,.225,0),(.034,.126,.076),BLUE,92,Z(-.598),'shard')
    r.add((-.338,.236,0),(.028,.087,.049),AQUA,93,Z(-.598),'shard')
    for d in (-1,1):
        long(r,(-.309,.195,0),(-.112,.321,.187*d),.024,ICE)
        long(r,(-.313,.18,0),(-.156,.28,.168*d),.009,BLUE,92)

def watercrest(g,t,power,head,axis):
    '''The top of the original breaking wave, constrained to the same spiral.'''
    sec=s.output_time(t)
    swell=window(sec,22.845,23.15,24.077,24.274)
    if swell < .009:
        return
    press=s.pressure_centre(sec)
    push=window(sec,23.636,23.84,23.906,24.102)
    rise=ease(22.92,23.251,sec)
    curl=sec-23.26
    u=min(.555+.028*sin(curl*7.6)-.029*(press[0]+5.)+.029*push,head*.97)
    inner=axis(u)
    # Lift out of the spray. Bow to the contact point as the blue side pushes.
    root=inner+V(-.19-.49*rise-.223*push,.396-.491*rise+.126*cos(7.3*curl)-.186*push,
                  .147+1.276*rise)*swell
    delta=press-root
    yaw=.177+.122*rise-.061*push
    pitch=.78*atan2(-delta[1],-delta[0])-.49*(1.-rise)
    size=swell*(1.569+.161*push)
    r=s.Rig(g,root,Y(yaw)@Z(pitch)*size)
    # Sweep the mane back into the same vortex. Recede into dark water at the base.
    long(r,(.095,.017,0),(.771,-.07,-.248),.379,'4996ea',91)
    for side in (-1,1):
        for j in range(6):
            v=j*.2
            a=.06*sin(7.5*curl-2.47*v+side)
            lock(r,(.059+.136*v,.292-.586*v,.183*side),
                 (.546+.25*sin(pi*v)+a,.284-.541*v+a,.137*side-.147),
                 .267+.028*sin(pi*v),('bcfbff','8adfff','38adf2')[j%3])
        for j in range(3):
            lock(r,(.356,.23-.19*j,.261*side),(.81,.316-.32*j+.11*cos(7*curl+3*j),-.32),
                 .25,('e5ffff','58cfff','2676da')[j])
    face(r,.277+.572*ease(23.09,23.245,sec)+.145*sin(18.*curl),1.-push,t)
    snout=r.world((-.697,-.187,.0))
    lip=axis(min(.899,head))
    # Foam follows the existing water stream, stopping before its pressure front.
    k=power*swell*ease(23.109,23.27,sec)
    if k>.017:
        for i in range(19):
            v=(i*.618+sec*3.6)%1.
            a=2.4*i+sec*4.91
            p=blend(snout,lip,v)+V(.015,.138*cos(a),.158*sin(a))*sin(pi*v)
            w=k*(.022+.041*v)
            g.geom('bead',p,(w,w*3.1,w),('c1ffff','39cfff')[i%2],63,fit(lip-snout))
            g.spark(p,w*3.01,ICE,.683)
