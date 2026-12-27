"""Final aerial sequence. f is an absolute sample on the 30 fps source clock."""
from math import cos, sin, pi, exp

import axiom as a
import general
import night as n
import slime as s
from slime import V, X, Y, Z, line, ring, smooth as ease, blend, window

R='ff1033'
B='21cafa'
W='fffaff'
VIOLET='de25ff'


def cast(g,f,j,p,**state):
    return a.cast(g,f/30.,j,p,hands=state.pop('hands',.25),**state)


def pulse(x,width):
    return exp(-(x/width)**2)


def mote(g,t,p,r,c,power=1.):
    if r<.003:return
    g.geom('orb',p,r,c,106,Y(3.1*t)@X(.71))
    g.spark(p,3.8*r,c,1.6*power)
    g.spark(p,r*1.15,W,.85*power)
    g.spark(p,.67*r,c,1.4*power,3,.0,12.)
    for j in range(2):
        ring(g,p,r*(1.13+.12*j),c,Z(j*1.85+4*t)@X(1.162),108)


def rush(g,p,d,f,c,amount,r=.65):
    if amount<.02:return
    for k in range(24):
        phase=(k*.618-f*.112)%1.
        theta=2.4*k
        off=r*(.52+.53*sin(31*k)**2)*V(0,cos(theta),sin(theta))
        start=p+off+d*(.21+phase*.55)
        line(g,start,start+d*(.15+.5*phase),(.009+.035*(k%3==0))*amount,
             c if k%4 else '1c142a',108 if k%4 else 1,'log')


def exchange(g,f):
    t=f/30.
    if f<2667:
        # Low, canted view looking past the giant's torso. A blind-side
        # attacker emerges behind the blue fighter's extended guard.
        g.setting='sky'
        dodge=ease(2646,2657,f)
        turn=ease(2660,2666,f)
        hit=pulse(f-2664,1.64)
        blue=V(-.89+1.45*dodge-2.13*turn,8.19+.28*turn,-.37*dodge)
        red=V(-2.54+1.00*dodge-1.17*turn,8.18+.47*dodge+.27*turn,-2.1+1.45*dodge)
        general.draw(g,t,V(3.4+.97*dodge,3.67,1.7),yaw=-1.45,scale=1.69,guard=.73,slash=.58)
        cast(g,f,1,blue,yaw=1.43-2.77*turn,roll=.17+.31*hit,stretch=.95-.23*hit,hands=.98)
        cast(g,f,0,red,yaw=1.04-.68*turn,roll=-.19+.45*turn,stretch=1.08-.33*hit,look=.86-.56*hit)
        n.punch(g,t,1,blue,blue+V(1.65,.34,.34),1-turn,B)
        n.impact(g,t,2663.8/30.,red+V(.55,0,.41),R,.74)
        rush(g,blue,V(2.16,0,0),f,B,hit)
        return n.aim(V(.07,8.63,-.22),V(-.5+.58*dodge,-1.35,6.22),35.,.144-.116*turn)
    if f<2684:
        slide=ease(2667,2671,f)
        hit=pulse(f-2672,1.95)
        follow=ease(2675,2684,f)
        red=V(1.43-.59*slide-.21*hit,3.57+.14*follow,0.)
        blue=V(-3.31+2.41*slide+.24*hit,3.58+.33*slide+.23*follow,.11)
        cast(g,f,1,blue,yaw=.994-.59*follow,roll=-.19+.23*follow,stretch=1.05-.21*hit,hands=1.03)
        cast(g,f,0,red,yaw=-.867-.424*follow,roll=-.146*hit+.368*follow,stretch=.91-.134*hit,smile=.23)
        n.punch(g,t,0,red,blue+V(.23,-.27,1.012),slide,R)
        n.punch(g,t,1,blue,red+V(-.33,.46,.802),ease(2671,2678,f),B)
        rush(g,blue,V(-2.,0,0),f,B,1.-slide+follow**5)
        return n.aim(V(.224-.35*follow,3.67,.32),V(-.78+.98*follow,.2,4.08-.56*slide+.52*follow),
                     37.,-.117+.22*follow)
    if f<2704:
        # Throw the smaller rival out of the bind and reveal the second threat.
        u=ease(2684,2701,f)
        spin=ease(2684,2696,f)
        fall=ease(2695,2704,f)
        red=V(-2.01-.97*spin-.83*fall,5.71-4.85*fall,-.73+.94*spin)
        blue=V(-3.31+1.61*spin+.89*u,4.54+.51*sin(pi*u),.2)
        cast(g,f,0,red,yaw=.67,roll=2.97*spin,tilt=.6,stretch=.91+.32*fall)
        cast(g,f,1,blue,yaw=-1.13+2.55*u,roll=-.44+.396*u,hands=1.1,stretch=.812+.21*u)
        general.draw(g,t,V(3.91-1.64*u,1.41,-1.43),yaw=-1.28,slash=.27+.45*u,stride=t*11.)
        rush(g,blue,V(-2.6,0.,0.),f,'79d7fb',pulse(f-2697,2.23))
        return n.aim(V(-1.18+1.75*u,4.81,-.34),V(1.93,1.48-1.9*u,6.84+.75*u),38.,-.227+.42*u)
    u=(f-2704)/9.
    p=V(-2.,.69,.3)
    cast(g,f,0,p,roll=-.52+u*.4,yaw=.39,stretch=.62+.3*u,shut=.85)
    n.impact(g,t,2704/30.,p,R,1.33)
    for k in range(52):
        theta=k*2.4
        q=p+V(cos(theta),.26+.27*sin(k),sin(theta))*(.48+u*(1.4+3.1*cos(k*4.)**2))
        g.geom('stone',q,.065+.236*sin(k)**2,'444457',109,Z(t+k)@Y(k))
        g.spark(q,.93+.5*u,'a89a91',.62,6,theta)
    return n.aim(p,V(.21,6.15+6.38*u,2.33),42.,-.18+.27*u)


