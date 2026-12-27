"""Export five frame-aligned excerpts from the finished film."""
from pathlib import Path
import json, re, subprocess
import imageio_ffmpeg, numpy as np

ROOT=Path(__file__).resolve().parent
FF=imageio_ffmpeg.get_ffmpeg_exe()
SRC=ROOT/'SlimeDuel.mp4'
FPS,RATE=60,48000

def ff(*args):
    return subprocess.check_output([FF,'-v','error','-nostdin','-xerror',*map(str,args)])

def sample(path,first,N):
    # Decode the excerpt a second time and compare every frame with the main film.
    cut=f'trim=start_frame={first}:end_frame={first+N},setpts=PTS-STARTPTS,scale=160:90:flags=area'
    data=ff('-i',path,'-an','-vf',cut,'-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','-')
    return np.frombuffer(data,np.uint8).reshape(N,-1)

def export(name,START,END,record):
    N=END-START
    A,B=START*800,END*800
    OUT=ROOT/name
    mix=ROOT/'mix.wav'
    assert mix.is_file(),'Run foley.py then finish.py --audio-only before exporting'
    ft=f'[0:v]trim=start_frame={START}:end_frame={END},setpts=PTS-STARTPTS[v];'
    ft+=f'[1:a]atrim=start_sample={A}:end_sample={B},asetpts=PTS-STARTPTS,'
    ft+=f'afade=t=in:ns=1200,afade=t=out:ss={B-A-2400}:ns=2400[a]'
    ff('-y','-i',SRC,'-i',mix,'-filter_complex',ft,'-map','[v]','-map','[a]',
       '-c:v','libx264','-crf','14','-threads','4','-preset','veryfast','-pix_fmt','yuv420p',
       '-c:a','aac','-b:a','256k','-movflags','+faststart',OUT)
    stats=ff('-i',OUT,'-map','0:v:0','-an','-c:v','copy','-f','framecrc','-').decode()
    tb=re.search(r'#tb 0: (\d+)/(\d+)',stats)
    num,den=map(int,tb.groups())
    pts=sorted(int(l.split(',')[2]) for l in stats.splitlines() if l and l[0]!='#')
    assert len(pts)==N and all(ts*num*FPS==j*den for j,ts in enumerate(pts))
    f=sample(SRC,START,N)
    g=sample(OUT,0,N)
    delta=float(np.abs(f.astype('i2')-g).mean(axis=1).max())
    assert delta<4,delta
    audio=ff('-i',OUT,'-vn','-ac','2','-ar',RATE,'-f','f32le','-')
    x=np.frombuffer(audio,dtype='<f4').reshape(-1,2)
    assert abs(len(x)-N*800)<1024 and np.isfinite(x).all() and np.max(abs(x))>.01
    summary={'start_frame':START,'end_exclusive':END,'frames':N,'seconds':N/FPS,'fps':FPS,
             'max_frame_mean_rgb_error':delta,'audio_frames':len(x),'ok':True}
    (ROOT/'qa'/record).write_text(json.dumps(summary,indent=2)+'\n')
    print(summary)

if __name__=='__main__':
    export('Dragon.mp4',98,336,'dragon.json')
    export('Geyser.mp4',336,550,'geyser.json')
    export('Waterblade.mp4',740,1349,'excerpt.json')
    export('Impact.mp4',1056,1488,'impact.json')
    export('Rift.mp4',1213,1488,'rift.json')
