"""Violet breach. A self-contained city on the fractional 1092..1112 clock."""
from functools import lru_cache
from math import sin, cos, exp, pi, sqrt
import slime as s
from night import V, X, Y, Z, R, UP, I, aim, line, smooth, arc, bolt, ring, light

VIOLET = 'a60aff'
RIM = 'ed7eff'
WHITE = 'fff1ff'
GLASS = ('334957','243d52','32374c','293752','495764','2a455b')
STEP = 3.91
SPEED = 12.98


def floorline(x):
    return 4.37-.051*x


def where(x):
    return V(x,floorline(x),0.)


def box(g,p,w,h,d,c,k=131,rot=I):
    g.geom('block',p,V(w,h,d),c,k,rot)


@lru_cache(None)
def district():
    """Fixed skyline, roads, utility decks and concrete bridge abutments."""
    g=s.Scene()
    box(g,V(0,-.17,0),37,.167,33,'202a37',132)
    for side in (-1,1):
        for z in (5.05,8.87):
            box(g,V(0,.087,side*z),32,.087,.246,'8d949c',132)
        for i in range(-20,20):
            box(g,V(i*1.54,.021,side*6.89),.428,.015,.036,'ffd699',132)
        for i in range(-4,5):
            x=(i+.5)*STEP
            for k in range(7):
                box(g,V(x,.021,side*(5.63+.411*k)),.571,.015,.104,'e3e1df',132)
        for j in range(3):
            for i in range(-8,9):
                code=17*i+53*j+side*7
                x=i*3.77+.37*sin(code)
                z=side*(11.04+4.12*j+.439*cos(2.13*code))
                h=(2.86+((code*.4846)%1)*6.8)*(1+.31*j)
                if side>0 and j==0:
                    h*=.495
                w=1.237+.367*(.377*code%1)
                tint=GLASS[code%6]
                box(g,V(x,h/2,z),w,h/2,1.535,tint)
                box(g,V(x,h,z),w+.04,.069,1.58,'8f9398')
                box(g,V(x+.27,h+.229,z-.184),.629,.188,.821,'565967')
                if j==0:
                    for k in [-1,1]:
                        box(g,V(x+.761*w*k,h*.5,z-side*1.552),.038,h*.5,.033,'8399b2',133)
                    if i%2:
                        box(g,V(x-.83,h+.644,z),.019,.659,.019,'868693',133)
                        for l in (-1,0,1):
                            box(g,V(x,h+.447,z-.184+l*.498),.577,.028,.119,'273144',133)
                    else:
                        for l in range(1,6):
                            box(g,V(x,h*l/6,z),w+.034,.052,1.56,'8a909b',133)
        for j in (-2,-1,1,2):
            x=side*(18.39+.776*sin(j))
            z=j*4.196
            h=5.36+2.141*cos(4.56*j+side)
            box(g,V(x,h*.5,z),1.766,h*.5,1.315,'495968')
            box(g,V(x,h+.093,z),1.812,.093,1.38,'919594')
    return g


