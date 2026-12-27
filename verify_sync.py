"""Compare decoded AAC with the mixed WAV around picture cues, with sample precision."""
import json
import subprocess
import imageio_ffmpeg
import numpy as np
from finish import ROOT, RATE, read
from check_movie import verified_fps


def main():
    movie=ROOT/'SlimeDuel.mp4'
    fps=verified_fps(movie)
    data=subprocess.check_output([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-i',str(movie),
                                  '-vn','-map','0:a:0','-f','f32le','pipe:1'])
    actual=np.frombuffer(data,dtype='<f4').reshape(-1,2).mean(1)
    expected=read(ROOT/'mix.wav').mean(1).astype(np.float32)
    events={'red':1.02,'blue':1.42,'dragon_head':2.32,'dragon_launch':2.57,
            'water_ring':3.33,'through_ring':3.84,'tail':4.31,'mountain':4.88,
            'smoke_to_circles':5.596,'water_column':6.22,
            'first_island':7.10,'second_island':8.15,'land':8.95,
            'clouds':11.7997,'meteor_tilt':13.267,'shock':14.91,'leaf_touch':17.696,'eye_flash':18.33,
            'waterblade':18.88,'blade_flight':19.45,
            'pulse_1':1206/60,'pulse_2':1220/60,'pulse_3':1234/60,'pulse_4':1248/60,
            'split':1262/60,'debris_to_face':21.6,'graze':1315/60,'vortex':1342/60,
            'clash':23.97,'burst':24.39,
            'baby':26.77,'laugh':29.30}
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
