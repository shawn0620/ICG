"""Tailored shells in the animated jelly's unscaled space (+Z is the face)."""
from math import sin, cos
import numpy as np
import slime as s

SEAM=-.364
RED=(('silk','100c1e',117),('lapel','e7dee4',118),('overlap','fff4eb',118),('obi','412044',117),
     ('cord','a1638c',118),('welt','38223b',117))
BLUE=(('tunic','090c1e',117),('stand','141931',117),
      ('piping','728bb2',118),('hem','323f68',118))

def radius(a,y):
    # Invert the rig's flattened underside before measuring its six scallops.
    h=np.where(y<-.42,-.42+np.arctanh(np.clip((y+.42)/.58,-.975,0.))/2.37,y)
    return np.sqrt(1-h*h)*(1-.208*h-.054*np.cos(6*a)*np.exp(-((h+.64)/.254)**2))

def mesh(name):
    _,piece,part=name.split('_')
    n=128
    a=np.linspace(*((-.234,.46) if piece=='overlap' else (-np.pi,np.pi)),n+1)[None,:]
    front=np.maximum(np.cos(a),0.)
    back=np.maximum(-np.cos(a),0.)
    # The lapel slopes in towards a narrow V. Both necklines rise at the nape.
    neck=-.164-.376*front**2+.28*np.abs(np.sin(a))*front**3+.243*back
    cross=neck-.56*np.maximum(-np.sin(a),0.)*front**3
    waist=-.71+.034*np.sin(a)+.06*back
    collar=-.195-.192*front**4+.343*back**1.4+.018*np.sin(2*a)
    edge=-.769+.174*front**3+.018*np.cos(6*a)
    # lower and upper edges, cloth ease, thickness of the rolled facing
    lo,hi,ease,roll={
        'silk':(-.843+.024*np.cos(8*a),neck,.031,.009),
        'lapel':(neck-.084,neck+.004,.055,.019),
        'overlap':(cross-.085,cross+.007,.063,.019),
        'obi':(waist-.079,waist+.066,.065,.011),
        'cord':(waist-.017,waist+.002,.088,.008),
        'welt':(neck-.139,neck-.094,.055,.011),
        'tunic':(edge,collar-.012,.033,.009),
        'stand':(collar-.145,collar+.006,.057,.024),
        'piping':(collar-.018,collar+.002,.078,.009),
        'hem':(edge-.004,edge+.021,.052,.008)
    }[piece]
    m=18 if piece in ('silk','tunic') else 7
    v=np.linspace(0,1,m+1)[:,None]
    y=lo+(hi-lo)*v
    # Upper and lower pieces are clipped in rest space before either rig moves.
    if part=='upper':y=np.maximum(y,SEAM)
    if part=='lower':y=np.minimum(y,SEAM)
    a=np.broadcast_to(a,y.shape)
    r=radius(a,y)+ease+roll*np.sin(np.pi*v)**.63
    if piece in ('silk','tunic'):
        r+=.011*np.sin(16*a+.9*v)**2*(1-v)
    if piece=='lapel':
        r+=.017*np.exp(-((a-.075)/.13)**2)
    if piece=='overlap':
        r+=.049*np.exp(-((a+.027)/.157)**2)-.037*(a/.46)**2
        r-=.05*np.maximum(0.,(-a-.12)/.114)
    # Roll each exposed edge back into the soft body so it has real thickness.
    def point(z):return np.stack((z*np.sin(a),y,z*np.cos(a)),axis=-1)
    outer=point(r)
    tucked=point(np.maximum(r-.048,radius(a,y)-.005))
    p=np.concatenate((tucked[:1],outer,tucked[-1:]))
    dv,du=np.gradient(p,axis=(0,1))
    if piece!='overlap':du[:,0]=du[:,-1]=.5*(p[:,1]-p[:,-2])
    normals=np.cross(du,dv)
    normals/=np.maximum(1e-8,np.linalg.norm(normals,axis=2,keepdims=True))
    idx=(np.arange(m+2)[:,None]*(n+1)+np.arange(n)).reshape(-1,1)+np.array([0,1,n+1,1,n+2,n+1])
    if part!='whole':
        # Drop collapsed triangles at the cut, including the rolled-away side.
        tri=idx.reshape(-1,3)
        plane=p.reshape(-1,3)[tri,1]
        idx=tri[~np.all(plane==SEAM,axis=1)]
    return np.dstack((p,normals)).astype('f'),idx.astype('i')

def dress(body,blue,part='whole'):
    for piece,col,material in (BLUE if blue else RED):
        if part=='upper' and piece=='hem':continue
        body.add(s.O,1.,col,material,m='robe_'+piece+'_'+part)
    if blue:
        if part!='upper':
            # A short asymmetric fastening under the chin.
            for y in (-.441,-.528):
                a=.261-.31*(y+.45)
                r=float(radius(a,y))+.089
                body.add((sin(a)*r,y,cos(a)*r),(.035,.035,.017),'deb56c',119,s.Y(a),m='bead')
        if part!='lower':
            for side in (-1,1):
                body.add((.047*side,.014,-1.064),(.019,.084,.012),'8aabd6',118,s.Z(-.63*side),m='bead')
    else:
        # Hand-tied obi knot and two pleated loops on the back.
        for side in (-1,1):
            body.add((side*.126,-.61,-.943),(.143,.077,.057),'472347',117,s.Z(.24*side),m='orb')
            body.add((side*.076,-.720,-.846),(.058,.154,.033),'371632',117,
                     s.Z(.35*side)@s.X(-.73),m='shard')
        body.add((0,-.608,-.987),(.079,.072,.05),'81466e',118,m='gem')

def dress_lower(g):
    # Reuse the actual clipped lower solid, including its squash and bounce.
    lower=next(p for p in reversed(g.parts['jelly']) if p[15]==42)
    dress(s.Rig(g,s.V(*lower[9:12]),np.asarray(lower[:9]).reshape(3,3).T),True,'lower')
