"""Agito. The hip is the pivot, the mask looks along +Z and the right fist leads."""
from math import pi, sin, cos, sqrt
import numpy as np
import general
import slime as s

V,X,Y,Z,I=s.V,s.X,s.Y,s.Z,s.I
unit,mix,ease=s.unit,s.blend,s.smooth
IVORY,WHITE,COOL,GRAY='e6e4e0','fff9eb','c6cbd6','9093a6'
INK,BLUE,HEM='080811','131323','292a3c'

# Use the same indexed profile loader as the general. The fourth coordinate
# offsets the centre of each elliptical ring along the local forward axis.
general._profiles.update({
    'ag_mask': [(-.246,.012,.019,.223),(-.216,.091,.047,.201),
        (-.129,.195,.086,.163),(-.024,.225,.102,.144),
        (.088,.213,.087,.152),(.184,.201,.075,.139),
        (.228,.087,.041,.121),(.241,.006,.01,.109)],
    'ag_body': [(-.125,.128,.141,.0),(-.006,.274,.186,.008),
        (.161,.267,.191,.0),(.311,.291,.196,-.012),(.56,.385,.227,-.024),
        (.729,.458,.221,-.043),(.83,.406,.201,-.059),
        (.912,.187,.126,-.032),(.978,.131,.114,.0)],
    'ag_hakama': [(-.055,.112,.105,.0),(.016,.197,.179,.0),
        (.136,.269,.259,.022),(.34,.299,.277,.019),(.651,.283,.246,.0),
        (.916,.205,.216,-.01),(1.064,.146,.116,-.01)],
    'ag_sleeve': [(-.061,.045,.045,0),(.008,.106,.115,0),(.236,.166,.152,.016),
        (.579,.221,.218,.013),(.847,.193,.202,0),(.987,.129,.131,0),(1.061,.077,.073,0)],
    'ag_stripe': [(0,.002,.003,.0),(.041,.018,.012,.031),
        (.098,.029,.014,.055),(.179,.034,.014,.069),
        (.259,.028,.014,.057),(.324,.019,.012,.025),(.363,.001,.002,-.019)],
})


def tuft(r,start,delta,width,col=IVORY,depth=.69,turn=0.):
    d=V(*delta)
    r.add(start,(width,np.linalg.norm(d),width*depth),col,0,s.fit(d)@Y(turn),'general_quill')


def bar(r,a,b,w,col,k=0,z=1.,length=1.28):
    general._bar(r,a,b,w,w*z,col,k,'bead',length)


def path(r,points,radii,col,k=0):
    for i,(p,q) in enumerate(zip(points,points[1:])):
        bar(r,p,q,radii[i],col,k,length=1.58)


def rack(head,d):
    # The black antlers sweep inward in the middle and separate at the tips.
    p=[V(d*x,y,z) for x,y,z in ((.153,.116,.065),(.194,.253,.017),
        (.166,.357,-.037),(.214,.464,-.071),(.297,.573,-.043),
        (.281,.664,.004),(.324,.757,.053))]
    w=(.068,.059,.052,.043,.031,.019)
    for i,(a,b) in enumerate(zip(p,p[1:])):
        bar(head,a,b,w[i],INK,133,length=1.55)
        head.add(a,w[i]*.83,INK,133,m='gem')
        if i<5:
            # A glancing cool ridge describes the alternating twist in silhouette.
            delta=V(d*.4*sin(i*2.),0,.76)*w[i]
            bar(head,a+delta,b+delta*.74,.17*w[i],'433c4b',0)
    for i,dir in ((1,1),(2,-1),(4,1)):
        q=p[i]+V(d*dir*.083,.081,.021)
        tip=q+V(-d*.026,.132 if i==2 else .102,-.047)
        bar(head,p[i],q,.031,INK,133)
        bar(head,q,tip,.016,INK,133)
    head.add(p[-1],(.008,.048,.008),INK,133,Z(-d*.39),'thorn')


