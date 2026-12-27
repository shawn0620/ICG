"""Exterior strikes, a refracting fracture, then a push through the dome.

All cues use the original simulation clock. The camera takes over only at
existing cuts and hands back to the original collapse and impact animation.
"""
from math import sin, cos, pi, exp, sqrt
import numpy as np
import slime as s

V, unit, smooth, blend = s.V, s.unit, s.smooth, s.blend
FIRST, RAKE, THROUGH, RETURN = 898/60, 958/60, 1043/60, 1108/60
IMPACT = 19.08
NORMAL = unit(V(-.181,.131,.975))
RIGHT = unit(np.cross(V(0,1,0), NORMAL))
UP = np.cross(NORMAL,RIGHT)
ICE, EDGE, RED, HOT = '4cd6ff','ddfaff','ff1741','fff3ec'


def _surface(g,x,y,relief=.0):
    # Exponential map on the actual moving sphere. Local distances are metres.
    r=g.shell_r
    length=sqrt(x*x+y*y)
    theta=length/r
    normal=NORMAL*cos(theta)+(RIGHT*x+UP*y)*(sin(theta)/max(length,1.e-7))
    return g.boundary+normal*(r+relief)


def _stroke(g,a,b,w,c,k=108):
    if w>.0008:s.line(g,a,b,w,c,k,'log')


def _rake(g,t,impact,angle,lane,reverse,power):
    """The travelling edge descends from outside along a tilted great circle."""
    age=t-impact
    if not -.524<age<.407:return
    h=smooth(-.503,.0,age)
    fade=s.window(age,-.524,-.349,.094,.406)
    reach=.8+power*.53
    ca,sa=cos(angle),sin(angle)
    prev=None
    for j in range(26):
        f=j/25
        along=reverse*(age*10.86-f*3.169)*reach
        cross=lane+.146*sin(along*.72)
        lift=.039+(1-h)**2*(2.518+f)+f*f*.685
        a,b=along*ca-cross*sa,along*sa+cross*ca
        point=_surface(g,a,b,lift)
        normal=unit(point-g.boundary)
        w=power*fade*(1.-f)**.81
        if prev:
            p,n=prev
            _stroke(g,p,point,.071*w,RED,113)
            _stroke(g,p+n*.06*w,point+normal*.06*w,.027*w,HOT)
            if j%4==0:g.spark(point,.18*w,RED,.735*fade)
        prev=point,normal
    # A curved pressure wave sweeps across the surface from the entry point.
    if 0.<age<.358:
        size=.073+age*4.195
        for segment in range(4):
            a=angle+segment*pi*.5
            last=None
            for i in range(15):
                m=a+i*.091
                p=_surface(g,size*cos(m)*ca-(lane+size*sin(m))*sa,
                           size*cos(m)*sa+(lane+size*sin(m))*ca,.022)
                if last is not None:
                    _stroke(g,last,p,.013*power*smooth(.358,.048,age),ICE)
                last=p
    # A chip of light at the moving edge sells the depth of the arc.
    if -.11<age<.31:
        along=reverse*age*10.86*reach
        cross=lane+.146*sin(along*.72)
        hit=_surface(g,along*ca-cross*sa,along*sa+cross*ca,.072)
        g.spark(hit,.234*power,RED,fade,0)
        g.spark(hit,.136*power,HOT,fade*1.7,1,angle)
        for j in range(9):
            speed=V(-sa,ca,.21)*sin(j*2.49)*1.833+normal*(1.+.483*cos(j*4.3))
            g.launch(hit,speed,(t*2.7+j*.163)%1*.134,.027,ICE if j%3 else HOT,.943*fade,5)


