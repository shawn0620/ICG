"""Extract the storyboard directly from the final encoded movie. All indices are zero based."""
from pathlib import Path
from PIL import Image
import json, re, subprocess, imageio_ffmpeg as ff

root=Path(__file__).resolve().parent
qa=root / 'qa'
qa.mkdir(exist_ok=True)
page=(root/'storyboard.html').read_text(encoding='utf-8')
cuts=json.loads(re.search(r'const shots=(\[.*\]);',page).group(1))
indices=[row[1] for row in cuts]
assert len(set(indices))==len(cuts) and indices==sorted(indices)
assert all(row[0]<=row[1]<end for row,end in zip(cuts,[row[0] for row in cuts[1:]]+[1800]))
selector='+'.join('eq(n\\,%d)'%i for i in indices)
decoder=subprocess.Popen([ff.get_ffmpeg_exe(),'-nostdin','-loglevel','error','-xerror','-i',str(root/'SlimeDuel.mp4'),
                          '-map','0:v:0','-vf','select='+selector,'-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','pipe:1'],
                         stdout=subprocess.PIPE)
board=Image.new('RGB',(1440,270*((len(cuts)+2)//3)))
for i,row in enumerate(cuts,1):
    block=decoder.stdout.read(1920*1080*3)
    assert len(block)==1920*1080*3,(i,len(block))
    frame=Image.frombytes('RGB',(1920,1080),block)
    if row[2]=='穿過水環':
        frame.save(qa/'cover.jpg',quality=96,subsampling=0)
    card=frame.resize((480,270),Image.Resampling.LANCZOS)
    card.save(qa/('%02d.jpg'%i),quality=94,subsampling=0)
    board.paste(card,(((i-1)%3)*480,((i-1)//3)*270))
assert decoder.stdout.read()==b'' and decoder.wait()==0
board.save(qa/'storyboard.jpg',quality=95,subsampling=0)
print('Storyboard verified',len(indices),'frames')
