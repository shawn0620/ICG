"""Compare decoded AAC with the mixed WAV around picture cues, with sample precision."""
import json
import subprocess
import imageio_ffmpeg
import numpy as np
from finish import ROOT, RATE, read
from check_movie import verified_fps


def main():
    movie=ROOT/'Starfruit.mp4'
    fps=verified_fps(movie)
    data=subprocess.check_output([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-i',str(movie),
                                  '-vn','-map','0:a:0','-f','f32le','pipe:1'])
    actual=np.frombuffer(data,dtype='<f4').reshape(-1,2).mean(1)
    expected=read(ROOT/'mix.wav').mean(1).astype(np.float32)
    events={'take':7.47,'dive':10.17,'slide':12.38,'fire':15.3,'ice':16.1,
            'burst':17.72,'plop':20.5,'nuzzle':27.567}
    checks=[]
    for event,t in events.items():
        frame=round(fps*t)
        pos=round(RATE*t)
        radius=4800
        shift=2400
        a=expected[pos-radius:pos+radius]
        b=actual[pos-radius-shift:pos+radius+shift]
        corr=np.correlate(b,a,mode='valid')
        lag=int(corr.argmax())-shift
        match=b[shift+lag:shift+lag+len(a)]
        similarity=float(np.dot(a,match)/(np.linalg.norm(a)*np.linalg.norm(match)))
        assert abs(lag)<48 and similarity>.94, (event, lag, similarity)
        checks.append(dict(event=event,sec=t,nearest_frame=frame,offset_samples=lag,
                           correlation=round(similarity,6)))
    (ROOT/'qa').mkdir(exist_ok=True)
    (ROOT/'qa'/'sync.json').write_text(json.dumps(checks,indent=2)+'\n',encoding='utf-8')
    print('AAC against mix',len(checks),'cues, worst offset',max(abs(p['offset_samples']) for p in checks),
          'samples, lowest correlation',min(p['correlation'] for p in checks))


if __name__=='__main__':
    main()