def launch(g,f):
    t=f/30.
    g.setting='sky'
    if f<2813:
        lift=ease(2778,2784,f)
        flare=pulse(f-2791,2.13)
        base=V(0,12.,0.)
        p=base+V(.42-.53*lift,.18+1.95*lift+3.31*ease(2789,2796,f),1.29-1.12*lift)
        cast(g,f,1,base,yaw=-.234+.233*lift,roll=.098-.19*lift,tilt=.28-.544*lift+.15*flare,
             shut=.771*pulse(f-2793,1.75),anger=.76,look=.693,hands=.17+.88*lift,up=.095*lift,
             stretch=.87+.196*lift-.137*flare,flap=.52*lift)
        mote(g,t,p,.157+.066*flare,R)
        n.light(g,p,.546+1.81*flare)
        if f>2787:
            rad=(f-2787)*.312
            ring(g,base+V(-.12,2.17,.1),rad,'ff7587',X(1.51),108)
            n.arc(g,base+V(-.12,2.17,.1),rad,W,.46,X(1.51),48,.047)
        g.flash=.19*flare
        return n.aim(base+V(.12,.09+.916*lift,0),V(-1.06,-.97-.75*lift,4.69+2.07*lift-.61*flare),34.,.036*flare)
    if f<2826:
        u=ease(2813,2824,f)
        base=V(0,6.,0)
        b=cast(g,f,0,base,yaw=-.33,tilt=-.14,anger=.79-.668*u,look=.93-.733*u,
               mouth=.096+.18*u,smile=.34-.32*u,up=.097)
        eye=b.world((.329,.042,.99))
        g.spark(eye+V(.021,.026,.005),.058,R,1.09)
        return n.aim(eye,V(-.18,-.061,.65+.55*u),35.,.31)
    head=general.draw(g,t,V(0.,6.,0.),yaw=-.63,slash=.239+.131*(f-2826),stride=2.)['face']
    return n.aim(head,V(.8,1.96,4.39),35.,.157)


