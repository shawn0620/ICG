"""V20 editorial clock in 1/30 second ticks, animated at two samples per tick."""
from pathlib import Path
from bisect import bisect_right
import json
import imageio_ffmpeg as ff
ROOT=Path(__file__).resolve().parent
FF=ff.get_ffmpeg_exe()
EDL=[
(0,25,'opening','五條發射虛式紫'),
(25,58,'opening','紫穿入樓群'),
(58,74,'opening','掌後露出宿儺眼神'),
(74,88,'opening','側拍手腕鬆開，露出臂紋'),
(88,109,'opening','俯視樓群連鎖崩塌'),
(109,136,'opening','正面看雙掌向前張開'),
(136,146,'opening','紫逼近樓頂'),
(146,227,'opening','接住紫，犁地後滑，防線斷裂'),
(227,254,'opening','被推退，前臂受損與再生'),
(286,383,'contact','同時結印，領域展開，神龕張口'),
(383,445,'contact','領域斬線和閃避'),
(445,529,'contact','衝拳、格擋、反擊、落地'),
(529,635,'contact','蒼吸引、赫折返、黑閃'),
(635,972,'assault','法輪、三對一、顎吐突襲與魔虛羅追斬'),
(972,1200,'zenith','爭奪空中的兩顆球，合併引爆'),
(1200,1232,'opening','最後自爆後，煙散露出靠牆受傷的宿儺')]
# Scene ticks stay local to the animation. Output time is gapless.
START=[0]
for a,b,_,_ in EDL:START.append(START[-1]+b-a)
assert START[-1]==1200
def locate(k):
    assert 0<=k<2400
    i=bisect_right(START,k*.5)-1
    a,_,module,_=EDL[i]
    return module,a+k*.5-START[i]
def table():
    # These intervals identify the reference shots, not source images to render.
    cited={0:(1068,1093),25:(1093,1104),58:(1006,1017),74:(1030,1041),
           88:(1104,1112),109:(1052,1068),1200:(3038,3110)}
    return [dict(title=title,output60=[2*START[i],2*START[i+1]],module=m,
                 **({'reference30':list(cited[a])} if a in cited else {}))
            for i,(a,b,m,title) in enumerate(EDL)]
if __name__=='__main__':
    (ROOT/'cuts.json').write_text(json.dumps(table(),ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