def mask(r,t,hurt):
    r.add((0,.034,-.045),(.252,.283,.244),COOL,0)
    r.add((0,-.035,-.067),(.278,.233,.198),WHITE,0)
    for i in range(13):
        x=(i-6)/6
        tuft(r,(.212*x,.105,-.042),(.166*x,.218+.096*cos(7*x+t*.86),
             -.28-.096*cos(8*x)),.083+.035*cos(5*x)**2,(COOL,IVORY,WHITE)[i%3])
    for d in (-1,1):
        for k in range(6):
            y=-.177+.058*k
            tuft(r,(d*.134,y,.15),(.204*d,.108+.015*k,-.334-.087*sin(k*2.)),
                 .083+.014*cos(k),IVORY if k%3 else COOL)
        rack(r,d)
    r.add((0,0,.002),(1.041,1.023,.977),INK,133,m='general_ag_mask')
    r.add((0,0,.014),1.,WHITE,0,m='general_ag_mask')
    # Two deep, concentric scleral cones over a shield-shaped mask.
    for d in (-1,1):
        e=r.joint((d*.145,.012,.193),Y(d*.54)@X(-.073))
        e.add((0,0,0),(.132,.128,.09),INK,133)
        for j,(radius,z) in enumerate(((.122,.014),(.092,.054),(.061,.084))):
            e.add((0,0,z),(radius,radius,.063-j*.011),IVORY if j!=1 else WHITE,0)
            general._hoop(e,(0,0,z+.031),radius*.887,GRAY,X(pi/2),weight=.8,k=0)
        e.add((0,0,.122),(.036,.034,.015),INK,133,m='gem')
        e.add((0,.001,.137),(.017,.016,.007),'ffa449' if not hurt else 'f93444',108,m='bead')
        e.add((-.006,.006,.143),.006,WHITE,7,m='bead')
        # Dark inner rim, lower jaw and broken teeth under the face plate.
        bar(r,(d*.023,-.17,.25),(d*.144,-.138,.203),.024,INK,133)
        for j in range(4):
            x=.024+.028*j
            r.add((d*x,-.174+j*.006,.265-.011*j),(.012,.023+.009*(j==2),.012),
                  IVORY,0,Z(-d*.15),'thorn')
        bar(r,(.008*d,.118,.242),(.199*d,.19,.17),.009,GRAY)
    bar(r,(0,-.107,.256),(0,.13,.25),.013,IVORY)
    return r.world((0,.008,.25))


def mantle(r,t,wind):
    r.add((0,0,0),1.,IVORY,0,m='general_ag_body')
    for d in (-1,1):
        # The dark bands wrap the curved chest and taper into the flank.
        r.add((d*.193,.628,.159),(.203,.154,.124),IVORY,0,Z(d*.207))
        for i in range(2):
            slope=d*(-pi*.5+.276-.099*i)
            r.add((.015*d,.582+.089*i,.229),(.929,1.,1.),INK,133,
                  Z(slope)@Y(d*(.644-.154*i)),m='general_ag_stripe')
        for i in range(2):
            y=.245-.168*i
            pts=[(.068*d,y-.053,.194),(.153*d,y+.043,.173),
                 (.219*d,y+.087,.135),(.287*d,y+.152,.039)]
            path(r,pts,[.012,.029,.021],INK,133)
        r.add((d*.369,.876,-.04),(.336,.214,.273),COOL,0,Z(-d*.165))
        # The ruff flows away from the face. Its lower row overlaps the arms.
        for row in range(3):
            for j in range(6):
                u=j/5.
                pitch=.031*sin(2.8*t+2*j+row)-.08*wind
                p=(d*(.04+.41*u),.784+.106*row-.114*u,.21-.13*row)
                tip=V(d*(.29+.147*u),.114+.094*row-.156*u+pitch,-.153-.088*row)
                tuft(r,p,tip,.103+.033*sin(j*1.9+row)**2,(WHITE,IVORY,COOL)[row],.81)
        for i in range(4):
            tuft(r,(d*(.312+.069*i),.84-.026*i,-.103),
                 (d*(.296-.044*i),.257-.08*i,.04+.052*i),.104,WHITE if i%2 else IVORY)
            y=.224+.146*i
            bar(r,(.223*d,y,-.11),(.064*d,y+.159,-.22),.018,BLUE,133)
        for j in range(5):
            tuft(r,(d*(.025+.064*j),.764,-.17),(.12*d,.245+.081*j,-.228-.034*j),
                 .095,IVORY if j%2 else COOL)
    r.add((0,.866,.119),(.225,.107,.118),IVORY,0)


