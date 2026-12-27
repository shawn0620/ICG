"""Audit decoded cuts and the four colour beats. All indices start at zero."""
from pathlib import Path
import json
import subprocess
import numpy as np
import imageio_ffmpeg
from PIL import Image

ROOT=Path(__file__).resolve().parent
QA=ROOT/'qa'
from slime import CUTS,TRAVEL,output_time,IMPACTS
CUT_FRAMES=sorted(int(np.ceil(output_time(c[0])*60-1e-6)) for c in CUTS+TRAVEL+((9.73,),))
BEATS=np.array(IMPACTS[:4])
STRIKE=[1153,1156,1158,1161,1163,1165,1168,1171]
RIFT=[1229,1247,1257,1265,1298,1310,1336,1438]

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
    block=delta[IMPACTS[0]:IMPACTS[-1]+1]
    # Check movement within each short accent, away from the leading edge.
    motion=[delta[i+1:i+5].mean() for i in BEATS]
    assert block.min()>.8 and min(motion)>2.,(block,motion)
    # Sample both halves of each camera accent. Measure colour separately
    # from local motion, so geometry on its own cannot satisfy the grade test.
    samples=frames[STRIKE].astype(float)
    values=samples.mean(axis=(1,2))
    carbon,etch,ice,teal,negative,violet,ember,gold=values
    assert carbon[0]>carbon[1]+40 and etch[2]>etch[0]+14
    assert ice[2]>ice[0]+50 and teal[1]>teal[0]+46 and teal[1]>ice[1]+21
    assert negative[0]>ice[0]+22 and violet[2]>violet[1]+17
    assert ember[0]>ember[2]+38 and gold[1]>ember[1]+12
    for x in (0,170):
        patch=samples[2,:,x:x+54]
        assert patch[:,:,2].mean()-patch[:,:,0].mean()>24
    # Cyan arc in each half of the face expands as the water blade approaches.
    eyes=frames[[1226,1239,1246,1253]].astype(float)
    cyan=(eyes[:,:,:,2]>eyes[:,:,:,0]+58)&(eyes[:,:,:,1]>eyes[:,:,:,0]+39)
    arcs=np.array([cyan[:,:,x:x+112].sum((1,2)) for x in (0,112)])
    assert np.all(np.diff(arcs)>0) and arcs[:,-1].min()>135,arcs
    # A strip of deep blue sky opens behind the departing blade.
    sky=frames[[1280,1298,1310,1326]].astype(float)
    dark=(sky.mean(3)<62).sum((1,2))
    assert np.all(np.diff(dark)>0) and dark[-1]>1800,dark
    assert cuts[527]['peak_9_frames']<6
    assert len(cuts)==17 and len(block)==21
    for indices,filename in [(STRIKE,'impact.jpg'),(RIFT,'rift.jpg')]:
        selector='+'.join(r'eq(n\,%d)'%i for i in indices)
        raw=decode('select='+selector+',scale=480:270:flags=lanczos')
        tiles=np.frombuffer(raw,'u1').reshape(2,4,270,480,3)
        board=tiles.transpose(0,2,1,3,4).reshape(540,1920,3)
        Image.fromarray(board).save(QA/filename,quality=95,subsampling=0)
    data=dict(cuts=cuts,impact_samples=STRIKE,beats=BEATS.tolist(),burst=IMPACTS[-1],
              eye_cyan_pixels=arcs.tolist(),dark_sky_pixels=dark.tolist(),rift_samples=RIFT,
              motion_per_beat=np.round(motion,3).tolist(),
              impact_deltas=[round(i,3) for i in block],
              average_rgb=samples.mean(axis=(1,2)).round(2).tolist(),passed=True)
    (QA/'cuts.json').write_text(json.dumps(data,indent=2)+'\n')
    print('17 transitions, peak delta',max(r['peak_9_frames'] for r in cuts.values()))
    print('Four beats',data['beats'],data['motion_per_beat'],data['average_rgb'])

if __name__=='__main__':
    main()
