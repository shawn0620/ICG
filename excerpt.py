"""Export four action excerpts and a second grade of the same 3.6-second shot."""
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

def export_two_beat():
    # Both cuts share the exact AAC stream. Re-render only the camera moves
    # and the two looks between the frame handles of the contact shot.
    from slime import Render
    render=Render(1920,two_beat=True)
    target=ROOT/'TwoBeat.mp4'
    ref=ROOT/'Impact.mp4'
    graph=('[0:v]trim=start_frame=1116:end_frame=1202,setpts=PTS-STARTPTS[start];'
           '[1:v]vflip,format=yuv420p,setpts=PTS-STARTPTS[alt];'
           '[0:v]trim=start_frame=1267:end_frame=1332,setpts=PTS-STARTPTS[end];'
           '[start][alt][end]concat=n=3:v=1:a=0[out]')
    enc=subprocess.Popen([FF,'-v','error','-xerror','-y','-i',str(SRC),
        '-f','rawvideo','-pixel_format','rgb24','-video_size','1920x1080',
        '-framerate','60','-i','pipe:0','-i',str(ref),'-filter_complex',graph,
        '-map','[out]','-map','2:a:0','-r','60','-c:v','libx264','-crf','14',
        '-threads','4','-preset','veryfast','-pix_fmt','yuv420p',
        '-c:a','copy','-movflags','+faststart',str(target)],stdin=subprocess.PIPE)
    with enc.stdin:
        for i in range(1202,1267):
            enc.stdin.write(render.frame(i/FPS)[0])
    assert enc.wait()==0
    ref_frames=sample(ref,0,216).astype('i2')
    alt_frames=sample(target,0,216)
    delta=np.abs(alt_frames-ref_frames).mean(axis=1)
    assert max(delta[:86].max(),delta[151:].max())<4.
    assert delta[95:103].mean()>15 and delta[120:130].mean()>25
    def sound(movie):
        return ff('-i',movie,'-vn','-f','f32le','-')
    assert sound(ref)==sound(target)
    stats=ff('-i',target,'-map','0:v:0','-an','-c:v','copy','-f','framecrc','-').decode()
    num,den=map(int,re.search(r'#tb 0: (\d+)/(\d+)',stats).groups())
    pts=sorted(int(l.split(',')[2]) for l in stats.splitlines() if l and l[0]!='#')
    assert len(pts)==216 and all(t*num*FPS==j*den for j,t in enumerate(pts))
    result=dict(start_frame=1116,end_exclusive=1332,frames=len(pts),fps=FPS,
                seconds=3.6,identical_decoded_audio=True,looks=['ice','ember'],ok=True)
    (ROOT/'qa'/'two-beat.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result)

if __name__=='__main__':
    export('Dragon.mp4',98,336,'dragon.json')
    export('Geyser.mp4',336,584,'geyser.json')
    export('Waterblade.mp4',797,1342,'excerpt.json')
    export('Impact.mp4',1116,1332,'impact.json')
    export_two_beat()