def pursuit(g,f):
    # Street canyon. Look steeply upward as the second pole hooks past the
    # near side of the lens and recedes. Keep the first pole in silhouette.
    t=f/30.
    u=(f-2862)/44.
    p=V(-1.22+.36*u,13.24,-15.6)
    mote(g,t,p,.187,R)
    blue=V(0.,1.65,0.)+V(1.9,2.7,-3.32)
    if f>=2877:
        turn=(f-2877)/32.
        pos=blend(blue,p,turn**.792)+V(-4.33*sin(pi*turn),-2.64*sin(pi*turn),0.)
        mote(g,t,pos,.347,B)
        g.spark(pos,1.5,B,.44)
        n.light(g,pos,1.05,True)
    cast(g,f,1,V(-.61,10.68+1.15*u,-16.1),scale=.295,yaw=.34,tilt=-.356,stretch=1.08)
    general.draw(g,t,V(6.09-4.37*u,8.31+1.31*u,-14.33),yaw=-1.31,scale=.59,slash=.37+.367*u)
    return n.aim(V(0.,10.61+.31*u,-15.),V(.035, -8.84,15.14-.62*u),47.5,.023*sin(pi*u))


def orbit(f):
    u=ease(2977,3002,f)
    angle=(f-2978)*.548
    reach=(1.-ease(2995,3002,f))*(2.46+.47*sin(u*pi))
    return V(cos(angle)*reach,.073*sin(angle),sin(angle)*reach*.621),V(0,-.87+2.619*u,.341)


def fusion(g,f):
    t=f/30.
    g.setting='sky'
    base=V(0.,13.,0.)
    wide=ease(2965,2986,f)
    charge=ease(2949,2962,f)
    hit=ease(3001,3005,f)
    cast(g,f,1,base,yaw=-.216-.066*charge,tilt=-.148-.14*wide,smile=.29+.55*charge,
         anger=.81,look=.873-.215*wide,stretch=.953+.089*wide-.213*hit,flap=.85*wide,hands=.296-.31*wide)
    if f<2975:
        eye=base+V(.118-.063*charge,-.082,.895)
        g.spark(eye,.212+.036*sin(1.02*f),B,1.36)
        g.spark(eye,.074,W,1.065,3,.09,6.22)
        n.light(g,eye,.898,True)
    if 2975<=f<3002.5:
        for sign,col in ((-1.,R),(1.,B)):
            delta,h=orbit(f)
            p=base+h+sign*delta
            mote(g,t,p,.167+.076*ease(2998,3002,f),col)
            prev=p
            for i in range(1,8):
                d,h=orbit(f-.114*i)
                q=base+h+sign*d
                line(g,q,prev,(8-i)*.0136,col,108,'log')
                prev=q
    if f>=3001.55:
        age=f-3001.55
        o=base+V(0.,1.749,.35)
        wave=ease(.16,6.9,age)
        n.light(g,o,2.9)
        if age>1.2:g.setting='black'
        g.flash=.599*ease(1.,6.8,age)-.173*ease(10.,21.,age)
        g.spark(o,3.12+wave*6.,'be45ff',2.19)
        g.spark(o,1.15,VIOLET,2.83,3,0.,21.)
        g.geom('orb',o,.194+wave*6.19,'f0dfff',133)
        for j in range(28):
            theta=j*2.39996+.041*age
            d=V(cos(theta),sin(theta),.067*cos(j))
            q=o+d*(.12+wave*(5.72+.47*sin(4.5*j)))
            g.geom('orb',q,(.169+wave*.69),'ab13ff',108)
            g.spark(q,1.51,'e018ff',1.42)
        # Fine debris stays in front of the luminous shell at the whiteout.
        for i in range(63):
            th=i*2.4+.017*age
            d=V(cos(th),sin(th),0.)
            centre=o+V(-1.74*wave,-1.88*wave,6.58*wave)
            dist=(.27+.763*(i*.732%1.))*(.79+.093*age)
            p=centre+d*dist
            if i%3:
                line(g,p,p+d*(.33+.418*sin(7*i)**2),.008+.014*(i%4==0),'742caa',133)
            else:
                g.geom('stone',p,V(.034,.076,.046)*(.4+sin(i)**2),'2c113b',133,Z(th)@X(age*.395+i))
        ring(g,centre,.21+age*.254,'da67ff',Z(t)@X(.219),108)
    return n.aim(base+V(0.,.135+.38*wide,0),V(-.69-1.77*wide,-.51-.82*wide,2.89+6.52*wide+.52*hit),35.5)


def draw(g,f):
    if f<2713:return exchange(g,f)
    if f<2829:return launch(g,f)
    if f<2906:return pursuit(g,f)
    return fusion(g,f)
