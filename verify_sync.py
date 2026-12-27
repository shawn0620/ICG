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
            'water_ring':3.33,'through_ring':3.84,'tail':4.31,'mountain':4.88,'caldera':5.03,
            'smoke_to_circles':5.596,'water_column':6.22,
            'ascent':6.699,'brake_slip':7.54,'sigil_shatter':7.85,'drift':7.93,'brake_hold':8.07,'counter':8.55,
            'reentry':10.52,'clouds':10.8497,'meteor_tilt':12.317,'shock':13.96,'leaf_touch':16.746,'eye_flash':17.38,
            'waterblade':17.93,'blade_flight':18.50,
            'blade_entry':1152/60,'stone_fracture':19.397,
            'split':1172/60,'shard_pass':20.13,'debris_to_face':1213/60,'graze':1264/60,'cloud_rift':21.32,
            'battle_laugh':21.94,'vortex':1349/60,'dragon_rise':22.93,
            'clash':23.26,'fire_push':23.54,'water_push':23.86,'compression':24.16,'sigil_collapse':24.18,'burst':24.39,
            'baby':26.77,'crown':28.24,'grass':28.85,'laugh':29.30}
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
