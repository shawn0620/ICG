"""Swept tapered locks in the local space of the jelly rig."""
import numpy as np
from math import pi, sin, cos
from night import V,O,X,Y,Z

def mesh():
    u,v=np.meshgrid(np.linspace(0,2*pi,15),np.linspace(0.,1.,21))
    r=(.93+.3*np.sin(v*4.44))*(1.-v**1.53)**.79+.001
    x=r*np.cos(u)+.553*v*v
    z=.86*r*np.sin(u)-1.431*v*v+.13*np.sin(2.*u)*r
    p=np.stack((x,v,z),-1)
    n=np.cross(np.gradient(p,axis=0),np.gradient(p,axis=1))
    n/=np.maximum(.000001,np.linalg.norm(n,axis=2,keepdims=True))
    idx=(np.arange(20)[:,None]*15+np.arange(14)).reshape(-1,1)+np.array([0,15,1,1,15,16])
    return np.dstack((p,n)).astype('f'),idx.astype('i')

def crown(head,t,j,pause):
    # Outer silhouette, inner fan and a broken fringe. The tips trail the face.
    for row,count,z in ((0,12,-.133),(1,11,.207),(2,10,.389)):
        for i in range(count):
            k=i-(count-1)*.5
            q=k*(.222 if row<2 else .214)+.03*sin(i*17.+row)
            phase=2.941*i+row*1.792
            wide=.129+.025*cos(phase*1.21)
            height=(.619-.091*row)*(.945+.201*sin(phase*1.54))*(1. if j else 1.14)
            sway=.051*sin(5.36*t+phase)+pause*.193
            at=V(.654*sin(q),.057-.45*(1.-cos(q))+(0. if j else -.051+.043*abs(q)),z-.172*abs(sin(q)))
            r=Z(-q-.127+.173*sin(phase)+sway)@X((-.467 if not j else -.326)+.403*(row-1)+pause*.624)
            if row==2:
                at+=V(.015,-.077,.039)
                r=Z(-q-.163+.227*cos(i)+sway)@X((.33 if j else -.204)+pause*.49)
            h=head.joint(at,r@Y(.419*sin(i+row)))
            col=(('adc1e7','dae5ff','fcfdff') if j else ('0b0818','100e21','131125'))[row]
            h.add(O,(wide,height,.129),col,1,m='lock')
            if row>0:
                h.add((.018,.014,.109),(.032,height*.78,.036),'f8fcff' if j else '393347',1,m='lock')
    for side in (-1,1):
        for i in range(3):
            h=head.joint((side*(.374+.108*i),-.192-.092*i,.487-.108*i),
                          Z(side*(2.87+.378*i)-.217)@X(.412+.173*cos(i+t*5.)))
            h.add(O,(.095,.279-.04*i,.113),'e2f0ff' if j else '121122',1,m='lock')