def _fissure(g,t):
    """Seven persistent branching paths. Their edges peel apart at the lens."""
    growth=smooth(16.292,17.123,t)
    opening=smooth(17.227,17.825,t)
    fade=1.-smooth(17.754,17.956,t)
    if not growth or fade<.01:return
    flash=exp(-abs(t-17.045)*17.)+.489*exp(-abs(t-16.32)*15.)
    for branch in range(7):
        a=branch*2*pi/7+.29+.168*sin(branch*9.747)
        ca,sa=cos(a),sin(a)
        reach=(2.238+.712*cos(branch*3.618))*growth
        def xy(i):
            along=.012+i*.126*reach+opening*.931
            bend=(.106*sin(i*2.38+branch)+.059*sin(1.73*i))*min(i,1)*growth
            return (along*ca-bend*sa, along*sa+bend*ca)
        for i in range(8):
            x,y=xy(i)
            u,v=xy(i+1)
            width=fade*(1.-i*.089)*(.81+.128*sin(17*t-branch))
            a0=_surface(g,x,y,.024)
            a1=_surface(g,u,v,.024)
            _stroke(g,a0,a1,.034*width,'123664',7)
            _stroke(g,a0+NORMAL*.026,a1+NORMAL*.026,.017*width,ICE)
            _stroke(g,a0+NORMAL*.042,a1+NORMAL*.042,.007*width,EDGE)
            if i in (2,4,6) and growth>.19:
                reach2=growth*(.35+.116*sin(branch+i))
                direction=a+(-.942 if i==4 else .863)
                mid=_surface(g,x+reach2*cos(direction),y+reach2*sin(direction),.061)
                end=_surface(g,x+reach2*cos(direction)*1.224+.158*ca,
                             y+reach2*sin(direction)*1.224+.158*sa,.042)
                _stroke(g,a0+NORMAL*.038,mid,.011*width,ICE)
                _stroke(g,mid,end,.005*width,EDGE)
            if i in (1,3,6) and growth>.24:
                size=.103*growth*fade*(.7+.25*cos(i*branch))
                center=(a0+a1)*.5+NORMAL*(.047+opening*(.19+.147*sin(branch)))
                g.geom('shard',center,V(size*.45,size*1.33,size*.27),'57c6fa',8,
                       s.fit(a1-a0)@s.Y(i*1.161+opening*2.2))
                g.spark(center,.071*width,ICE,.489+.641*flash,1,t*.67+i)
    hub=_surface(g,0.,0.,.082)
    if flash>.01:
        g.spark(hub,.713,ICE,.868*flash)
        g.spark(hub,.264,HOT,1.832*flash,1,.405)
        g.spark(hub,.108,ICE,.733*flash,3,-.063,11.8)
    for j in range(39):
        age=t-17.032-.179*(j*.618%1)
        if not 0<age<.768:continue
        ang=2.4*j
        ray=RIGHT*cos(ang)+UP*sin(ang)
        p=hub+ray*(.126+age*(1.07+2.04*(j*.771%1)))+NORMAL*age*(1.13+sin(ang*4.)*.81)
        p[1]-=age*age*1.471
        size=(.029+.063*(j*.179%1))*smooth(.74,.338,age)*smooth(17.611,17.366,t)
        if size>.002:
            g.geom('shard',p,V(.38,1.,.235)*size,ICE,8,s.Z(ang+3.*age)@s.X(.51+j+4.8*age))


def _aim(eye,target,lens,bank,iris=1.91):
    return eye,target,lens,bank,1.,iris


def shot(g,t,blue,red,rig):
    if t<FIRST or t>=IMPACT or g.shell_r<.2:return rig
    hub=_surface(g,0.,0.)
    if t<THROUGH:
        for args in ((15.331,.68,2.196,-1,.854),(15.607,-.587,-.776,1,.883),
                     (15.852,.384,.731,-1,.88),(16.314,-.43,.0,-1,1.12),
                     (16.666,.655,.147,1,.918),(17.05,-.211,.01,-1,1.155)):
            _rake(g,t,*args)
    if t<RETURN:_fissure(g,t)
    if t<RAKE:
        f=smooth(FIRST-.12,RAKE+.112,t)
        eye=g.boundary+V(-6.09+4.146*f,4.25-2.217*f,13.758-1.639*f)
        target=blend(g.boundary,hub,.11+.377*f)
        return _aim(eye,target,43.641-2.11*f,.094-.211*f)
    if t<THROUGH:
        f=smooth(RAKE-.169,THROUGH+.091,t)
        eye=hub+V(4.829-2.157*f,1.879-1.213*f,3.721-.602*f)
        target=hub+V(.657-.291*f,-.181*(1.-f),-.348)
        return _aim(eye,target,40.514-3.321*f,-.147+.237*f,1.2)
    if t<RETURN:
        f=smooth(THROUGH-.046,18.286,t)
        target=blue+V(.006,.093,0.)
        axis=unit(hub-target)
        eye=blend(hub+axis*2.381,target+axis*3.217,f)
        eye+=V(.414,.154,-.193)*sin(f*pi)
        # Beyond the breach the shell is behind the camera. Discard just the
        # nearby glass and wire meridians that clip the lens during the push.
        for shape,k in (('orb',114),('halo',108)):
            if shape in g.parts:
                g.parts[shape]=[row for row in g.parts[shape]
                                if not (row[-1]==k and np.linalg.norm(row[9:12]-g.boundary)<.012)]
        # Track the gap opening, then let the impact register in Blue's eyes.
        g.gaze[1][0]=.054-.108*smooth(17.587,18.232,t)
        g.gaze[1][2]=.719-.183*smooth(17.763,18.207,t)
        g.mood[1][2]=.108+.208*smooth(17.764,18.171,t)
        return _aim(eye,target,31.388+5.53*f,.073-.111*f,1.234)
    return rig