def legs(root,t,stride,coil):
    step=sin(stride)
    root.add((0,-.109,0),(.368,.26,.28),INK,0)
    for d in (-1,1):
        kick=d*step
        thigh=V(.197*d,-.042,0)
        knee=V(d*(.284+.051*coil),-.777+.21*max(0.,kick),.056+.383*kick)
        foot=V(d*(.282+.089*coil),-1.349+.243*max(0.,kick),.435*kick)
        # Pleats are bound to each leg so a running pose can open the silhouette.
        for base,top,rad in ((knee-.096*north,thigh,1.213),(foot+.127*north,knee+.112*north,.853)):
            h=np.linalg.norm(top-base)
            leg=root.joint(base,s.fit(top-base))
            leg.add(s.O,(rad,h,rad),BLUE,0,m='general_ag_hakama')
            for i in range(9):
                a=i*2*pi/9+.14*d
                f=leg.joint(s.O,Y(a))
                f.add((0,h*.45,rad*.233),(.049,.469*h,.056),INK if i%2 else '1c1c2c',
                      0,Z(.079*sin(i)+.112*kick),'gem')
        paw=root.joint(foot,Y(d*.16)@X(.21*max(0.,-kick)))
        paw.add((0,.088,-.019),(.121,.217,.124),GRAY,0)
        paw.add((0,-.054,.076),(.123,.095,.212),IVORY,0,X(.12))
        for i in (-1,0,1):
            paw.add((.067*i,-.108,.252-.029*abs(i)),(.032,.094,.031),INK,0,X(1.78),'thorn')
        general._hoop(paw,(0,.116,.0),.153,HEM,weight=2.16,k=0)
    for i in range(3):
        general._hoop(root,(0,-.033+.038*i,.006),(.337-.011*i,.232),INK if i!=1 else HEM,
                      Z(.031*sin(i*3.)),weight=1.31,k=0)


north=V(0,1,0)


def serpent(root,t,stride,wind):
    # The spine loops behind the left shoulder and ends in a smaller snake.
    def point(u):
        a=4.71+4.91*u
        return V(-.05-1.07*sin(u*pi*.672)**2-.137*sin(a*2.)*u+.086*u*sin(t*2.23+u*4),
                 .134+1.183*u-.391*sin(u*2*pi)+.077*u*sin(t*2.51-2*u)-.087*u*wind,
                 -.149-.651*sin(pi*u)-.332*u+.086*u*cos(stride+5*u))
    p=point(0.)
    for i in range(25):
        u=(i+1)/25.
        q=point(u)
        width=.122-.052*u
        bar(root,p,q,width,IVORY,length=1.58)
        root.add(q,width*.785,IVORY,0,m='gem')
        if i%2==0:
            root.add(q,(width*.906,.012,width*.906),GRAY,0,s.fit(q-p),m='bead')
        p=q
    head=root.joint(p,Y(.39+.34*sin(1.9*t))@X(.113+.191*cos(2.61*t)))
    head.add((0,.035,.072),(.106,.098,.146),IVORY,0)
    head.add((0,.027,.163),(.089,.065,.107),WHITE,0)
    head.add((0,-.024,.166),(.082,.018,.107),INK,133,m='gem')
    head.add((0,-.043,.156),(.076,.026,.097),IVORY,0,m='gem')
    for d in (-1,1):
        head.add((d*.086,.074,.121),(.028,.028,.023),INK,133,m='gem')
        head.add((d*.095,.079,.132),.013,'ff8040',108,m='bead')
        tuft(head,(d*.052,.098,.043),(.055*d,.104,-.079),.032,IVORY)


