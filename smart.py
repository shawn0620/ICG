"""Fast lossless reuse of the unmodified V11 GOPs. Full rebuild also works without V11."""
import subprocess as sp
from pathlib import Path
import numpy as np
import slime as s

SRC='../SlimeDuel_Aurora/visual.mp4'
SEG={'wyrm':(0,379),'air':(841,1146),'dodge':(1215,1412),'clash':(1412,1776)}
# Half-open output frame ranges and first frames of untouched V11 keyframe groups.
CUTS=[('wyrm',0,379,None),('lake',379,841,379),('air',841,1146,None),
      ('meteor',1146,1215,1146),('dodge',1215,1412,None),
      ('clash',1412,1776,None),('end',1776,2100,1476)]

def ff(*args):
    return sp.check_output([s.iof.get_ffmpeg_exe(),'-hide_banner','-v','error','-xerror','-y',*map(str,args)])
def check(name,n):
    rows=[r for r in ff('-i',name,'-map','0:v','-c','copy','-f','framecrc','-').decode().splitlines() if r.startswith('0,')]
    assert len(rows)==n,(name,len(rows),n)
    assert sorted(int(r.split(',')[2]) for r in rows)==[256*i for i in range(n)]
def join():
    rows=['ffconcat version 1.0']
    for name,first,last,source in CUTS:
        movie='qa/'+name+'.mp4'
        if source is not None:
            ff('-ss',f'{source/60:.6f}','-i',SRC,'-an','-c:v','copy','-frames:v',last-first,movie)
        check(movie,last-first)
        rows.extend(['file '+name+'.mp4','duration %.9f'%((last-first)/60)])
    Path('qa/edl.txt').write_text('\n'.join(rows)+'\n')
    ff('-f','concat','-safe','0','-i','qa/edl.txt','-map','0:v','-an','-c','copy','-movflags','+faststart','visual.mp4')
    check('visual.mp4',2100)

def render(name,A,B):
    assert Path(SRC).is_file()
    x=np.linspace(1255,1330,751)
    y=np.array([s.original_frame(k) for k in x])
    assert np.all(np.diff(y)>0) and (y[0],y[-1])==(1255,1270)
    x=np.linspace(1434,1752,3181)
    y=np.array([s.original_frame(k) for k in x])
    assert np.all(np.diff(y)>0) and (y[0],y[-1])==(1374,1452)
    camera=s.Render(1920)
    args=[s.iof.get_ffmpeg_exe(),'-v','error','-y','-f','rawvideo','-pixel_format','rgb24',
          '-video_size','1920x1080','-framerate','60','-i','pipe:0','-vf','vflip','-c:v','libx264',
          '-threads','4','-preset','fast' if name=='clash' else 'veryfast','-pix_fmt','yuv420p','-crf','18','-movflags','+faststart','qa/'+name+'.mp4']
    with sp.Popen(args,stdin=sp.PIPE) as enc:
        for k in range(A,B):
            enc.stdin.write(camera.frame(k/60.)[0])
            if k%30==0: print('rendered',k,flush=True)
        enc.stdin.close()
        if enc.wait():raise RuntimeError('video encoding')
    check('qa/'+name+'.mp4',B-A)

if __name__=='__main__':
    import sys
    Path('qa').mkdir(exist_ok=True)
    for name in sys.argv[1:] or ('wyrm','air','dodge','clash','join'):
        if name=='join': join()
        else: render(name,*SEG[name])
