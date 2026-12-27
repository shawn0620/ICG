"""Map the 35 s movie clock to the preceding 31 s cut, at 60 frames/s."""
import numpy as np

# Start at 23.90 s. Two 38-frame close-ups bracket a 63-frame wide shot.
# The impact, reversal and return to centre can be read in the two-shots.
_OUT=np.array([1434.,1456.,1482.,1510.,1548.,1611.,1649.,1701.,1731.,1744.,1752.])
_IN =np.array([1434.,1449.,1455.6,1458.6,1469.4,1478.4,1488.6,1496.1,1502.5,1506.,1512.])
_RATE=np.array([1.,.40,.127,.15,.188,.185,.20,.155,.254,.485,1.])

def clash_frame(frame):
    x=np.asarray(frame,dtype=float)
    i=np.clip(np.searchsorted(_OUT,x,side='right')-1,0,len(_OUT)-2)
    span=_OUT[i+1]-_OUT[i]
    u=np.clip((x-_OUT[i])/span,0.,1.)
    y=(_IN[i]*(1.-u)**2*(1.+2.*u)+_IN[i+1]*u*u*(3.-2.*u)
       +span*u*(1.-u)*(_RATE[i]*(1.-u)-_RATE[i+1]*u))
    y=np.where(x<=_OUT[0],x,np.where(x>=_OUT[-1],x-240.,y))
    return float(y) if y.ndim==0 else y

# The spell's reach and camera use the retimed world clock. Keep the surfaces
# and drifting sparks moving between beats, even at the slowest part of a push.
_TICKS=np.linspace(_OUT[0],_OUT[-1],6361)
_ORIGINAL=clash_frame(_TICKS)
_LAG=_TICKS-_ORIGINAL
def flow_offset(sec):
    # sec is on the 30-second base track. The earlier dodge added one second.
    f=(sec+1.)*60.
    if f<=_IN[0]:
        return 0.
    return .55*float(np.interp(f,_ORIGINAL,_LAG))/60.
