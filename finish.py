"""Mux the rendered frames and foley. Verify all timestamps and decoded samples."""
from edit import FF, ROOT, table
from fractions import Fraction
import argparse
import hashlib
import json
import re
import subprocess
import wave
import numpy as np

def ff(*args):
    return subprocess.check_output([FF,'-v','error','-xerror','-y',*args],cwd=ROOT)

def check_time(video, size='1920x1080', rate=60):
    info=ff('-i',video,'-map','0:v','-c','copy','-f','framecrc','-').decode()
    assert '#dimensions 0: '+size in info and '#codec_id 0: h264' in info
    tb=Fraction(re.search(r'#tb 0: (\d+/\d+)',info)[1])
    pairs=sorted(tuple(map(int,line.split(',')[2:4])) for line in info.splitlines() if line.startswith('0,'))
    assert len(pairs)==40*rate
    for i,(pts,duration) in enumerate(pairs):
        assert pts*tb==Fraction(i,rate) and duration*tb==Fraction(1,rate),(i,pts,duration)
    return len(pairs)

def check():
    out='SlimeDuel.mp4'
    frames=check_time(out)
    manifest=table()
    assert manifest==json.loads((ROOT/'cuts.json').read_text(encoding='utf8'))
    assert manifest[-1]['output60'][1]==frames
    data=ff('-i',out,'-an','-vf','scale=160:90:flags=area','-fps_mode','passthrough',
            '-pix_fmt','rgb24','-f','rawvideo','-')
    rgb=np.frombuffer(data,'u1').reshape(frames,-1)
    assert rgb.shape[1]==160*90*3
    repeats=np.flatnonzero((rgb[1:]==rgb[:-1]).all(axis=1))+1
    flat=np.flatnonzero(np.ptp(rgb,axis=1)==0)
    with wave.open(str(ROOT/'effects.wav'),'rb') as w:
        assert w.getparams()[:4]==(2,2,48000,1920000)
        pcm=np.frombuffer(w.readframes(1920000),'<i2').astype('f4')/32768
    aac=np.frombuffer(ff('-i',out,'-map','0:a','-f','f32le','-'),'<f4')
    assert aac.shape==pcm.shape and np.max(abs(aac))<1
    cor=float(np.dot(aac,pcm)/(np.linalg.norm(aac)*np.linalg.norm(pcm)))
    assert cor>.98
    summary=dict(sha256=hashlib.sha256((ROOT/out).read_bytes()).hexdigest(),size=[1920,1080],
        seconds=frames/60,frames=frames,fps=60,segments=len(manifest),checked_pts=frames,
        decoded_checks_at_160x90=dict(repeats=repeats.tolist(),uniform_frames=flat.tolist()),
        stereo_samples=len(aac)//2,sample_rate=48000,peak=round(float(np.max(abs(aac))),5),
        foley_correlation=round(cor,6))
    (ROOT/'qa').mkdir(exist_ok=True)
    (ROOT/'qa/final.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf8',newline='\n')
    print(summary,flush=True)

def gallery():
    frames=[4,36,108,135,166,201,252,319,
            538,572,614,706,854,897,937,1168,
            1214,1294,1336,1376,1440,1536,1608,1740,
            1806,1938,1988,2048,2096,2194,2310,2386]
    expr='+'.join('eq(n,'+str(k)+')' for k in frames)
    vf="select='"+expr+"',scale=336:189:flags=lanczos,tile=4x8:padding=3:color=0x10121c"
    ff('-i','SlimeDuel.mp4','-vf',vf,'-frames:v','1','-q:v','2','qa/frames.jpg')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--verify-only',action='store_true')
    p.add_argument('--segments',action='store_true',help='Join four chapters and the aftermath')
    args=p.parse_args()
    if args.segments and not args.verify_only:
        cuts=[0,508,1206,1880,2336,2400]
        listing=''.join(f'file {name}.mp4\nduration {(y-x)/60:.9f}\n'
                        for name,x,y in zip('abcde',cuts,cuts[1:]))
        (ROOT/'qa/segments.txt').write_text(listing,encoding='ascii',newline='\n')
        ff('-f','concat','-safe','0','-i','qa/segments.txt','-map','0:v','-c','copy',
           '-movflags','+faststart','visual.mp4')
    if not args.verify_only:
        ff('-i','visual.mp4','-i','effects.wav','-map','0:v:0','-map','1:a:0',
           '-c:v','copy','-c:a','aac','-b:a','256k','-movflags','+faststart','SlimeDuel.mp4')
    check()
    gallery()
