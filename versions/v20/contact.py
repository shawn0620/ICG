"""Interlocked seal, cutting field, parry and reversal."""
from power import *
from voidfight import _temple,_sky,_teeth,_cuts

def stars(g,k,center,u):
    for j in range(205):
        a=j*2.399+.004*k
        q=V(cos(a),sin(a),-.12-(j*.617)%1.)
        r=(1.51+((j*.731+.013*k)%1.)*6.4)*u
        c=('327aff','a1eaff','904bff','ffffff')[j%4]
        p=center+q*r
        g.spark(p,.023+.084*sin(j)**8,c,.71)
        line(g,p,p+q*(.048+.862*(1.-u)),.008,c,108,'log')

def seals(g,k):
    g.setting='black'
    if k<322:
        j=int(k<304)
        a=k-(286 if j else 304)
        d=2*j-1
        rise=ease(0,12,a)
        body=player(g,k,j,V(0,1.11,0),yaw=.31*d-.12*d*rise,tilt=.121-.08*rise,
                    hand=-1 if j else 1,seal=.31+.69*rise,smile=.32 if not j else .06)
        focus=blend(body['face'],body['palm'],.31)
        c=B if j else H
        for i in range(27):
            h=i*2.4+.018*k
            p=focus+V(.79*cos(h),.749*sin(h),-.98)
            g.spark(p,.539,c,.159+.137*rise)
        g.spark(body['palm']-F*.22,.317,c,.617*rise)
        return aim(focus,V(.12*d,.194-.233*rise,2.291-.37*rise),37.,.064*d)
    u=ease(322,343,k)
    blue=V(-1.83,1,0)
    red=V(1.83,1,.03)
    player(g,k,1,blue,seal=1.,hand=-1,yaw=1.148)
    player(g,k,0,red,seal=1.,yaw=-1.148)
    o=V(0,1.3,0)
    for d,center,c in [(-1,blue,B),(1,red,H)]:
        start=center+UP*.69
        r=.167+ease(322,332,k)*1.69+ease(332,349,k)*3.52
        for i in range(4):
            mat=Y(.141*d+.083*i)@X(.15+.48*i)
            ring(g,start,r*(.972+.013*i),c,mat,108)
        g.spark(start,r*1.767,c,.54)
        if d==1:
            for i in range(19):
                p=start+V(.1+(i%7)*.261,(i*.718%1.)*3.-1.5,-.38)
                v=V(.85,(-1)**i*.89,.02)*u
                line(g,p-v,p+v,.009,H,108,'log')
    stars(g,k,blue+UP*.5,.11+.89*u)
    stars(g,k+41,o-F*3.,.8+.19*u)
    for i in range(76):
        a=i*2.4+.015*k
        d=V(cos(a),sin(a),-.82)
        q=o-F*4+d*(1.25+u*2.63+1.99*sin(31*i)**2)
        g.spark(q,1.712,B if q[0]<0 else H,.12+.084*sin(i))
    # One enclosing sphere passes both roots at the same time.
    for i in range(10):
        ring(g,o,.116+u*4.631,'9ecbff',Y(.314*i+.014*k)@Z(.29),108)
    g.flash=.36*bell(k,328,1.5)
    return aim(o,V(-1.231+u*2.41,.57+3.24*u,5.614+u*6.1),41.1,-.077+.16*u,.45)

