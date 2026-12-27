"""Street reversal. Contact points and eyelines use original 30 Hz film positions."""
from math import sin,cos,pi
from night import V,UP,F,R,aim,smooth,window,bell,phase,blend,line,arc,ring,bolt,X,Y,Z
from opening import actor,speed,smoke,n,s,B,H
import general

def flare(g,f,p,d,c,w=1.):
    t=f/30
    side=s.unit(V(-d[1],d[0],.07))
    for i in range(12):
        a=i*2.399+f*.013
        q=p
        for j in range(1,5):
            k=j*.25
            v=p+(-d*(1.67+.491*sin(a))*k+(side*cos(a)+F*sin(a))*k*(.54+.18*sin(i+f*.53+j*2.3)))*w
            line(g,q,v,.087*w*(1.1-k),c,108,'log')
            q=v
    g.spark(p,.841*w,c,.894)
    g.spark(p,.091*w,'ffffff',1.18,3,.011,13.)
    n.light(g,p,1.1,c==B)

def midnight(g,f,root):
    age=f-2224.
    strength=window(age,-3.9,.04,13.6,24.1)
    if strength<.01:return
    for i in range(13):
        h=i*pi*2./13.+.107*sin(i*1.28)
        d=V(cos(h),sin(h),.26*cos(i*.713))
        side=V(-d[1],d[0],0)
        p=root
        for j in range(1,9):
            a=j/8
            wobble=sin(j*2.739+i+f*.184)*.246
            q=root+strength*((a*(2.38+sin(i*7.)+.064*age))*d+side*wobble)
            w=(1.14-a)*strength
            line(g,p,q,.086*w,'fb0026',108,'log')
            line(g,p+F*.067*w,q+F*.067*w,.055*w,'070309',133,'log')
            if j in (2,5):
                bolt(g,f/30,q,q+side*.354+d*.668,'ff162d',.016*w,.238,i)
            p=q
    g.spark(root,1.773,'db0d2c',.765)
    g.flash=.763*bell(f,2224.5,.78)+.843*bell(f,2245.5,1.19)

