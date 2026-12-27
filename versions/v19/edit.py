"""V19 editorial clock in 1/30 second ticks, animated at two samples per tick."""
from pathlib import Path
from bisect import bisect_right
import json
import imageio_ffmpeg as ff
ROOT=Path(__file__).resolve().parent
FF=ff.get_ffmpeg_exe()
EDL=[
(0,25,'opening','五條發射虛式紫'),
(25,109,'opening','沿途樓群連鎖崩塌'),
(109,146,'opening','宿儺察覺來襲，架起雙臂'),
(146,227,'opening','接住紫，犁地後滑，防線斷裂'),
(227,286,'opening','煙塵散去，確認傷勢與再生'),
(286,383,'contact','同時結印，領域展開，神龕張口'),
(383,445,'contact','領域斬線和閃避'),
(445,529,'contact','衝拳、格擋、反擊、落地'),
(529,635,'contact','蒼吸引、赫折返、黑閃'),
(635,972,'assault','法輪、三對一、顎吐突襲與魔虛羅追斬'),
(972,1200,'zenith','爭奪空中的兩顆球，合併引爆')]
START=[a for a,_,_,_ in EDL]+[1200]
assert [b for _,b,_,_ in EDL]==START[1:]
def locate(k):
    assert 0<=k<2400
    return EDL[bisect_right(START,k*.5)-1][2],k*.5
def table():
    return [dict(title=title,output60=[2*a,2*b],module=m) for a,b,m,title in EDL]
if __name__=='__main__':
    (ROOT/'cuts.json').write_text(json.dumps(table(),ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