def arm(r,t,d,step,coil,hit,swing,hurt):
    lead=d<0
    shoulder=V(d*.479,.785,-.027)
    upper=V(d*.42,-.96,-.058+.22*d*step)
    lower=V(-d*.13,-.91,.364+.213*d*step)
    if lead:
        upper=mix(upper,V(-.76,-.43,-.76),coil)
        lower=mix(lower,V(-.08,.54,.89),coil)
        upper=mix(upper,V(-.223,.092,1.),hit)
        lower=mix(lower,V(-.03,.184,1.),hit)
        upper=mix(upper,V(.27,-.51,.83),swing)
        lower=mix(lower,V(.49,-.59,.69),swing)
    else:
        upper=mix(upper,V(.56,-.38,.712),coil)
        lower=mix(lower,V(-.48,.54,.572),coil)
        upper=mix(upper,V(.436,-.64,-.689),hit)
        lower=mix(lower,V(-.113,.21,.91),hit)
    upper=unit(mix(upper,V(.87*d,-.24,.54),hurt))
    lower=unit(mix(lower,V(.16*d,-.54,.82),hurt))
    elbow=shoulder+.548*upper
    wrist=elbow+.607*lower
    r.add(shoulder,(.245,.245,.244),IVORY,0)
    r.add(elbow,(.15,.166,.164),COOL,0)
    for j,(p,v,h) in enumerate(((elbow,upper,.548),(wrist,lower,.607))):
        bone=r.joint(p,general._frame(-v,V(.078,1.,.46))@Y(d*.28))
        bone.add(s.O,(1.111,h,1.04),IVORY,0,m='general_ag_sleeve')
        for i in range(14):
            a=2.4*i
            u=(.24+.42*(i%3)/2)
            curl=sin(3.2*t+2.41*i)*.035
            tuft(bone,(.135*cos(a),u*h,.128*sin(a)),(.15*cos(a),.207+.114*j+curl,.153*sin(a)),
                 .066+.031*(i%2),(IVORY,WHITE,COOL)[i%3],.73,-a)
    paw=r.joint(wrist,general._frame(lower,V(.078,1.,.46))@Y(.291*d))
    paw.add((0,.098,0),(.142,.162,.131),IVORY,0)
    for j in (-1,0,1):
        x=.073*d*j
        paw.add((x,.199,-.023),(.059,.087,.087),WHITE,0,m='gem')
        paw.add((x,.257,.018),(.042,.081,.049),INK,0,X(.67),'thorn')
    paw.add((d*.103,.142,.08),(.071,.106,.062),IVORY,0,Z(d*.603),'gem')
    return paw.world((0,.269,0))


def draw(g,t,hip,*,yaw=0.,scale=1.,stride=0.,strike=0.,hurt=0.,bank=0.):
    """Return world-space anchors at the striking knuckles and the mask bridge."""
    if scale<=0:return dict(fist=V(*hip),face=V(*hip))
    root=s.Rig(g,V(*hip),Y(yaw)@Z(bank)*scale)
    hurt=min(1.,max(0.,hurt))
    step=sin(stride)
    coil=s.window(strike,0.,.34,.397,.68)
    hit=ease(.406,.70,strike)
    sweep=ease(.713,1.,strike)
    drive=hit*(1.-.61*sweep)
    twist=-.43*coil+.406*hit+.366*sweep-.058*step
    lean=.056+.164*coil+.223*drive-.39*hurt
    torso=root.joint(s.O,Y(twist)@X(lean)@Z(.041*step-.148*hurt-.089*coil))
    legs(root,t,stride,coil)
    serpent(root,t,stride,drive+hurt)
    mantle(torso,t,drive+hurt)
    fist=arm(torso,t,-1,step,coil,hit,sweep,hurt)
    arm(torso,t,1,step,coil,hit,sweep,hurt)
    head=torso.joint((0,1.174+.012*sin(t*3.6),.046),
                     Y(-.771*twist)@X(.041-.692*lean-.203*hurt)@Z(.148*hurt))
    face=mask(head,t,hurt)
    return dict(fist=fist,face=face)