def draw(g,f):
    t=f/30
    if f<2139:
        g.setting='street'
        lunge=smooth(2079,2089,f)
        fire=smooth(2102,2109,f)
        fly=smooth(2107,2128,f)
        b=V(1.356-.699*lunge-1.591*fire,.987+.081*cos(.5*f)+.215*lunge,.477-.714*fly)
        r=V(-1.516+.447*lunge-.433*fire-3.03*fly,1.21-.325*bell(f,2093,6.)+1.342*sin(pi*fly)-.368*fly,.413-11.783*fly)
        actor(g,f,1,b,yaw=-.42-.669*lunge-.853*fly,roll=.11-.22*lunge+.488*fire,stretch=.951+.118*fire,look=.471,mouth=.183)
        actor(g,f,0,r,yaw=.719,stretch=1.-.24*bell(f,2087,2.)-.243*bell(f,2128,2.1),roll=-.349*lunge-6.17*fly,shut=.594*fire)
        focal=blend(b,r,.539)+V(0,.071,.476)
        if f<2084:
            p=b+V(-.514,-.022,.673)
            n.seed(g,t,p,.201,B)
            flare(g,f,p,V(-.137,1.,.05),B,.677)
            return aim(b+V(-.266,.07,.412),V(-.358,.431,1.692+.05*lunge),34.,-.131)
        if f<2106:
            for j,stamp in enumerate((2086,2092,2099,2105)):
                u=window(f,stamp-3.7,stamp-.14,stamp+.84,stamp+3.6)
                if u<.012:continue
                p=focal+V(-.444*u,.274*sin(j*3.94),.219*u)
                n.seed(g,t,p,.255*u,B)
                flare(g,f,p,-R,B,u*.67)
                n.impact(g,t,stamp/30,p,B,.758)
            if f<2097:return aim(focal,V(-1.234,.413,3.213+.238*cos(f*.55)),42.2,.134)
            return aim(focal,V(1.076,-.275,3.54),43.8,-.092)
        velocity=s.unit(r-b)
        if f<2120:
            p=blend(b,r,smooth(2105,2110,f))
            n.seed(g,t,p,.546,B)
            n.trail(g,t,p,velocity,B,1.913)
            flare(g,f,p,velocity,B,1.)
            speed(g,f,p,velocity,B)
        n.impact(g,t,2106/30,focal,B,1.328)
        n.crater(g,t,-4.516,-11.37,2128/30,1.274)
        n.splinters(g,t,2128/30.,r,.891,'dfd5c7',48)
        smoke(g,r+V(-.46,-.35,0),max(0.,(f-2127)/15.),V(-1.,.2,0),1.245)
        if f<2116:
            return aim(b+V(-1.23,.041,-.188),V(-1.42,.671,5.889),47.,-.128)
        return aim(r+UP*.167,V(2.073,.331,5.17+fly*2.37),41.2,.058)
    g.setting='street'
    if f<2204:
        prepare=smooth(2151,2169,f)
        race=smooth(2168,2183,f)
        roll=smooth(2183,2201,f)
        b=V(.676,1.273,.324)
        r=V(-3.457-2.138*roll,1.234+1.228*sin(pi*roll),-2.73)
        actor(g,f,1,b,yaw=-.331-.57*prepare,roll=.195-.268*prepare,look=.58,mouth=.035)
        actor(g,f,0,r,yaw=.829,roll=-1.573*roll,shut=roll*.716)
        raised=b+V(-.579+.168*prepare,.283-.233*prepare,.788)
        p=blend(raised,r+V(.222,.073,.729),race)
        size=.173+.13*prepare+.12*bell(f,2184,3.)
        n.seed(g,t,p,size,'ff0823')
        n.light(g,p,1.476)
        if f>2168.35:
            n.beam(g,t,raised,p,H,.276)
            n.trail(g,t,p,s.unit(r-b),H,1.288)
        n.impact(g,t,2184/30,p,'ff1724',1.659)
        n.splinters(g,t,2184/30,p,1.072,H,60)
        if f<2168:return aim(b+V(-.343,-.013,.2),V(-.659,3.606-2.977*prepare,3.512-.71*prepare),40.,.16-.241*prepare)
        if f<2177:return aim(raised,V(.238,.173,2.544),36.6,-.135)
        g.flash=.761*bell(f,2184.,1.91)
        return aim(r+V(.17,.246,.08),V(-.643,.24+roll,4.865+roll*2.083),41.,.226-.44*roll)
    if f>=2253:
        g.setting='black'
        center=V(0,2.,0.)
        fade=smooth(2253,2264,f)
        general._wheel(s.Rig(g,center,X(1.856)),.3+.786*smooth(2254,2265,f))
        g.spark(center+UP*.971,.873,'cde3ff',.685*fade)
        g.flash=.692*(1.-fade)
        return aim(center,V(.014,.023,3.63-.359*fade),34.1,.01)
    g.setting='black' if f<2244 else 'air'
    grow=smooth(2204,2212,f)
    hit=smooth(2213,2224,f)
    recoil=smooth(2226,2247,f)
    b=V(2.584-1.736*hit+.197*recoil,3.68-.471*hit,.137)
    r=V(-.852-4.516*recoil,3.21+1.852*recoil,.021-.697*recoil)
    actor(g,f,1,b,yaw=-.825,stretch=.88+.189*hit,roll=.236*hit-.144,look=.496,mouth=.167)
    actor(g,f,0,r,yaw=.84,stretch=.956-.292*bell(f,2225,4.),roll=-.586*hit-1.487*recoil,shut=.743*hit)
    p=blend(b,r,.534)+F*.593
    if f<2225:
        q=blend(b+V(-.571,-.12,.534),p,hit)
        n.seed(g,t,q,.257,B)
        flare(g,f,q,-R,B,.637)
    midnight(g,f,V(.027,3.271,.711))
    n.splinters(g,t,2224/30,p,1.26,H,61)
    if f<2211:return aim(b+V(-.398,.0,.461),V(-.296,.156,2.515),38.6,-.145)
    if f<2219:return aim(p,V(1.971,.123,5.47-1.368*hit),41.,.213)
    if f>=2244:
        n.trail(g,t,r,-R,H,2.)
        return aim((r+b)*.5,V(-3.246,5.661,6.5),48.,.176)
    return aim(p,V(-.683,1.-hit+.62*recoil,3.361+4.277*recoil),43.6,-.168+.231*recoil)
