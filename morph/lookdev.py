import sys,time,numpy as np
from PIL import Image
import engine,actors as A
from stagecraft import *
W,H=560,420
def studio(name,yaw,close=False,sil=False,t=0.):
    s=Scene(t,0.); d=dict(slime=dict(col=BLUE),azure=dict(col=BLUE,wear=[('azure',1)],glow=(.0,.05,.10)),tyrant=dict(col=PINK,wear=[('tyrant',1)],totem=1.),mochi=dict(col=PINK,wear=[('mochi',1)],totem=1.,blush=.6),chrono=dict(col=BLUE,wear=[('chrono',1),('x',1,A.pocket(0.))]),titan=dict(col=PINK,wear=[('titan',1)]),cupid=dict(col=IVORY,wear=[('cupid',1)],blush=.9),baby=dict(col=PURPLE))[name]
    lift=.35 if name=='cupid' else 0.
    arms=[]
    if name in('azure','tyrant','cupid','mochi'): k={'azure':.52,'tyrant':.62,'cupid':.42,'mochi':.60}[name]; arms=[arm((-k*.7,.42,.10),(-k-.24,.44,.26),hr=.085),arm((k*.7,.42,.10),(k+.22,.58,.24),hr=.085)] if name!='mochi' else [arm((-.42,.50,.10),(-.74,.50,.22),.15,.12,.13,.0),arm((.42,.50,.10),(.74,.60,.20),.15,.12,.13,.0)]
    if name=='chrono': arms=[arm((-.38,.36,.06),(-.74,.36,.22)),arm((.38,.36,.06),(.76,.42,.20))]; d['hand']=(.76,.42,.20)
    s.U.update(useCity=0,pulse=(.35,1.,0,.0),fogA=(0,1,0,0),maxBounce=4)
    a=s.actor(lambda t:Actor(name,T=(0,lift,0),yaw=yaw,size=1.,arms=arms,**d),.0125)
    if name=='titan':
        M=rot(0); p,n=A.on_skin(FORMS['titan'],0.,np.radians(-33.),.03); s.parts+=dress(merged([x.moved(A.frame(n),p) for x in A.belt_core(.3,0.,True)]),(a.F,a.F),0)
    if name=='cupid':
        def w(t): r=A.wings(1.,.25,.12,0.,t); r[:,:3]=a.F.rigid(r[:,:3]); r[:,4:7]=r[:,4:7]@a.F.R.T; r[:,7:10]=r[:,7:10]@a.F.R.T; return r
        s.feathers(w)
    g=np.array([[[-30,0,-30],[30,0,30],[30,0,-30]],[[-30,0,-30],[-30,0,30],[30,0,30]]]); s.stage=[solid(g,68)]
    s.sun((.5,.8,.9),(1,1,1),0.); s.light((2.6,3.2,2.8),.55,(1.,.93,.84),26); s.light((-3.2,1.8,1.6),.8,(.60,.78,1.),10); s.light((-.8,2.6,-3.2),.4,(1.,.95,.9),22); s.light((2.4,1.2,-2.2),.3,(.8,.9,1.),9)
    s.sky=dict(s.sky,zenith=(.16,.18,.21),horizon=(.30,.32,.35),cloudLit=(.3,.3,.3),cloudDark=(.3,.3,.3),glow=(0,0,0),sunCol=(0,0,0),cover=0.)
    c,D,f=((0,.66,0),2.1,24) if close else ((0,.55 if name!='cupid' else 1.0,0),4.2 if name!='cupid' else 8.2,26); s.cam(lambda t:((0,c[1]+.28*D*.45,D),c,f,.0,None)); s.look.update(exposure=1.05,vignette=.1,contrast=.2)
    if sil: s.lights=[]; s.sky=dict(s.sky,zenith=(2,2,2),horizon=(2,2,2)); s.U['maxBounce']=0
    return s
if __name__=='__main__':
    names=sys.argv[1].split(','); spp=int(sys.argv[2]); R=engine.Renderer((W,H),(W,H)); views=[(0,0),(.7,0),(1.5708,0),(3.14159,0),(.25,1)] if len(sys.argv)<4 else [((0,0),(.7,0),(1.5708,0),(3.14159,0),(.25,1))[int(i)] for i in sys.argv[3]]
    rows=[]
    for n in names:
        r=[]
        for y,c in views:
            s=studio(n,y,bool(c)); R.set_rich(2,s.stage); ck=[]; r.append(s.render(R,spp,clock=ck)); print(n,y,s.tris,np.round(ck[0],2),flush=True)
        rows.append(np.concatenate(r,1)); Image.fromarray(rows[-1]).save(f'out/look_{n}.png')
