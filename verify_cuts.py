"""Audit decoded cuts and the rapid monochrome montage. All indices start at zero."""
from pathlib import Path
import json
import subprocess
import numpy as np
import imageio_ffmpeg
from PIL import Image

ROOT=Path(__file__).resolve().parent
QA=ROOT/'qa'
from slime import CUTS,TRAVEL,output_time,INK_CUTS,animate,story_time,track_time,cam,pressure_centre,V
CUT_FRAMES=sorted(int(np.ceil(output_time(c[0])*60-1e-6)) for c in CUTS+TRAVEL+((9.73,),))
STRIKE=[(a+b-1)//2 for a,b in zip(INK_CUTS,INK_CUTS[1:])]
RIFT=[1229,1247,1257,1265,1298,1310,1336,1438]
CONTEST=[457,478,497,519,1396,1413,1432,1451]
SHOWCASE=[176,232,491,778,858,1396,1695,1785]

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
    block=delta[INK_CUTS[0]:INK_CUTS[-1]+1]
    motion=[delta[i+1:j].mean() for i,j in zip(INK_CUTS,INK_CUTS[1:])]
    # Do not count edits themselves as movement. Every brief view contains
    # live animation, and each cut must change the composition measurably.
    cuts_in_ink=delta[list(INK_CUTS)]
    assert block.min()>.6 and min(motion)>1.2,(block,motion)
    assert min(cuts_in_ink)>18,cuts_in_ink
    samples=frames[STRIKE].astype(float)
    ink=frames[INK_CUTS[0]:INK_CUTS[-1]].astype(float)
    black=(ink.max(3)<62).mean((1,2))
    paper=(ink.min(3)>191).mean((1,2))
    # One print across all views. The fine red fringe is kept separate from
    # the white highlight and the hard black shapes. Test the whole montage.
    spread=np.ptp(ink,axis=3).mean((1,2))
    assert max(spread)<32 and min(black)>.044 and min(paper)>.046,(spread,black,paper)
    restored=frames[1178].astype(float)
    assert np.ptp(restored,axis=2).mean()>56
    # Track the dense white core, excluding isolated sparks and highlights
    # on the characters. Compare with the world-space contact projected by
    # the live camera. After frame 1440 the core turns translucent violet.
    centres=[]
    for j in (1396,1413,1432):
        mask=frames[j,43:95,70:154].min(axis=-1)>236
        density=np.lib.stride_tricks.sliding_window_view(mask,(9,9)).sum((2,3))
        assert density.max()>64
        yy,xx=np.nonzero(density>=.93*density.max())
        pixel=np.array([74.5+xx.mean(),47.5+yy.mean()])
        t=story_time(track_time(j/60))
        _,eye,target,lens,bank,*_=animate(t)
        x,y,z,w=cam(eye,target,lens,bank)@V(*pressure_centre(j/60),1.)
        projected=np.array([(x/w+1)*112,(1-y/w)*63])
        assert np.linalg.norm(pixel-projected)<3,(j,pixel,projected)
        centres.append(round(float(pixel[0]),3))
    assert abs(centres[0]-112)<3 and centres[1]>116 and centres[2]<108,centres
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
    assert len(cuts)==21 and len(block)==27
    # The four additional changes isolate the caster on each reversal.
    red,blue=frames[[1404,1424],26:97,71:152].astype(float)
    assert (red[:,:,0]-red[:,:,2]).mean()>40
    assert (blue[:,:,2]-blue[:,:,0]).mean()>40
    eye=frames[858,15:94,64:167].astype(float)
    molten=(eye[:,:,0]>178)&(eye[:,:,2]<99)&(eye[:,:,0]-eye[:,:,1]>47)
    assert molten.sum()>120, molten.sum()
    sheets=[(STRIKE,'impact.jpg'),(RIFT,'rift.jpg'),(CONTEST,'contest.jpg'),(SHOWCASE,'showcase.jpg')]
    indices=sorted(set(frame for order,_ in sheets for frame in order))
    selector='+'.join(r'eq(n\,%d)'%i for i in indices)
    raw=decode('select='+selector+',scale=480:270:flags=lanczos')
    cards=np.frombuffer(raw,'u1').reshape(len(indices),270,480,3)
    for order,filename in sheets:
        tiles=cards[[indices.index(frame) for frame in order]].reshape(2,4,270,480,3)
        board=tiles.transpose(0,2,1,3,4).reshape(540,1920,3)
        Image.fromarray(board).save(QA/filename,quality=95,subsampling=0)
    data=dict(cuts=cuts,showcase_samples=SHOWCASE,eye_magma_pixels=int(molten.sum()),impact_samples=STRIKE,ink_cuts=INK_CUTS,burst=INK_CUTS[-1],
              max_ink_rgb_spread=round(float(max(spread)),3),clash_centres_224w=centres,
              eye_cyan_pixels=arcs.tolist(),dark_sky_pixels=dark.tolist(),rift_samples=RIFT,
              motion_per_shot=np.round(motion,3).tolist(),
              impact_deltas=[round(i,3) for i in block],
              average_rgb=samples.mean(axis=(1,2)).round(2).tolist(),passed=True)
    (QA/'cuts.json').write_text(json.dumps(data,indent=2)+'\n')
    print('21 transitions, peak delta',max(r['peak_9_frames'] for r in cuts.values()))
    print('Eight ink views',STRIKE,'motion',data['motion_per_shot'],'clash centres',centres)

if __name__=='__main__':
    main()