def temple(g,k):
    g.setting='black'
    if k<362:
        return _teeth(g,1548+(k-346)*1.12)
    _sky(g)
    _temple(g,1570+(k-362),True)
    u=ease(362,389,k)
    v=ease(383,418,k)
    drift=ease(390,406,k)
    slip=ease(406,425,k)
    dash=ease(423,445,k)
    red=V(3.43,6.68,.07)
    blue=V(-2.07+.73*drift+.683*slip+3.57*dash,1.92+.45*drift+.52*sin(slip*pi)+3.43*dash,
           4.16+1.24*drift-1.31*slip-2.76*dash)
    player(g,k,0,red,yaw=-.63,tilt=.13,seal=1.-v,cast=v,smile=.65)
    body=player(g,k,1,blue,yaw=2.39-.48*slip,tilt=.03+.33*dash,guard=drift*(1-dash),
                roll=.27*drift-.69*slip+.43*dash,stride=.52+slip,punch=dash)
    if k>381:
        spread=.01+ease(381,392,k)*4.84
        _cuts(g,1722+k-381,blue+V(.79,.63,-1.15),spread)
        if k>395:
            for i,cut in enumerate((402,409,418)):
                angle=(-.45,.27,-.81)[i]
                d=V(cos(angle),sin(angle),-.18)
                if abs(k-cut)<4:
                    p=blue+V(.13,.819+(.31*(k-cut)),.44)
                    line(g,p-d*4,p+d*4,.037,'fff9ff',108,'log')
                    g.spark(p,.21,H,.87,3,angle,12.)
        if k>=422:wake(g,k,blue,V(.57,.77,-.46),B,.923)
    if k<397:
        return aim(V(2.37-1.43*u,3.665+.23*u,1.45),V(-2.27,-1.5,8.69+3.69*u),48.,.101-.132*u)
    if k<424:
        return aim(blue+V(.09,.43,0),V(-1.67+1.6*slip,.38-.65*slip,3.703+.32*slip),42.,-.161+.27*slip)
    return aim(blend(blue,red,.46)+UP*.38,V(-3.29,-.39,7.27-1.97*dash),44.,.152-.155*dash)

def grapple(g,k):
    # The road axis stays horizontal. Sukuna kicks, blocks the incoming
    # straight with his raised forearm, then tumbles under the riposte.
    g.setting='black' if k<504 else 'cross'
    if k<504:
        _sky(g)
        g.geom('block',V(0,-.12,0),V(10,.12,6),'652036',127)
        _cuts(g,1723+k-445,V(0,1.7,-3.9),5.2)
        for i in range(44):
            a=i*2.399
            g.spark(V(5.6*cos(a),1.31+1.55*sin(a+k*.024),-2.8),.072,H,.81)
    g.flash=.867*bell(k,503.76,1.54)
    t=k/30.
    close=.624+.376*ease(445,457,k)
    kick=window(k,448,459,463,472)
    block=window(k,450,457,462,473)
    rise=window(k,467,478,486,495)
    straight=window(k,471,480,486,492)
    turn=ease(495,505,k)
    drive=ease(497,505,k)
    toss=ease(501,519,k)
    recovery=ease(515,529,k)
    blue=V(-3.87+3.137*close-.156*kick+.27*turn+.43*drive,1.001+.063*straight+.22*turn-.21*drive,.06)
    red=V(3.39-2.61*close-.093*kick+.14*rise+.186*turn+4.387*toss,
          1.001+.12*kick+.515*turn+1.044*sin(pi*toss)-.908*toss+.379*recovery,-.082)
    b=player(g,k,1,blue,yaw=1.479-.259*drive,tilt=.058-.14*kick+.146*straight,
             hand=-1,guard=block,punch=straight,kick=window(k,492,499,503,513),
             stride=.79*sin(k*.31),smile=.191*turn)
    r=player(g,k,0,red,yaw=-1.434+.31*rise+.69*toss-.43*recovery,tilt=.09-.21*rise-2.98*turn-1.77*toss-1.57*recovery,
             hand=1,kick=kick,guard=rise,stride=.713*sin(k*.262),hurt=window(k,498,503,514,529),shut=bell(k,502,3.))
    for stamp,h1,h2,c in [(459,r['foot'],b['guard'],H),(480,b['fist'],r['guard'],B),(501,b['foot'],red+UP*.38,B)]:
        if abs(k-stamp)<10:
            p=blend(h1,h2,.5)
            impact(g,k,stamp,p,c,.61 if stamp<500 else .91)
            if -4<k-stamp<=3:bolt(g,t,h1,h2+V(.03,.19,.14),c,.016,.093,5)
    if 469<k<491:
        p=b['fist']
        for i in range(4):
            bolt(g,t,p,b['elbow']+V(.02,.127*cos(2.*i),.113*sin(2*i)),B,.018,.062,i+5)
        g.spark(p,.32,B,.62)
    if 501<k<519:wake(g,k,red,R,B,.79)
    n.crater(g,t,5.35,0.,519/30.,.64)
    cloud(g,k,V(5.35,.216,0.),k-519,1.1)
    if k<471:
        return aim(blend(blue,red,.5)+UP*.308,V(-.662+.23*close,.13,8.83-4.68*close),42.,-.036)
    if k<490:
        return aim(blend(blue,red,.58)+UP*.59,V(-.971+.43*straight,.079,2.971),37.5,.101)
    if k<507:
        return aim(blend(blue,red,.56)+UP*.19,V(.623,-.74,5.42+1.25*drive),39.,-.115-.173*turn)
    return aim(red+V(-.478,.43,0),V(-1.35,.23+1.619*toss,5.03+.632*toss),41.,-.162+.18*toss)

