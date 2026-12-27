"""Audit decoded cuts and the four colour beats. All indices start at zero."""
from pathlib import Path
import json
import subprocess
import numpy as np
import imageio_ffmpeg
from PIL import Image

ROOT=Path(__file__).resolve().parent
QA=ROOT/'qa'
CUT_FRAMES=[98,141,192,336,584,624,687,748,797,894,935,994,1087,1124,1167,1296,1342]
BEATS=np.array([1206,1220,1234,1248])
STRIKE=[1209,1216,1223,1230,1237,1244,1251,1258]

def decode(selector):
    return subprocess.check_output([imageio_ffmpeg.get_ffmpeg_exe(),'-nostdin','-v','error','-xerror',
            '-i',str(ROOT/'SlimeDuel.mp4'),'-vf',selector,'-fps_mode','passthrough',
            '-pix_fmt','rgb24','-an','-f','rawvideo','-'])

def main():
    small=decode('scale=224:126:flags=area')
    frames=np.frombuffer(small,'u1').reshape(1800,126,224,3)
    # Change on adjacent decoded frames, in RGB code values. Include the
    # neighbours to catch an abrupt transition shifted by one or two frames.
    delta=np.array([0.]+[float(np.abs(a.astype('i2')-b).mean())
                        for a,b in zip(frames[1:],frames[:-1])])
    cuts={i:{'at':round(delta[i],3),'peak_9_frames':round(delta[i-4:i+5].max(),3)}
          for i in CUT_FRAMES}
    assert max(r['peak_9_frames'] for r in cuts.values())<39,cuts
    block=delta[1206:1263]
    # Check movement within the four holds separately, away from colour switches.
    motion=[delta[i+2:i+12].mean() for i in BEATS]
    assert block.min()>.8 and min(motion)>2.,(block,motion)
    # Sample both halves of each camera accent. Measure colour separately
    # from local motion, so geometry on its own cannot satisfy the grade test.
    samples=frames[STRIKE].astype(float)
    values=samples.mean(axis=(1,2))
    silver,etch,ice,teal,negative,violet,ember,gold=values
    assert np.ptp(silver)<12 and etch[2]>etch[0]+26
    assert ice[2]>ice[0]+50 and teal[1]>teal[0]+46 and teal[1]>teal[2]
    assert negative[0]>ice[0]+22 and violet[2]>violet[1]+17
    assert ember[0]>ember[2]+38 and gold[1]>ember[1]+12
    for x in (0,170):
        patch=samples[2,:,x:x+54]
        assert patch[:,:,2].mean()-patch[:,:,0].mean()>24
    selector='+'.join(r'eq(n\,%d)'%i for i in STRIKE)
    raw=decode('select='+selector+',scale=480:270:flags=lanczos')
    tiles=np.frombuffer(raw,'u1').reshape(2,4,270,480,3)
    board=tiles.transpose(0,2,1,3,4).reshape(540,1920,3)
    Image.fromarray(board).save(QA/'impact.jpg',quality=95,subsampling=0)
    data=dict(cuts=cuts,impact_samples=STRIKE,beats=BEATS.tolist(),burst=1262,
              motion_per_beat=np.round(motion,3).tolist(),
              impact_deltas=[round(i,3) for i in block],
              average_rgb=samples.mean(axis=(1,2)).round(2).tolist(),passed=True)
    (QA/'cuts.json').write_text(json.dumps(data,indent=2)+'\n')
    print('17 transitions, peak delta',max(r['peak_9_frames'] for r in cuts.values()))
    print('Four beats',data['beats'],data['motion_per_beat'],data['average_rgb'])

if __name__=='__main__':
    main()
