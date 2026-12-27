"""The only editorial clock. Half-open intervals in the supplied 30 fps MP4."""
from pathlib import Path
from bisect import bisect_right
import json,sys,subprocess
import imageio_ffmpeg as ff
ROOT=Path(__file__).resolve().parent
FF=ff.get_ffmpeg_exe()
EDL=[
 (1080,1250,"opening","發射、衝刺與撞地"),
 (1264,1394,"opening","樓頂翻轉、格擋與崩樓"),
 (1512,1605,"voidfight","雙方結印與神龕"),
 (1704,1776,"voidfight","紅色空間中的交叉斬擊"),
 (1820,1895,"voidfight","衝破斬網、近身反制"),
 (2075,2139,"rematch","蒼與街道追擊"),
 (2151,2267,"rematch","赫折返、重擊與法輪"),
 (2267,2380,"guardian","魔虛羅出場和斬擊"),
 (2412,2539,"guardian","追過高架、仰拍反擊"),
 (2644,2713,"zenith","空中夾擊"),
 (2776,2829,"zenith","赫升空"),
 (2862,2906,"zenith","兩座大樓間的爭奪"),
 (2949,3023,"zenith","雙色交會、爆炸")]
START=[0]
for a,b,_,_ in EDL:START.append(START[-1]+b-a)
assert START==[0,170,300,393,465,540,604,720,833,960,1029,1082,1126,1200]
def locate(k):
    assert 0<=k<2400
    i=bisect_right(START,k/2)-1
    a,b,m,_=EDL[i]
    return m,a+(k*.5-START[i])
def table():
    return [dict(title=title,source30=[a,b],output60=[2*START[i],2*START[i+1]],module=m) for i,(a,b,m,title) in enumerate(EDL)]
def cut(src,dst):
    assert Path(src).resolve()!=Path(dst).resolve()
    n=len(EDL)
    chains=['[0:v]split='+str(n)+''.join('[s%d]'%j for j in range(n)),
            '[0:a]asplit='+str(n)+''.join('[a%d]'%j for j in range(n))]
    for j,(a,b,m,_) in enumerate(EDL):
        length=(b-a)*1470
        chains.append(f'[s{j}]trim=start_frame={a}:end_frame={b},setpts=PTS-STARTPTS[v{j}]')
        chains.append(f'[a{j}]atrim=start_sample={a*1470}:end_sample={b*1470},asetpts=PTS-STARTPTS,afade=t=in:ns=94,afade=t=out:ss={length-149}:ns=149[b{j}]')
    chains.append(''.join(f'[v{i}][b{i}]' for i in range(n))+f'concat=n={n}:v=1:a=1[v][a]')
    subprocess.run([FF,'-v','error','-xerror','-y','-i',src,'-filter_complex',';'.join(chains),'-map','[v]','-map','[a]','-r','30','-c:v','libx264','-crf','13','-c:a','aac','-b:a','192k','-movflags','+faststart',dst],check=True)
if __name__=='__main__':
    (ROOT/'cuts.json').write_text(json.dumps(table(),ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
    if len(sys.argv)==3:cut(*sys.argv[1:])
