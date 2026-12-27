"""Breakable shop fronts for the intersection. All times use film seconds.

The untouched shop meshes are those of metro, including the current neon
artist. At impact each building becomes a cut stump and several independent
floor plates. Rigid bodies are evaluated analytically for reproducible seeks.
"""
from math import cos, sin, pi
import numpy as np
import slime as s
import metro

V=s.V
_groups=[]
_fixtures=[]
_alleys=[]
_ready=False
_blast=47.85


def _box(g,x,y,z,w,h,d,col='464667',k=92,r=s.I):
    g.geom('block',V(x,y,z),V(w*.5,h*.5,d*.5),col,k,r)


def _block_array(g):
    return np.asarray(g.parts.get('block',()),dtype='f').reshape(-1,16)


def _append(g,kind,rows):
    if len(rows):g.parts.setdefault(kind,[]).extend(rows)


def _transform(rows,base,pos,R,dim=1.):
    a=rows.copy()
    a[:,:9]=(rows[:,:9].reshape(-1,3)@R.T).reshape(-1,9)
    a[:,9:12]=(rows[:,9:12]-base)@R.T+pos
    if dim<1.:
        lights=(a[:,15]>=93)&(a[:,15]!=97)
        a[lights,12:15]*=dim
        if dim<.25:a[lights,15]=92.
    return a


