from reference_sound import read,write,p,H,np,fftconvolve
from pathlib import Path
import tempfile
def clean_fx():
    # Let the team's original mixer generate just its procedural sound effects.
    old,conv=H.ROOT,np.convolve
    try:
        np.convolve=lambda a,b,mode='full':np.maximum(0,fftconvolve(a,b,mode=mode)) if len(b)==4800 and len(a)>1000000 else conv(a,b,mode)
        with tempfile.TemporaryDirectory(dir=p) as tmp:
            H.ROOT=Path(tmp)
            for f in ['shouts','starburst','gojo1','gojo2','gojo3','gojo4','roller','wryyy']:
                write(H.ROOT/(f+'.wav'),np.zeros_like(read(p/'voices'/(f+'.wav'))))
            write(H.ROOT/'score.wav',np.zeros((48000*40,2)))
            H.soundtrack('fx.wav')
            return read(H.ROOT/'fx.wav')
    finally:
        H.ROOT,np.convolve=old,conv
if __name__=='__main__':
    y=clean_fx()
    print(y.shape,y.std())
    write(p/'surge_fx.wav',y)