def ashes(g,x,z,y,age,code):
    """Glazing and concrete follow separate ballistic paths; dust lingers."""
    side=1 if z>0 else -1
    source=V(x,y,side*1.26)
    # Sparks escape through the fresh cut before the cap has fully tipped.
    if age<.46:
        strength=smooth(.46,.053,age)
        for i in range(14):
            k=i*2.39+code
            v=V(.39+.69*cos(k),.74+.42*sin(k),side*(.48+.395*sin(k*4.1)))
            q=source+v*(.64+10.15*age)
            line(g,q,q+v*(.238+.593*strength),.023*strength,
                 'ffd289' if i%3 else WHITE,133,'log')
            g.spark(q,.152,'ffb451',strength*1.384)
        g.spark(source+UP,1.739,'ff864d',1.41*strength)
    for j in range(31):
        k=code*8.37+2.39996*j
        dt=age-.102*((.63*j)%1)
        if dt<=0:
            continue
        rise=4.72*sin(k*.711)
        vel=V(.726+3.592*cos(k),rise,side*(2.74+2.01*sin(1.37*k)))
        o=source+V(1.082*sin(3*k),.91*cos(k),.183*sin(k))
        # Collision with asphalt. The largest plates skid a little on contact.
        stop=(rise+sqrt(rise*rise+2*9.81*float(o[1])))/9.81
        fall=min(dt,stop)
        q=o+vel*fall-UP*(4.905*fall*fall)
        rest=smooth(stop,stop+.224,dt)
        q+=V(vel[0]*.102,0,vel[2]*.083)*rest
        q[1]=max(q[1],.068)
        rot=Y(2*k+fall*5.2)@X((k+fall*7.01)*(1-rest))
        if j<11:
            size=.213+.149*cos(k*3.18)
            box(g,q,size,.023,size*1.48,'9ae1ff' if j%3 else 'e6faff',133,rot)
        elif j<19:
            box(g,q,.13+.081*sin(k),.072,.143,'5f6471',109,rot)
        else:
            g.spark(q,.063+.028*sin(k),RIM if j%2 else 'ffbf6c',
                    1.633*exp(-dt*2.16),3,k,3.62)
    for j in range(19):
        k=2.399*j+code
        t=age-(j%5)*.063
        if t<=0:continue
        lift=.83+.379*cos(k)
        q=source+V(.42+1.12*cos(k),-.34+.685*sin(1.54*k),side*(.54+.421*sin(k)))*(1-exp(-2.81*t))*2.26
        q[1]+=t*lift
        g.spark(q,(.421+1.224*min(t,1.63))*(1.11+.462*sin(k)),
                ('ae9bb2','242131','50405f','88798b')[j%4],
                (.58+.24*sin(k*3))*smooth(3.57,1.31,t),6,k)
    if age>.583:
        impact=age-.583
        for i in range(13):
            k=code+2.39*i
            p=V(x+1.84*sin(k),.37+.611*impact,side*(3.73+.947*cos(k*3)+1.03*impact))
            g.spark(p,(.259+2.11*min(1.33,impact))*(1+.296*cos(k)),
                    'c6b9b2' if i%3 else '70778a',.572*smooth(3.1,1.41,impact),6,k)