class _Fracture:
    def __init__(self,x,w,h,z,side,index,at,height,slope):
        self.x,self.w,self.h,self.z=x,w,h,z
        self.side,self.index=side,index
        self.time=at
        self.final=_blast+.011*abs(x)
        self.height,self.slope=height,slope
        self.start=s.Scene()
        metro._shop(self.start,x,w,h,z,side,index)
        self.held=None
        self.end=None
        self.seed=index*131+(side+1)*37+312
        self.scars,self.slabs,self.bits=self._fracture()

    def _fracture(self):
        x,w,h,z=self.x,self.w,self.h,self.z
        H=self.height
        rng=np.random.default_rng(self.seed)
        # Shear opposing cap faces together, leaving a precise, oblique seam.
        plane=s.I.copy()
        plane[1,0]=self.slope
        base=s.Scene()
        _box(base,x,(H-.48)*.5,z-3.86,w,H-.48,7.62,'2f3659',90)
        _box(base,x,H-.157,z-3.82,w+.03,.302,7.68,'5d6481',92,plane)
        for i in range(5):
            bx=x+w*(i/4-.5)*.94
            ht=H+(bx-x)*self.slope
            _box(base,bx,ht*.5,z-.176,.188,ht, .286,'4a5269')
            _box(base,bx,ht+.177,z-.17,.037,.653,.047,'282b3c',92,s.Z(rng.uniform(-.35,.35)))
        if H>3.61:
            _box(base,x,1.55,z-.016,w-.22,2.98,.172,'60405f',91)
            _box(base,x,3.34,z+.04,w,.192,.33,'645570')
        else:
            for i in range(8):
                bx=x+w*(i/8-.44)
                _box(base,bx,H*.43,z+.04,.258,H*rng.uniform(.5,.91),.16,'3e455b',92,s.Z(rng.uniform(-.34,.31)))
        plates=[]
        count=max(2,round((h-H)/1.978))
        rise=(h-H)/count
        for j in range(count):
            y=H+rise*j
            deck=s.Scene()
            # A thick structural slab, a thin edge beam, recessed rear core,
            # floor-to-floor columns, individual panes and exposed mullions.
            rail=plane if not j else s.I
            _box(deck,x,y+.125,z-3.78,w+.096,.254,7.65,'63637b',92,rail)
            _box(deck,x,y+.246,z+.063,w+.126,.062,.241,'9090a2',92,rail)
            _box(deck,x,y+.49*rise,z-5.16,w-.19,rise-.078,4.75,'292e4b',90)
            for d in (-1,1):
                _box(deck,x+d*(w*.5-.183),y+.49*rise,z-1.35,.288,rise-.067,2.69,'2d3351',90)
            for i in range(5):
                bx=x+w*(i/4-.5)*.935
                bot=(bx-x)*self.slope if not j else 0.
                _box(deck,bx,y+.5*(rise+bot),z-.161,.152,rise-bot,.279,'606380')
                if i==4:continue
                # Missing glass exposes the depth of the floor section.
                if rng.random()<.72 or j>count-3:
                    _box(deck,bx+w*.116,y+.5*(rise+bot),z-.265,w*.209,rise-.34,.096,
                         ('344d75','534779','314865')[i%3],90)
                if i%2==0:
                    _box(deck,bx+w*.134,y+rise-.137,z-1.613,w*.197,.048,.103,'b7dfff',95)
            if j==count-1:
                _box(deck,x,h,z-3.76,w+.157,.23,7.763,'393d5b')
                _box(deck,x,h+.643,z-2.423,w*.52,1.18,3.37,'262c48')
                _box(deck,x,h-.086,z+.095,w,.069,.138,'b65785' if self.side<0 else '369de8',95)
                _box(deck,x+.55,h+1.237,z-1.711,.086,2.469,.086,'454261')
                _box(deck,x+.55,h+2.45,z-1.711,.136,.172,.136,'ff373e',99)
            plates.append((_block_array(deck),V(x,y,z-3.77)))
        # A common ballistic batch for the glass, masonry and dislodged bars.
        bits=s.Scene()
        for i in range(55):
            plank=i%7==0
            sx=rng.uniform(.095,.63)
            px=x+rng.uniform(-.49,.49)*w
            py=H+self.slope*(px-x)+rng.uniform(-.234,rise*1.78)
            _box(bits,px,py,z+rng.uniform(-.76,.33),sx if not plank else 1.771,
                 rng.uniform(.093,.31),sx*.633,
                 ('8ad9ff','77768b','52536e','2b334f','bf8796','38395c')[i%6],95 if i%6==0 else 92)
        raw=_block_array(bits)
        # Billboard cases become actual pieces of debris, not painted scorch marks.
        signs=_block_array(self.start)
        signs=signs[np.isin(signs[:,15],(93,96))]
        panels=[]
        for sign in signs:
            # Break each neon case into strips along its long dimension.
            axis=0 if sign[0]>sign[4] else 1
            splits=3 if sign[4*axis]>2.1 else 2
            for j in range(splits):
                row=sign.copy()
                row[4*axis]/=splits
                row[9+axis]+=row[4*axis]*(2*j+1-splits)
                panels.append(row)
        chunks=np.vstack((raw,panels))
        n=len(chunks)
        end=chunks[:,9:12].copy()
        end[:,0]+=rng.uniform(-4.48,4.48,n)
        end[:,2]=rng.uniform(-8.92,-2.68,n)
        end[:,1]=rng.uniform(.065,.29,n)
        end[len(raw):,1]=.48
        end[len(raw):,2]=-7.3
        spins=rng.uniform(-5.63,5.63,(n,2)).astype('f')
        spins[len(raw):,0]=rng.uniform(1.16,1.73,len(panels))
        return _block_array(base),plates,(chunks,end,spins)

    def _chunks(self,u):
        src,target,spin=self.bits
        n=len(src)
        idx=np.arange(n,dtype='f')
        age=np.maximum(0,u-.129*(idx*.736%1))
        up=1.45+(idx*.382%1)*4.52
        flight=(up+np.sqrt(up*up+31.*np.maximum(0.,src[:,10]-target[:,1])))/15.5
        f=np.minimum(1.,age/flight)
        a,b=(spin*f[:,None]).T
        ca,sa,cb,sb=np.cos(a),np.sin(a),np.cos(b),np.sin(b)
        rot=np.column_stack((cb,-sb*ca,sb*sa,sb,cb*ca,-cb*sa,0*a,sa,ca)).reshape(-1,3,3)
        result=src.copy()
        basis=src[:,:9].reshape(-1,3,3)@rot.transpose(0,2,1)
        result[:,:9]=basis.reshape(-1,9)
        pos=src[:,9:12]+(target-src[:,9:12])*f[:,None]
        pos[:,1]+=7.75*f*(1.-f)*flight**2
        pos[:,1]=np.maximum(pos[:,1],np.abs(basis[:,:,1]).sum(axis=1)*.8)
        result[:,9:12]=pos
        if u>.224:
            result[:,12:15]*=1.-.51*s.smooth(.224,.89,u)
            if u>.613:result[:,15]=92
        return result

    def _collapse(self,u):
        if u>2.06 and self.held is not None:return self.held
        pieces=[self.scars,self._chunks(u)]
        count=len(self.slabs)
        for j,(rows,p) in enumerate(self.slabs):
            # A short separation, then gravity. Neighbouring plates shear at
            # different angles and bounce just once on the broken supports.
            dt=max(0.,u-.083-.038*j)
            frac=j/max(1,count-1)
            delta=.096+(p[1]-self.height)*.477
            f=min(1.,dt/(.663+.368*frac))
            fall=f*f
            kick=sin(pi*f)
            shift=1-(1-f)**2
            twist=sin(4.62*j+.18*self.seed)
            angle=(.075+.178*frac)*self.side+.088*twist
            R=s.Y(twist*.096*shift)@s.Z(angle*shift)@s.X((-.092-.157*frac)*shift)
            offset=V((twist*.66+self.side*(.36+frac*.922))*shift,
                     -.2*fall-delta*fall+.675*kick,
                     (.942+frac*1.237+.476*twist)*shift)
            landed=max(0.,dt-(.663+.368*frac))
            offset[1]+=.122*sin(pi*min(1.,landed/.17))
            pieces.append(_transform(rows,p,p+offset,R,1.-.86*s.smooth(.123,.886,u)))
        out=np.vstack(pieces)
        if u>2.06:self.held=out
        return out

    def _finish(self,rows,age):
        if self.end is not None and age>=1.51:return self.end
        # A second radial blast pulls the remaining walls apart. Keep the
        # foreground playable strip clear and vary the settled skyline.
        q=rows.copy()
        p=q[:,9:12]
        a=np.arange(len(rows),dtype='f')+self.seed
        u=np.clip((age-.118*(a*.763%1))/1.051,0.,1.)
        f=u*u*(3.-2.*u)
        lift=4*u*(1.-u)
        live=np.minimum(1.,np.maximum(0.,(p[:,1]-.54)*.25))
        section=np.floor(p[:,1]*.49)
        twist=np.sin(section*2.68+.21*self.seed)
        rot=(.216*self.side+.293*twist)*f
        c,b=np.cos(rot),np.sin(rot)
        R=np.column_stack((c,-b,0*b,b,c,0*b,0*b,0*b,1+0*b)).reshape(-1,3,3)
        basis=q[:,:9].reshape(-1,3,3)@R.transpose(0,2,1)
        q[:,:9]=basis.reshape(-1,9)
        p[:,0]+=self.side*f*live*(.698+.261*p[:,1]+.37*twist)
        p[:,2]+=f*live*(1.16*twist+.474)
        p[:,2]=np.minimum(p[:,2],-2.12-np.abs(basis[:,:,2]).sum(axis=1))
        p[:,1]*=1.-f*(.837-.046*self.index)
        p[:,1]+=np.maximum(.16,live)*(.17*f*(1+twist)+lift*(1.+.882*np.sin(a)))
        p[:,1]=np.maximum(p[:,1],np.abs(basis[:,:,1]).sum(axis=1)*.62)
        q[:,12:15]*=(1.-.38*f[:,None])
        q[f>.19,15]=92.
        if age>=1.51:self.end=q
        return q

    def _effects(self,g,u,final=False):
        if not 0<=u<1.39:return
        if not final and self.time>=33.6:
            # The incision moves along the same inclined plane as the caps.
            frac=s.smooth(0,.092,u)
            a=V(self.x+.499*self.w,self.height+self.w*.499*self.slope,self.z+2.174)
            b=a+V(-self.w*frac,-self.slope*self.w*frac,0)
            if u<.649 and frac>.001:
                f=1-s.smooth(.221,.649,u)
                s.line(g,a,b,.128*f,'ff3286')
                s.line(g,a+V(0,0,.134),b+V(0,0,.134),.046*f,'fff4f9')
                g.spark(b,.513*f,'ffd1e8',1.24,1)
                for j in range(6):
                    p=a+(b-a)*((j+.4)/6)
                    g.spark(p,.347*f,'ff2882',.68*f,3,-.21,3.4)
        count=47 if final else 91
        for i in range(count):
            age=u-.181*(i*.649%1)
            if not 0<=age<.823:continue
            dx=self.w*(i*.619%1-.5)
            origin=V(self.x+dx,1.9 if final else self.height+dx*self.slope,self.z+1.)
            vel=V(7.63*cos(i*14.15),1.81+5.46*sin(3.95*i),2.5+3.15*(i*.123%1))
            g.launch(origin,vel,age,.018+.026*(i*.364%1),'82eaff' if i%3 else 'ffaf57',1.56*(1-age/.823),5)
        for i in range(9):
            age=u-.23-.041*i
            if age<=0:continue
            p=V(self.x+self.w*.46*cos(i*2.4),.52+age*(1.2+i*.097),self.z+2.5+1.67*age)
            g.spark(p,.45+age*1.93,'817797',.295*s.window(age,0,.17,.326,.889),6,.3*i)

    def draw(self,g,t):
        u=t-self.time
        v=t-self.final
        if u<0 and v<0:
            for k,rows in self.start.parts.items():_append(g,k,rows)
            return
        if v>=0:
            self._effects(g,v,True)
            rows=self._finish(self._collapse(max(u,min(v,1.51))),v)
        else:
            self._effects(g,u)
            rows=self._collapse(u)
        _append(g,'block',rows)
        # A few strips of emergency lighting survive on the broken beams.
        age=v if v>=0 else u
        if age>.246:
            glow=s.smooth(.246,.49,age)
            for j in range(4):
                p=rows[17+j*13,9:12]
                hot=glow*(.62+.24*sin(t*9+j*3.14)+.11*sin(t*17+j*2.31))
                g.spark(p,.38,'ff6536',.86*hot)
                g.spark(p,.046,'ffb353',1.29*hot,3,.64*j,3.31)


