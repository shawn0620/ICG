"""Shaded spheres and force fields. All locations are in world space."""
from math import sin,cos,pi
import slime as s
from slime import V,O,X,Y,Z,line,ring,bolt,blend,smooth as ease,window
import night as n
from night import aim,bell,UP,R,F,phase
B='09bbff'
H='ff0731'
P='b325ff'
W='fffaff'

def player(g,k,j,p,**opts):
    import fighters
    if j:g.ice=p
    else:g.flame=p
    return fighters.draw(g,k/30,j,p,**opts)

def ball(g,k,p,r,c,flow=0,lit=True):
    if r<.005:return
    g.geom('orb',p,r,c,140,Y(.061*k)@Z(.022*k))
    g.spark(p,2.57*r,c,.48)
    if lit:n.light(g,p,1.11,c==B)
    if not flow:return
    for i in range(30):
        u=(k*.061+i*.38196)%1.
        a=i*2.39996+u*1.92
        d=V(cos(a),sin(a),.49*sin(i*7))
        l=u if flow>0 else 1-u
        h=abs(flow)*r
        q=p+d*(r+(l**1.44)*h*2.7)
        if i%3==0:
            g.geom('stone',q,V(.071,.132,.086)*h,'625465',1,X(u*5+i)@Z(i))
        else:
            line(g,q,q+d*(.04+.34*l)*h,.013*h,c if i%4 else W,108,'log')
        g.spark(q,h*.11,c,.53)

def cloud(g,k,p,age,size=1.,c='66657b',v=V(0.,1.,0.)):
    if age<0 or age>48:return
    for i in range(29):
        u=((i*7.213)%1.)
        t=(age/30)*(.5+.58*u)
        a=i*2.4
        q=p+(v*t+V(cos(a),.17+sin(a),sin(2.89*a))*(.23+1.1*t))*size
        g.spark(q,(.316+.941*t)*size,c if i%3 else '9e99a6',.841*(1.-ease(11,47,age)),6,a)

def wake(g,k,p,d,c,size=1.):
    d=s.unit(d)
    v=s.unit(s.np.cross(d,F) if abs(d[2])<.97 else R)
    for i in range(18):
        a=2.4*i
        tail=(k*.09+.71*i)%1
        off=size*(.53+.39*sin(i)**2)*(v*cos(a)+s.np.cross(d,v)*sin(a))
        q=p+off-tail*d*1.32*size
        line(g,q,q-d*(.22+.57*tail)*size,.014*size,c if i%3 else W,108,'log')

def impact(g,k,f,p,c,w=1.):
    n.impact(g,k/30.,f/30.,p,c,w)
    if 0<=k-f<5:
        r=(k-f)*.309+.08
        for i in range(12):
            a=i*2.39996
            d=V(cos(a),sin(a),.38*sin(a*3.06))
            line(g,p+d*r*w,p+d*(r+.63+.32*sin(i))*w,.022*w,c if i%2 else W,108,'log')