def office(g,x,side,code,time):
    """Separate foundation, middle floors and an independently tipping roof."""
    z=side*(2.063+.209*sin(code*2.43))
    w=1.322+.148*sin(3.79*code)
    d=1.286+.086*cos(code)
    y=floorline(x)
    foot=y-1.354-.283*cos(1.87*code)
    h=7.436+2.743*(code*.713%1)+.36*sin(code*.31)
    crown=y+1.096
    tint=GLASS[code%6]
    age=time-(x-w-1.912+15.54)/SPEED
    cut=smooth(0,.074,age)
    # The lower attachment does not rotate with the sheared upper mass.
    box(g,V(x,foot/2,z),w,foot/2,d,tint)
    box(g,V(x,foot,z),w+.062,.067,d+.062,'7f8389')
    box(g,V(x,.229,z),w+.037,.218,d+.033,'3a3b46')
    for j in (-1,1):
        box(g,V(x+j*(w-.124),foot*.5,z-side*d),.057,foot*.5,.064,'6c8298',133)

    for j in range(3):
        span=(crown-foot)/3.
        dt=max(0,age-.041*j)
        travel=min(.958,dt)
        a=1.097*code+j*3.13
        q=V(x+(.433+1.76*cos(a))*travel,
            max(.173+.18*j,foot+(j+.5)*span+(.764+2.44*sin(a))*dt-5.38*dt*dt),
            z+side*(1.664+.692*j+.57*cos(a))*travel)
        turn=Y(.319*travel*cos(a))@X(side*1.217*travel*(1.-smooth(.61,1.16,dt)))@Z(.591*travel*sin(a))
        # Facade bands leave the building separately from the concrete slabs.
        box(g,q,w,.468*span,d,tint,131,turn)
        box(g,q+turn@V(0,.44*span,0),w+.041,.048,d+.042,'97989c',131,turn)
        if 0<dt<.423:
            edge=q+turn@V(0,.462*span,-side*(d+.119))
            line(g,edge-turn@R*w,edge+turn@R*w,.042*(1.-dt/.423),RIM,133,'log')

    # Rotate about the outside edge. Clamp the transformed bounding box to
    # street level with a short rebound.
    dt=max(0.,age-.068)
    length=h-crown
    tip=smooth(.0,.679+.37*(.313*code%1),dt)
    phi=side*(1.187+.381*sin(code))*tip
    rot=Y(.582*sin(code)*tip)@X(phi)@Z(.211*cos(3.71*code)*tip)
    fall=4.905*dt*dt
    q=V(x+.489*tip*sin(code),crown-fall,z+side*d+side*.486*tip)
    q+=rot@V(0,.5*length,-side*d)
    limit=sum(abs(rot[1])*V(w,length*.5,d))
    q[1]=max(q[1],limit+.123+.174*sin(pi*smooth(.836,1.196,dt)))
    def local(dx,dy,dz,sx,sy,sz,col,k=131):
        box(g,q+rot@V(dx,dy,dz),sx,sy,sz,col,k,rot)
    local(0,0,0,w,length*.5,d,tint)
    for j in (-1,1):
        local(0,j*length*.5,0,w+.067,.074,d+.061,'919aa5')
        for sign in (-1,1):
            local(w*j,0,d*sign,.073,length*.5,.069,'8b929e',133)
    local(.211,.5*length+.224,.146,.681,.171,.526,'55616b')
    for j in (-1,0,1):
        local(.211,.5*length+.403,.146+.294*j,.597,.019,.087,'24334a',133)
    if code%3==0:
        for j in (-1,0,1):
            local(0,j*.31*length,0,w+.039,.038,d+.046,'8192a1',133)
    else:
        for j in (-1,1):
            local(j*.51*w,0,-side*d,.033,.49*length,.051,'72899d',133)
    if code%3!=1:
        local(-.844,.5*length+.846,-.45,.032,.794,.032,'afb9d3',133)
        g.spark(q+rot@V(-.844,.5*length+1.662,-.45),.106,'ff3b26',.633)
    if age<=0:return
    # Unevenly broken floor ribs, scorched beams and small pockets of fire.
    for j in range(13):
        k=code*3.532+j*2.39
        q=V(x+.997*cos(k),foot+.247*cut,z+.98*sin(k*.716))
        box(g,q,.317,.099+.23*cut,.481,'3d3441' if j%3 else '685458',
            133,X(.89*sin(k)*cut)@Y(k)@Z(.629*cos(k)*cut))
        if j%2:
            q[1]+=.348*cut
            h=.487+.251*sin(k+age*17)
            g.spark(q,1.019*h,'ff612d',1.72*cut)
            g.spark(q+UP*h*.28,h*.391,'ffd783',1.862*cut,1)
            g.spark(q+UP*h*1.25,.343+h,'403443',.638*cut,6,k)
    for j in range(7):
        k=code+1.738*j
        o=V(x+(j-3)*.371,foot+.032,z-side*(d-.414+.321*sin(k)))
        p=o+V(0,.149+.46*(.5+.5*cos(k)),0)*cut
        a1=p+V(.127*cos(k),.226+.182*sin(k),.315*side)*cut
        line(g,o,p,.029,'282834',133,'log')
        line(g,p,a1,.027,'4a444f',133,'log')
        g.spark(a1,.102,'ffad5c',.921*exp(-age*.866))
    ashes(g,x,z,y,age,code)

