"""Render the edit directly, with no dependency on a reference or older movie."""
from edit import FF,ROOT,locate
import stage
from PIL import Image
import argparse,subprocess
import numpy as np
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--width',type=int,default=1920)
    ap.add_argument('--start',type=int,default=0)
    ap.add_argument('--end',type=int,default=2400)
    ap.add_argument('--out',default='visual.mp4')
    ap.add_argument('--sample',nargs='+',type=float)
    args=ap.parse_args()
    assert 0<=args.start<args.end<=2400 and args.width%32==0
    stage.init()
    s=stage.s
    app=s.Render(args.width)
    if args.sample:
        s.story_time=s.output_time=lambda seconds:stage.clock(seconds*30)
        cells=Image.new('RGB',(4*288,162*((len(args.sample)+3)//4)))
        for j,f in enumerate(args.sample):
            from edit import EDL
            module=next(m for a,b,m,_ in EDL if a<=f<b)
            s.animate=lambda t:stage.sample(module,f)
            raw,n=app.frame(f/30,measure=True)
            im=Image.frombytes('RGB',app.size,raw).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            cells.paste(im.resize((288,162),Image.Resampling.LANCZOS),(j%4*288,j//4*162))
        cells.save(args.out,quality=94)
        return
    cmd=[FF,'-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-video_size','%dx%d'%app.size,
         '-framerate','60','-i','pipe:0','-vf','vflip','-c:v','libx264','-preset','veryfast','-crf','16',
         '-maxrate','14900k','-bufsize','19M','-pix_fmt','yuv420p','-threads','5','-movflags','+faststart',args.out]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as enc:
        for k in range(args.start,args.end):
            enc.stdin.write(app.frame(k/60.)[0])
            if k%120==0:print(k,locate(k),flush=True)
        enc.stdin.close()
        if enc.wait():raise RuntimeError('encoder')
if __name__=='__main__':main()