def city():
    """Create the original static skyline without the breakable foreground."""
    global _ready
    g=s.Scene()
    g.geom('orb',V(0,3,0),V(55,48,55),'0a102a',61)
    g.geom('water',V(0,0,0),V(39,1,35),'25203b',12)
    metro.build(g)
    _groups.clear()
    _fixtures.clear()
    _alleys.clear()
    removed=set()
    for d in (-1,1):
        x=3.776
        for j,width in enumerate((6.912,5.264,7.089,5.943)):
            h=(9.622,14.83,10.74,12.317)[j]+(1.728 if d<0 else 0.)
            z=-9.59-(.67,.294,1.441,.197)[j]
            center=(x+width*.5)*d
            if d<0 and j<3:
                at=33.61+.079*j
                height=3.3-.23*center
                slope=-.23
            else:
                at=(10.42,3.85,19.08,100.)[j] if d>0 else 100.
                height=(1.92,6.16,3.76,2.27)[j]
                slope=(.103,-.116,.134,-.03)[j]
            b=_Fracture(center,width-.094,h,z,d,j,at,height,slope)
            _groups.append(b)
            for rows in b.start.parts.values():removed.update(rows)
            x+=width
    curb=s.Scene()
    metro._kerb(curb)
    for sign in (-1,1):
        for kind,rows in curb.parts.items():
            sel=[row for row in rows if 0<=sign*row[9]<23.9 and row[10]>.291]
            if not sel:continue
            removed.update(sel)
            _fixtures.append((kind,np.array(sel,dtype='f'),33.61 if sign<0 else 10.42,sign))
    for side in (-1,1):
        sel=[row for row in g.parts['block'] if 2.34<side*row[9]<3.893 and -17.<row[11]<-10.31
             and row[10]<6.4 and row not in removed]
        if sel:
            removed.update(sel)
            _alleys.append((side,np.asarray(sel,dtype='f')))
    for kind in ('block','bead'):
        g.parts[kind]=[row for row in g.parts[kind] if row not in removed]
        if not g.parts[kind]:del g.parts[kind]
    _ready=True
    return g


def draw(g,t):
    if not _ready:city()
    for b in _groups:b.draw(g,t)
    for side,rows in _alleys:
        start=19.08 if side>0 else 33.61
        if t<start:
            _append(g,'block',rows)
            continue
        f=s.smooth(start+.036,start+1.169,t)
        h=s.smooth(_blast,_blast+1.067,t)
        pivot=V(3.243*side,.16,-13.3)
        drift=V(-side*(.45*f+.37*h),-.417*f-.614*h,.256*f)
        R=s.Z(side*(.507*f+.76*h))@s.X(.067*f)
        _append(g,'block',_transform(rows,pivot,pivot+drift,R,1.-.88*f))
    for kind,rows,start,side in _fixtures:
        if t<start:
            _append(g,kind,rows)
            continue
        u=s.smooth(start,start+.87,t)
        # Cables snap, the pole line falls back towards the kerb.
        a=V(0,.157,-7.87)
        fallen=_transform(rows,a,a,s.X(-1.487*u),1.-.89*u)
        fallen[:,10]=np.maximum(.132,fallen[:,10])
        _append(g,kind,fallen)
