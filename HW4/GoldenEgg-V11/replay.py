"""Read-only replay of main's own edit; lightweight terrain tessellation for laptop playback."""
import os,sys,time,inspect,textwrap,subprocess
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'main'))
os.environ.setdefault('DUEL_WIDTH','1280')
os.environ.setdefault('DUEL_FPS','30')
os.environ['DUEL_DRAFT']='1'
import fight as H,film40 as F,slime as S,combat as C,fx,ground,world
import numpy as np, imageio_ffmpeg as ff
def replace(m,fn,changes):
    src=textwrap.dedent(inspect.getsource(fn))
    for a,b in changes:
        assert a in src,a
        src=src.replace(a,b)
    temp={}
    exec(compile(src,fn.__name__+'_lod','exec'),vars(m),temp)
    return temp[fn.__name__]
# Keep all three locations, camera path, held frames, cut planes, post and combat choreography.
fx.pillar=replace(fx,fx.pillar,[('nx, ny = (2, 3) if carve else (1, 1)','nx, ny = 1, 1'),('13, min(maxrows, max(6, int(height * 1.5)))','9, min(10,maxrows, max(5, int(height * .55)))')])
ground.slabs=replace(ground,ground.slabs,[('step = .46','step = .87')])
oldrb=ground.rubble
ground.rubble=lambda p:np.ascontiguousarray(oldrb(p)[::4])
oldtree=world.Land.trees
world.Land.trees=lambda s:np.ascontiguousarray(oldtree(s)[::3])
world.PANO_SIZE=(2048,640)
F.Theatre.__init__=replace(F,F.Theatre.__init__,[('super().__init__(SIZE[0])','slime.Render.__init__(self,SIZE[0])'),('4096, 4096','1536, 1536'),('3072, 3072','1024, 1024'),('slime.rock_mesh(11, 3)','slime.rock_mesh(11, 1)')])
F.previous=lambda t:(None,*H.camera(H.story(F.NOW)),1.,1.)
F.Theatre.frame40=replace(F,F.Theatre.frame40,[('combat.stage(WARP(NOW))','previous(WARP(NOW))')])
F.DUMP_SHIFT=H.OPEN
def run(name,mode=None,lo=0,hi=1200):
    s=time.time();app=F.Theatre()
    print('ready',round(time.time()-s,1),app.size,flush=True)
    proc=subprocess.Popen([ff.get_ffmpeg_exe(),'-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','%dx%d'%app.size,'-r',str(F.FPS),'-i','-','-an','-c:v','libx264','-threads','5','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(root/(name+'.mp4'))],stdin=subprocess.PIPE)
    try:
        for i in range(lo,hi):
            t=i/F.FPS
            im=app.frame40(H.unscreen(t)) if not mode else mode(app,t)
            proc.stdin.write(im.tobytes())
            if i%15==0 or i==lo+2:
                print(i,round(time.time()-s,2),flush=True)
                im.resize((480,270)).save(root/(name+'_%04d.jpg'%i),quality=92)
    finally:
        proc.stdin.close()
        if proc.wait():raise RuntimeError('encoder')
    print('complete',time.time()-s)
if __name__=='__main__':run('originalPicture')
