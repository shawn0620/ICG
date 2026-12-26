"""Small deterministic solvers for the lake and the wind response of the coat.

Precompute at fixed steps, so seeking directly to a still is equivalent to
playing from the start. Heights and spring offsets use scene units.
"""
from functools import lru_cache
from math import exp, sin, cos, pi
import numpy as np

N = 160
EXTENT = 6.4
FPS = 60
START = 18.0
END = 25.0


@lru_cache(maxsize=1)
def solve():
    """Damped finite-difference wave equation with an absorbing perimeter."""
    axis = (np.arange(N, dtype='f') - .5*(N-1))*EXTENT/N
    x,z = np.meshgrid(axis,axis)
    r = np.hypot(x,z)
    boundary = np.maximum(np.abs(x),np.abs(z))
    damp = .985 - .29*np.clip((boundary-2.59)/.54,0,1)**2
    h = np.zeros((N,N),'f')
    v = h.copy()
    # For a 2D five point Laplacian the squared Courant number must be < 1/2.
    c2 = (1.48/FPS/(EXTENT/N))**2
    assert c2<.5
    cache = np.empty((round((END-START)*FPS)+1,N,N,3),'f2')
    impacts = {}
    for when,weight in [(18.08, .92), (20.5, 1.16)]:
        onset = round((when-START)*FPS)
        for delay,sign in [(0,-1),(6,.88)]:
            impacts.setdefault(onset+delay,[]).append(sign*weight*.065*np.exp(-34*r*r))
        # Smaller impulses where the ballistic droplets return to the pool.
        for i in range(36):
            angle = 2.4*i
            height_speed = 2.4+2.47*(.5+.5*cos(i*4.17))
            flight = 2*height_speed/12.8
            distance = (.92+2.12*(.5+.5*sin(8.21*i)))*(1-exp(-.95*flight))/.95
            dx,dz = distance*cos(angle), distance*sin(angle)
            t = onset+round(FPS*(.036*(i%4)+flight))
            pulse = -.013*weight*np.exp(-185*((x-dx)**2+(z-dz)**2))
            impacts.setdefault(t,[]).append(pulse)
    for i in range(len(cache)):
        v[1:-1,1:-1]+=c2*(h[2:,1:-1]+h[:-2,1:-1]+h[1:-1,2:]+h[1:-1,:-2]-4*h[1:-1,1:-1])
        for pulse in impacts.get(i,()):
            v+=pulse
        v*=damp
        h+=v
        dz,dx = np.gradient(h,EXTENT/N)
        fade = min(1.,(len(cache)-1-i)/40)
        cache[i,:,:,0]=h*fade
        cache[i,:,:,1]=dx*fade
        cache[i,:,:,2]=dz*fade
    assert np.isfinite(cache).all()
    return cache


def sample(t):
    return solve()[round((t-START)*FPS)] if START<=t<=END else None


@lru_cache(maxsize=1)
def fur_response():
    """A driven, damped spring. Landing and blast impulses settle independently."""
    rate=120
    hits=(7.86,8.23,8.89,9.36,10.17,10.76,11.38,12.38,17.71,18.33,27.55)
    out=np.zeros((30*rate+1,3),'f')
    pos=np.zeros(3,'f')
    vel=pos.copy()
    for i in range(len(out)):
        t=i/rate
        speed=min(1,max(0,(t-7.65)*4),max(0,(13.39-t)*2.1))
        wind=np.array([.004*cos(t*3.5)-.023*speed,.002*sin(4*t),.003*cos(t*6)],'f')
        vel+=((wind-pos)*425-23*vel)/rate
        if any(i==round(rate*h) for h in hits):
            vel+=np.array([-.79 if 17.7<t<17.75 else -.18,-.52,.14],'f')
        pos+=vel/rate
        out[i]=pos
    return out


def bend(t):
    return tuple(fur_response()[min(3600,max(0,round(120*t)))])


if __name__=='__main__':
    a=solve()
    assert np.max(abs(a[:4]))==0 and np.max(abs(a[-1]))==0
    assert np.max(abs(sample(20.58)[:,:,0]))>.035
    assert np.array_equal(sample(20.7),sample(20.7))
    assert np.max(abs(fur_response()))<.08
    print('Surface',a.shape,'peak height',float(abs(a[:,:,:,0]).max()),'peak spring offset',float(abs(fur_response()).max()))
