import sys,os,wave
from pathlib import Path
p=Path(__file__).resolve().parent
sys.path.insert(0,str(p/'main'))
import fight as H
import numpy as np
from scipy.signal import fftconvolve
H.ROOT=p/'voices'
# Local project music only. Keep the original effects and vocal sync.
def read(f):
    with wave.open(str(f)) as w:
        assert w.getframerate()==48000
        return np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,w.getnchannels())/32768.
def write(f,a):
    with wave.open(str(f),'wb') as w:
        w.setparams((a.shape[1],2,48000,len(a),'NONE',''))
        w.writeframes((np.clip(a,-.999,.999)*32767).astype('<i2').tobytes())
if __name__=='__main__':
    saved=np.convolve
    np.convolve=lambda a,b,mode='full':np.maximum(0,fftconvolve(a,b,mode=mode)) if len(b)==4800 and len(a)>1000000 else saved(a,b,mode)
    # Export the sound design independently so it can be cut without chopping the score.
    import tempfile,shutil
    with tempfile.TemporaryDirectory(dir=p) as tmp:
        H.ROOT=Path(tmp)
        for src in (p/'voices').glob('*.wav'):
            if src.name not in ('effects.wav','score.wav'):
                shutil.copyfile(src,H.ROOT/src.name)
        write(H.ROOT/'score.wav',np.zeros((48000*40,2)))
        H.soundtrack('effects.wav')
        shutil.copyfile(H.ROOT/'effects.wav',p/'voices'/'effects.wav')
    H.ROOT=p/'voices'
    sound=read(H.ROOT/'effects.wav')
    score=read(p/'orbit.wav')
    x=np.arange(len(score))/48000
    k=np.interp(x,[0,.5,.96,1.08,1.6,1.75,13.6,13.8,15.59,16.24,33.9,35.85],[0,.43,.5,.08,.08,.41,.48,.03,.06,.39,.4,0])
    sound[:len(score)]+=score*k[:,None]
    write(p/'replay.wav',sound)
    print(len(sound),np.max(abs(sound)),sound.std())