def reversal(g,k):
    t=k/30.
    g.setting='street'
    pull=ease(533,556,k)
    surge=ease(551,561,k)
    recoil=ease(599,615,k)
    launch=ease(614,632,k)
    b=V(-1.43+.52*surge+.263*recoil,1.003+.23*recoil-.21*launch,0.)
    r=V(5.697-4.187*pull+.21*surge-1.158*recoil+4.95*launch,.98+.671*sin(pi*pull)+.416*launch,-.149)
    punch=window(k,604,616,623,635)
    blue=player(g,k,1,b,hand=-1,yaw=1.028+.37*recoil,cast=window(k,529,539,577,603),
                tilt=.094+.187*punch,smile=.423*surge,punch=punch,stride=.417*surge)
    red=player(g,k,0,r,yaw=-1.297+.619*surge-.374*recoil,guard=window(k,546,563,579,601),
               hurt=window(k,598,604,610,615)+ease(616,622,k),tilt=-.27*pull+.466*recoil-.68*launch,shut=bell(k,618,5.))
    if k<558:
        p=blue['palm']+V(.544,.301,.073)
        ball(g,k,p,.406*window(k,529,537,550,558),B,-1.34)
        if pull>.12:wake(g,k,r,-R,B,.67)
        if k<541:return aim(blend(blue['face'],p,.574),V(1.33,.09,2.57),36.,-.084)
        return aim(blend(r,b,.49)+UP*.42,V(-.47,.82,6.34),43.,.072)
    if k<604:
        u=ease(562,581,k)
        v=ease(583,601,k)
        p=blend(blue['palm']+V(.253,.207,.09),V(4.303,1.88,-1.11),u)+UP*.693*sin(u*pi)
        p=blend(p,r+V(.219,.49,0),v)+F*(1.04*sin(v*pi))
        ball(g,k,p,.208*window(k,556,563,600,604),H,.879)
        if k>563:wake(g,k,p,R if k<583 else -R,H,.29)
        impact(g,k,584,V(4.3,1.88,-1.11),H,.46)
        if k<580:return aim(blend(blue['face'],p,.576),V(-.86,-.27,3.56+3.13*u),39.,-.093)
        return aim(blend(r,p,.53)+UP*.23,V(.611,.332,4.08-.441*v),39.,.042)
    point=blue['fist']
    impact(g,k,600,r+UP*.52,H,.642)
    if 611<=k<632:
        strength=window(k,611,616,624,632)
        for i in range(11):
            a=i*2.399+.09*sin(i+.238*k)
            v=V(cos(a),sin(a),.223*cos(i))
            prev=point
            for m in range(1,7):
                d=m/6
                q=point+strength*d*((1.43+sin(7*i)+d)*v+V(-sin(a),cos(a),.131)*.346*sin(17*m+i+.487*k))
                for w,c,material,offset in ((.048,H,108,0.),(.031,'060211',133,.044)):
                    line(g,prev+F*offset,q+F*offset,w*strength*(1.11-d),c,material,'log')
                prev=q
        if 616<=k<618:g.flash=.534
    if k>=620:wake(g,k,r,R,H,1.17)
    if k<625:
        return aim(blend(r,b,.581)+UP*.39,V(-.193,-.16,3.74-.681*punch+2.359*launch),39.,-.127)
    return aim(r+V(-.662,.61,0),V(.93,.84,4.483),41.,-.16+.151*launch)

def draw(g,k):
    if k<346:return seals(g,k)
    if k<445:return temple(g,k)
    if k<529:return grapple(g,k)
    return reversal(g,k)
