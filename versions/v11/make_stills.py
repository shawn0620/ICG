"""Extract 27 frames from the final movie. Use --check to audit only the index."""
from pathlib import Path
import argparse, json, re, subprocess

root=Path(__file__).resolve().parent
qa=root / 'qa'
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--check',action='store_true',help='Check the timeline without opening the video')
args=parser.parse_args()
page=(root/'storyboard.html').read_text(encoding='utf-8')
cuts=json.loads(re.search(r'const shots=(\[.*?\]);',page,re.S).group(1))
indices=[row[1] for row in cuts]
assert len(cuts)==27 and cuts[0][0]==0
assert all(isinstance(k,int) for row in cuts for k in row[:2])
assert all(row[0]<row[1]<end for row,end in zip(cuts,[row[0] for row in cuts[1:]]+[1800]))
posters={title:n for _,n,title,_ in cuts}
assert len(posters)==len(cuts)
# Keep the cover before the first push-in, and use the settled part of both
# close-ups. Leave at least three frames before and after the transitions.
assert 1394<=posters['雙龍捲']<=1396
assert 1402<=posters['紅方施壓']<=1406
assert 1422<=posters['藍方扳回']<=1425
assert 1695<=posters['歪掉的皇冠']<=1698
assert not set(indices).intersection((1146,1149,1152,1155,1159,1162,1165,1168,1172))
if args.check:
    print('Storyboard index verified:',len(cuts),'posters, cover frame',posters['雙龍捲'])
    raise SystemExit(0)

from PIL import Image
import imageio_ffmpeg as ff
qa.mkdir(exist_ok=True)
selector='+'.join('eq(n\\,%d)'%i for i in indices)
decoder=subprocess.Popen([ff.get_ffmpeg_exe(),'-nostdin','-loglevel','error','-xerror','-i',str(root/'SlimeDuel.mp4'),
                          '-map','0:v:0','-vf','select='+selector,'-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','pipe:1'],
                         stdout=subprocess.PIPE)
board=Image.new('RGB',(1440,270*((len(cuts)+2)//3)))
for i,row in enumerate(cuts,1):
    block=decoder.stdout.read(1920*1080*3)
    assert len(block)==1920*1080*3,(i,len(block))
    frame=Image.frombytes('RGB',(1920,1080),block)
    if row[1]==posters['雙龍捲']:
        frame.save(qa/'cover.jpg',quality=96,subsampling=0)
    card=frame.resize((480,270),Image.Resampling.LANCZOS)
    card.save(qa/('%02d.jpg'%i),quality=94,subsampling=0)
    board.paste(card,(((i-1)%3)*480,((i-1)//3)*270))
assert decoder.stdout.read()==b'' and decoder.wait()==0
board.save(qa/'storyboard.jpg',quality=95,subsampling=0)
print('Storyboard verified',len(indices),'frames')
