"""Mux the 35s master, export the four short replays and check the delivery."""
import sys, json, re, hashlib, wave
from pathlib import Path
from fractions import Fraction
import subprocess as sp
from imageio_ffmpeg import get_ffmpeg_exe
import numpy as np

def ff(*args):
    return sp.check_output([get_ffmpeg_exe(),'-y','-hide_banner','-v','error','-xerror',*args])

def timing(track,n):
    info=ff('-i',track,'-map','0:v','-c','copy','-f','framecrc','-').decode()
    assert '#dimensions 0: 1920x1080' in info and '#codec_id 0: h264' in info
    tb=Fraction(re.search(r'#tb 0: (\d+/\d+)',info)[1])
    pairs=sorted(tuple(map(int,r.split(',')[2:4])) for r in info.splitlines() if r.startswith('0,'))
    assert len(pairs)==n,(track,len(pairs),n)
    for i,(pts,dur) in enumerate(pairs):
        assert pts*tb==Fraction(i,60) and dur*tb==Fraction(1,60),(i,pts,dur,tb)
    return n

movie='SlimeDuel.mp4'
clip='Graze.mp4'
# First frame, length. Align exactly to the 60 Hz delivery clock.
EXCERPTS={'Dragon.mp4':(96,240),'Breath.mp4':(855,273),'Clash.mp4':(1398,420)}

def mux():
    ff('-i','visual.mp4','-i','qa/graze.wav','-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','256k',
       '-ar','48000','-ac','2','-movflags','+faststart',movie)
    for file,(first,n) in EXCERPTS.items():
        ff('-ss',f'{first/60:.6f}','-i',movie,'-t',f'{n/60:.6f}','-map','0:v','-map','0:a',
           '-c:v','libx264','-preset','veryfast','-crf','15','-threads','4','-pix_fmt','yuv420p',
           '-af',f'afade=in:st=0:d=0.04,afade=out:st={n/60-.12:.6f}:d=0.12',
           '-c:a','aac','-b:a','256k','-movflags','+faststart',file)
    # Hold the near miss from the first reflection to the crest of the two waves.
    ff('-ss','20.25','-i',movie,'-t','9.25','-map','0:v','-map','0:a','-c:v','copy',
       '-af','afade=in:st=0:d=0.076,afade=out:st=8.98:d=0.27','-c:a','aac','-b:a','256k',
       '-movflags','+faststart',clip)
    try:timing(clip,555)
    except AssertionError:
        ff('-ss','20.25','-i',movie,'-t','9.25','-map','0:v','-map','0:a','-c:v','libx264',
           '-preset','fast','-crf','14','-threads','4','-pix_fmt','yuv420p',
           '-af','afade=in:st=0:d=0.076,afade=out:st=8.98:d=0.27','-c:a','aac','-b:a','256k',
           '-movflags','+faststart',clip)

def verify():
    timing(movie,2100)
    timing(clip,555)
    ff('-i',clip,'-f','null','-')
    audio=np.frombuffer(ff('-i',movie,'-vn','-f','f32le','-'),'<f4').reshape(-1,2)
    assert len(audio)>=1680000 and len(audio)<1681024 and np.isfinite(audio).all() and np.max(abs(audio))<1.
    raw=ff('-i',movie,'-an','-vf','scale=160:90:flags=area','-pix_fmt','rgb24','-fps_mode','passthrough','-f','rawvideo','-')
    frames=np.frombuffer(raw,'u1').reshape(2100,90*160*3)
    stills=(np.flatnonzero(np.all(frames[1:]==frames[:-1],axis=1))+1).tolist()
    flat=np.flatnonzero(np.ptp(frames,axis=1)<2).tolist()
    assert not flat and not stills,(flat,stills)
    sha=lambda f:hashlib.sha256(Path(f).read_bytes()).hexdigest()
    report=dict(sha256=sha(movie),clip_sha256=sha(clip),size=[1920,1080],seconds=35,checked_video_pts=2100,
         video_hz=60,clip_frames=555,repeated=stills,flat=flat,audio_hz=48000,decoded_samples=len(audio),
         peak=float(np.max(abs(audio))))
    for file,(first,n) in EXCERPTS.items():
        timing(file,n)
        ff('-i',file,'-map','0:v','-map','0:a','-f','null','-')
        report[file]={'frames':n,'first':first,'sha256':sha(file)}
    if Path('qa/graze.wav').is_file():
        with wave.open('qa/graze.wav') as w:
            assert (w.getnchannels(),w.getframerate(),w.getnframes())==(2,48000,1680000)
            mix=np.frombuffer(w.readframes(1680000),'<i2').astype('f')/32768
        corr=np.corrcoef(audio[:1680000].ravel(),mix)[0,1]
        assert corr>.987
        report['mix_correlation']=round(float(corr),6)
    print(report,flush=True)
    Path('qa/verified.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8',newline='\n')

def posters():
    shots=json.loads(re.search(r'const shots=(\[\[.*?\]\]);', Path('storyboard.html').read_text(encoding='utf8'))[1])
    assert len(shots)==30
    assert all(a<=k<b for (a,k,*_),(b,*_) in zip(shots,shots[1:]+[[2100]]))
    def select(frames):
        return "select='"+"+".join('eq(n,%d)'%x for x in frames)+"'"
    ff('-i',movie,'-vf',select([x[1] for x in shots])+',scale=480:270:flags=lanczos',
       '-fps_mode','passthrough','-q:v','2','qa/%02d.jpg')
    ff('-ss','24.866667','-i',movie,'-frames:v','1','-q:v','2','qa/cover.jpg')
    panels=[1492,1530,1570,1632,1689,1750]
    ff('-i',movie,'-vf',select(panels)+',scale=480:270:flags=lanczos,tile=3x2:padding=3:color=0x171226',
       '-frames:v','1','-q:v','2','qa/angles.jpg')
    assert all(Path(f'qa/{k+1:02}.jpg').stat().st_size>1000 for k in range(len(shots)))
    print('30 shots verified')
if __name__=='__main__':
    if '--verify-only' not in sys.argv:
        mux()
        posters()
    verify()