def plasma(g,p,t):
    """Concentric shock cones face into the shot, with a twisting wake."""
    r=2.217+.697*smooth(.69,1.48,t)+.068*sin(t*27)
    g.geom('orb',p,r,VIOLET,106,Y(3.83*t)@Z(.427+t))
    light(g,p,2.27)
    g.spark(p-R*r,1.77*r,'a314ff',.85)
    g.spark(p+UP*.392,3.962,'b931ff',.95)
    for j in range(3):
        rot=Y(t*2.713+2.094*j)@Z(.947+sin(t*3.87+j)*.17)
        ring(g,p,r*(1.032+.042*j),RIM if j%2 else WHITE,rot,108)
    for j in range(4):
        wave=(t*2.12+j*.25)%1
        q=p+V(2.37-5.336*wave,.0,0)
        radius=.7+3.712*wave
        arc(g,q,radius,RIM if j%2 else WHITE,1.-wave,Y(pi*.5),77,.09)
    for i in range(15):
        k=i*2.4+t*1.33
        d=V(.489*sin(2*k),cos(k),sin(k))
        if i%3==1:
            bolt(g,t,p+d*1.974,p+d*3.341-R*.713,RIM,.023,.281,i)
        v=(t*2.17+.323*i)%1.
        g.spark(p+d*(1.96+.67*v)-R*(v*4.53),.137,'f8daff',1.32,3,k,4.56)
    for i in range(6):
        last=None
        for j in range(20):
            dist=1.+.908*j
            w=min(1.,max(0.,1.-j/19.-.488*smooth(1.997,2.986,t)))
            a=i*2.4-dist*.483+t*4.74
            radius=(1.462+.517*sin(7*i))*(.51+.46*w)
            q=where(p[0]-dist)+V(0,radius*cos(a),radius*sin(a))
            if last is not None and w>.013:
                line(g,last,q,(.027+.11*(i%3==1))*w,
                     ('9b35ff','cb72ff','f7ccff')[i%3],133,'log')
                g.spark(q,.66*w,'a41bff',.461*w)
            last=q


def draw(g,f):
    u=(f-1092.)/20.
    t=u*3.
    g.setting='sky'
    for mesh,rows in district().parts.items():
        g.parts.setdefault(mesh,[]).extend(rows)
    p=where(-15.54+t*SPEED)
    for i in range(7):
        for side in (-1,1):
            code=2*i+(side>0)
            x=STEP*(i-3)+side*.616+.167*sin(code)
            office(g,x,side,code,t)
    # A charred central scar and hot fractures make the route legible even
    # after the projectile has passed out of the frame.
    for i in range(38):
        x=-15.2+i*.837
        dt=(p[0]-x)/SPEED
        if dt<0:continue
        z=.096*sin(i*3.51)
        box(g,V(x,.022,z),.437,.018,1.127+.21*sin(i*2.03),'161321',133)
        end=V(x+.435,.051,z+.12*cos(2.24*i))
        line(g,V(x-.463,.051,z),end,.089,'c338ff' if dt<.71 else 'ff7e61',133,'log')
        g.spark(V(x,.31,z),1.27,'db22ff',1.631*exp(-dt*.86))
        if dt<.86:
            g.spark(end,.94,'b542ff',.571*exp(-dt*2.6))
    plasma(g,p,t)
    if u<.242:
        # Reverse dolly along the one clear lane between the two rows.
        at=p+V(.0,-.134,.0)
        return aim(at,V(7.473-2.015*u,1.523+.91*u,.31*cos(8.*u)),49.8,
                   .167-.364*smooth(0,.25,u),1.044)
    fwd=smooth(.243,.876,u)
    crane=smooth(.487,.952,u)
    focus=s.blend(p-V(.31,0,0),V(.181,2.974,.0),smooth(.454,.869,u))
    offset=V(-6.873-3.48*crane,7.218+13.109*fwd,1.512+11.113*crane)
    bank=-.584+.591*fwd
    return aim(focus,offset,45.31+.687*fwd,bank,.55)
