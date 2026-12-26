"""Generate the local hand-in draft and a separate, anonymized project note.

Run from the project root with Python 3.11+, ReportLab, Pillow, imageio-ffmpeg
and the Windows Microsoft JhengHei fonts. A public copy never reads group data.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import subprocess
from io import BytesIO
from PIL import Image
import imageio_ffmpeg
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont

ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
F=Path(os.environ.get('WINDIR',r'C:\Windows'))/'Fonts'
for name,file in [('J','msjh.ttc'),('B','msjhbd.ttc'),('C','consola.ttf')]:
    fm.registerFont(TTFont(name,str(F/file)))
W,H=A4
INK='#112E36'
GRAY='#455E65'
SEA='#006A71'
CORAL='#AA422D'
LIGHT='#EDF6F3'
GOLD='#FFCC68'
WHITE='#FFFFFF'
ticks=[4.12,6.6,7.55,10.17,11.15,12.7,15.93,16.91,17.65,17.94,18.29,20.77,22.88,27.23,28.5]
def shots():
    frame_ids=[round(t*60) for t in ticks]
    cmd=[imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-i','Starfruit.mp4','-an',
         '-vf',"select='"+'+'.join('eq(n,%d)'%i for i in frame_ids)+"',scale=1200:675:flags=lanczos",
         '-fps_mode','passthrough','-f','rawvideo','-pix_fmt','rgb24','pipe:1']
    raw=subprocess.check_output(cmd)
    size=1200*675*3
    assert len(raw)==size*len(ticks)
    return {t:Image.frombytes('RGB',(1200,675),raw[i*size:(i+1)*size]) for i,t in enumerate(ticks)}

def read(name):
    return json.loads(Path('qa',name+'.json').read_text(encoding='utf8'))

def build(images,public):
    raw=b'' if public else Path('report_data.json').read_bytes()
    data={} if public else json.loads(raw.decode('utf-8-sig'))
    team=data.get('members',[])
    group=data.get('group','').strip()
    final=bool(not public and group and data.get('confirmed') is True and team and
        data.get('youtube','').strip() and data.get('discussion','').strip() and
        all(all(m.get(k,'').strip() for k in ['name','student_id','role','contribution']) for m in team))
    name='Starfruit-public.pdf' if public else 'report.pdf'
    c=canvas.Canvas(name,pagesize=A4,pageCompression=1)
    c.setAuthor('Starfruit · ICG 2026')
    c.setTitle('星果  /  Starfruit')
    stats=read('final')
    motion=read('motion')
    sync=read('sync')
    gs=read('geometry')
    assert stats['passed'] and motion['verified_film_timestamps'] and len(gs)==14
    def rect(x,y,w,h,col):
        c.setFillColor(HexColor(col));c.rect(x,H-y-h,w,h,fill=1,stroke=0)
    def tx(x,y,string,size=11,color=INK,font='J',maxw=0):
        w=fm.stringWidth(string,font,size)
        if maxw and w>maxw:
            size*=maxw/w
            assert size>=8.3,(string,size)
        assert x+fm.stringWidth(string,font,size)<W-6,(string,x)
        c.setFont(font,size);c.setFillColor(HexColor(color));c.drawString(x,H-y,string)
    def p(y,msg,x=40,w=515,size=11.4,dy=18.4,stop=780,col=GRAY):
        line=''
        for ch in msg:
            full=fm.stringWidth(line+ch,'J',size)>w and ch not in '，。！？、」）'
            if full or ch=='\n':
                tx(x,y,line,size,col);y+=dy;line=''
            if ch!='\n':line+=ch
        if line:tx(x,y,line,size,col)
        assert y<=stop,(msg,y,stop)
        return y
    def pic(img,x,y,w):
        im=images[img] if isinstance(img,(int,float)) else img
        h=w*im.height/im.width
        buf=BytesIO();im.save(buf,'JPEG',quality=93,subsampling=0);buf.seek(0)
        c.drawImage(ImageReader(buf),x,H-y-h,w,h)
    def duo(y,a,b,la,lb):
        for i,(img,label) in enumerate([(a,la),(b,lb)]):
            x=40+262*i
            pic(img,x,y,253)
            tx(x,y+161,label,9.6,SEA,'B',253)
    def sub(y,title):
        rect(40,y-11,3,13,CORAL)
        tx(51,y,title,13.1,INK,'B')
    def code(y,lines):
        rect(40,y,515,22+len(lines)*14,INK)
        for i,line in enumerate(lines):
            tx(52,y+17+i*14,line,9.5,'#DBF4EE','C',491)
    def start(i,chapter,title):
        rect(40,33,515,1.2,SEA)
        tx(40,55,'STARFRUIT    /    '+chapter,10.3,SEA,'C')
        tx(491,55,'ICG   HW4',10,GRAY,'C')
        tx(40,95,title,23,INK,'B',512)
        rect(40,794,515,.55,'#BFD5D5')
        left='《星果》   公開技術版' if public else '《星果》   '+(group if final else '草稿 ・ 組別、分工、討論與成果連結待核對')
        tx(40,814,left,9,GRAY,'J',460)
        tx(509,814,'%02d / 06'%i,10,SEA,'C')
    def close():c.showPage()
    rect(0,0,W,H,INK)
    tx(39,54,'ICG 2026     /     HOMEWORK 04',12,GOLD,'C')
    tx(38,151,'星果',64,WHITE,'B')
    tx(209,150,'STARFRUIT',29,GOLD,'C')
    tx(40,191,'小紅龍和雪貂都想獨吞一顆果子，最後卻分到了一整朵花。',13,WHITE,'J')
    pic(28.5,0,228,W)
    rect(0,228+W*9/16,W,3,GOLD)
    tx(40,613,'OPENGL 3.3      1920 × 1080      60 FPS      30 S',12,GOLD,'C')
    if public:
        tx(40,671,'從小動作到湖面交鋒',23,WHITE,'B')
        tx(40,709,'角色表演、幾何著色器與水波模擬',13,WHITE)
        tx(40,780,'PUBLIC EDITION    /    ANIMATION & COMPUTER GRAPHICS',11,GOLD,'C')
    else:
        tx(40,660,group if group else 'Group ID   【請補充正式組別】',17,WHITE,'B')
        for i,m in enumerate(team):
            tx(40,696+29*i,m['name']+'       '+m['student_id'],14,WHITE,'B',510)
        if not final:tx(40,800,'報告草稿    /    請於繳交前確認組別、實際分工、討論與 YouTube 連結',10.6,GOLD)
    close()

    start(1,'STORY','只有一顆星果，該給誰？')
    p(130,'小紅龍盯著星果，慢慢伸出手。雪貂在旁邊眨了一下眼，搶先撈走果子。牠一邊跳過湖面，一邊回頭確認紅龍的位置。紅龍先壓低身體佯攻，再從上方俯衝，卻只撞起一片水花。',stop=180)
    duo(192,7.55,11.15,'07.55 秒    雪貂先碰到星果','11.15 秒    雪貂回頭，紅龍緊追在後')
    p(387,'雪貂把湖面凍成短短的冰道，滑出去後回身架盾。龍焰壓上冰面，裂縫從中心擴散。兩隻被衝擊波推開，星果則從中間彈上半空。這時鏡頭放掉追逐的兩位主角，改跟著果子掉進湖裡。',stop=435)
    duo(452,17.94,22.88,'17.94 秒    盾片分離，雙方被震開','22.88 秒    星果落水後長出花苞')
    sub(654,'故事的轉折來自碰撞')
    p(683,'同一顆星果先引起衝突，最後也解決了衝突。它撞進水面的位置正是花長出來的位置。兩隻看到花裡冒出更多星果，慢慢靠近，坐在花瓣上一起笑。',stop=726)
    p(749,'課堂示範以龍為主角。本片把視線、腳步和搶果的位置連在一起，讓觀眾從動作看懂兩隻在想什麼。',size=10.6,dy=16,stop=772)
    close()

    start(2,'GEOMETRY SHADER','一個輸入點如何變成一滴水')
    p(132,'CPU 送出粒子的出發位置、初速、年齡、尺寸和顏色。頂點著色器算出當下位置和速度。幾何著色器讀取一個點，依速度方向展開四個頂點，形成兩個相連的三角形。',stop=177)
    code(187,['layout(points) in;','layout(triangle_strip,max_vertices=4) out;','// Inside main, after the visibility test',
              'for(int j=0;j<4;j++){','    uv=vec2((j&1)*2-1,(j>>1)*2-1);',
              '    vec2 xy=m*(uv*vec2(info[0].z,1.))*gl_in[0].gl_PointSize*zoom;',
              '    gl_Position=p+vec4(xy*vec2(.5625,1.),0,0);','    c=col[0];kind=int(info[0].x+.5);','    EmitVertex();','}','EndPrimitive();'])
    p(394,'四組 uv 分別落在矩形的四個角。旋轉矩陣 m 來自投影速度，長軸跟著速度拉長。橫向乘上 9/16 補償寬高比。每呼叫一次 EmitVertex 就輸出一個角，最後結束整條三角帶。片段著色器再裁掉矩形外圍，加上水滴邊緣的反光。',stop=465)
    sub(489,'用同一個鏡位檢查幾何著色器')
    comp=Image.open('qa/geometry.jpg')
    pic(comp.crop((0,225,1200,450)),40,507,515)
    tx(40,621,'關閉粒子',10,SEA,'B');tx(214,621,'開啟粒子',10,SEA,'B');tx(386,621,'像素差放大兩倍',10,SEA,'B')
    impact=next(i for i in gs if abs(i['at']-17.84)<.001)
    p(650,f"破盾後 17.84 秒，相機和幾何模型保持不變。GPU 查詢記錄 {impact['triangles']:,} 個輸出三角形。以 800 × 450 渲染，比對任一色彩通道差值大於 8 的位置，有 {impact['pixels']:,} 個像素改變。右圖也包含後製光暈的連帶差異。",stop=716)
    tx(40,757,'starfruit.py   449–521, 644–647     /     verify_effects.py',10.3,SEA,'C')
    close()
    start(3,'CHARACTERS','讓兩隻都有自己的小動作')
    duo(122,4.12,6.6,'小紅龍低頭盯著果子，兩隻前爪往前伸','雪貂側過頭眨單眼，先讓觀眾看出牠的打算')
    sub(325,'用頭的方向和眨眼時間帶出個性')
    p(354,'紅龍看見果子就停不下來。牠的短角向後彎，圓臉上有一對琥珀色的眼睛。雪貂先觀察對手，才突然出手。牠的耳朵會分開轉，眼睛也可以各自閉上。搶果前，頭部輕輕偏向一側，只有一邊的眼瞼合起來。',stop=418)
    code(436,['lid=max(blink,wink if s>0 else 0.)','openeye=max(.001,1-lid)','if lid<=.72:',"    # The eye meshes carry a per-eye opening value in the material ID."])
    p(544,'兩邊的眼睛共用自然眨眼量，只有右側的模型部件讀取 wink。眼睛接近閉合時，改畫有弧度的細線，避免剩下一小段藍色虹膜。頭部、眉毛、眼睛和嘴巴使用同一顆頭骨的局部座標，轉頭時會一起移動。',stop=609)
    sub(639,'絨毛也要晚一點才停下來')
    p(669,'雪貂臉上有 21,300 束三角形短毛，身體和尾巴另有五組各 8,000 束。鼻口附近的毛較短，臉頰兩側較蓬鬆。彈簧以每秒 120 次更新，在踏地和破盾時受到脈衝。根部保持原位，毛尖才受風力和慣性影響，側逆光在輪廓附近補上一層暖色。',stop=749)
    tx(40,768,'starfruit.py    lathe_fur, pet, VERT     /     wavefield.py    fur_response',10,SEA,'C')
    close()

    start(4,'IMPACT','冰盾碎裂，湖面接住星果')
    duo(121,16.91,18.29,'16.91 秒    火焰貼著冰盾散開','18.29 秒    冰片墜落，兩隻分別向外彈開')
    sub(318,'怎麼讓盾先擋得住，再逐漸撐不住')
    p(346,'先在六角形內放入 32 個種子。每個種子和其他種子的垂直平分線決定一塊 Voronoi 區域。把各區域擠出厚度後，盾的外形剛好拼合。火舌碰到盾面時先裁掉穿到背面的部分，再沿表面射出火星。',stop=406)
    code(421,['shatter=max(0.,t-17.706)','split=smooth(16.64+d*.62,16.84+d*.62,t)','dt=max(0.,shatter-.09*d)','p=origin+v*dt-V(0,4.83*dt**2,0)'])
    p(525,'d 是碎片中心到盾心的距離。越靠外，裂痕越晚出現，飛離的時間也越晚。每片都有自己的平移速度和旋轉量，下墜距離隨時間平方增加。',stop=569)
    sub(601,'水面保留上一刻的速度')
    p(629,'星果落下時，先讓湖面下陷，再施加方向相反的脈衝。160 × 160 的網格記錄高度與速度，利用上下左右四個鄰點更新波形，邊界加強阻尼。著色器讀取波高與斜率，改變水面高度、倒影與折射方向。',stop=691)
    p(710,'連續的水幕負責近景輪廓。另用 112 滴粒子描出向外飛散的軌跡，用較小的回落脈衝模擬細波。這是局部水波模型，沒有計算完整三維流場。',size=10.8,dy=16.5,stop=765)
    close()

    start(5,'TESTS','哪些改動在成片裡看得出來？')
    duo(122,12.7,20.77,'追逐    冰道標出雪貂的移動方向','落水    飛散的水滴和湖面反射一起變化')
    sub(318,'問題一　手碰到了，觀眾卻沒看到')
    p(349,'第一版的星果從雪貂眼前穿過，搶到果子的時間很難判斷。第三版先把星果放在胸前，依前爪的世界座標決定位置，拋出時再往前和往上移。第 448 至 458 幀，星果中心與前爪的距離固定在 0.278 個場景單位。',stop=415)
    sub(434,'問題二　追逐時尾巴擋住紅龍')
    p(464,'斜前方鏡位會把龍和雪貂壓在同一條視線上。調整兩隻的前後距離，讓雪貂在起跑時收尾巴。落地間隔改為 0.37 至 1.00 秒，讓觀眾分得出短跳閃避、長跳和最後的冰滑。',stop=514)
    sub(548,'問題三　怎麼表現重擊，又不讓畫面真的卡住')
    p(578,'第 1056 至 1062 幀固定兩個身體中心，粒子仍在移動。約半秒後，紅龍向左退了 1.72，雪貂向右退了 1.65 個場景單位。破裂聲落在短暫收音之後，強化了反彈瞬間。',stop=632)
    rect(40,653,515,106,LIGHT)
    labels=[('影像',f"{stats['frames']:,} 幀逐幀解碼　空白 {len(stats['blank_frames'])} 幀　相鄰重複 {len(stats['duplicate_frames'])} 幀"),
            ('動作',f"取樣 {motion['poses_checked']} 個時刻　檢查抓取、視野、破碎和反推位移"),
            ('聲音',f"比對 {len(sync)} 段混音與解碼音訊　最大偏移 {max(abs(r['offset_samples']) for r in sync)} 個取樣")]
    for i,(k,v) in enumerate(labels):
        tx(55,680+i*29,k,11,SEA,'B');tx(106,680+i*29,v,11,INK,'J',424)
    close()

    start(6,'PRODUCTION','製作分工、討論與成果' if not public else '製作流程與成果')
    sub(138,'分工紀錄' if final else ('製作環節' if public else '平均分配建議，待組員確認'))
    if public:
        roles=[('故事與角色','設計盯果、眨眼、追逐和和好的節奏，以角色局部座標控制視線與動作。'),
               ('圖形與物理','建立幾何著色器、火焰、冰盾和湖面，分開檢查粒子輸出與碰撞時機。'),
               ('場景與輸出','整合浮島、花朵、音效與配樂，檢查 60 fps 時間軸和成片。')]
    else:
        roles=[(m['name']+' · '+m['role'],m['contribution']) for m in team]
    for i,(who,task) in enumerate(roles):
        y=167+i*59
        tx(40,y,who,11.2,SEA,'B',144)
        p(y,task,x=188,w=362,size=10.4,dy=16,stop=y+33)
    sub(358,'小組角色討論' if not public else '幾何著色器如何配合剪接')
    if public:
        text='破盾時，先讓兩個角色停下，火星與亮邊繼續移動。等到盾片散開，再讓兩個角色各自往外彈。開關粒子的同鏡比較，能清楚區分冰片本身和沿著飛行方向拉長的亮線。'
    else:
        text=data.get('discussion','').strip() or '【請補充實際討論紀錄】提案者提出的故事或方法、批評者指出的具體問題，以及協調者如何整合意見並作出決定。'
    p(389,text,size=11.0,dy=17.3,stop=484)
    sub(513,'成片與重建')
    tx(40,544,'《星果》 30 秒     1920 × 1080     60 fps     48 kHz 立體聲',11.2,INK,'B')
    url='https://github.com/shawn0620/ICG' if public else data.get('youtube','').strip()
    tx(40,568,url or 'YouTube    【請補充本組上傳的第三版影片網址】',10.7,SEA,'J',510)
    if url:c.linkURL(url,(40,H-573,553,H-553),relative=0)
    tx(40,592,'重建指令與版本資訊見 README.md。執行程式後可單獨產生特定鏡頭與 GPU 測試結果。',10.4,GRAY)
    sub(629,'參考資料與工具')
    p(658,'ICG 2026 HW4 課程簡報第 2–10 頁提供幾何著色器的圖元介面與輸出方式，第 11–16 頁列出討論、報告及繳交要求。視角、變換、材質、進階渲染與陰影參照本課程講義。',size=10.4,dy=16,stop=699)
    p(725,'本片的模型、動作與場景以 Python、ModernGL 和 GLSL 製作。Codex 協助程式、建模、分鏡、檢查與報告。配樂沿用同一專案先前以 Sound 生成的原創曲，音效以 NumPy 合成，最後由 FFmpeg 編碼。',size=10.4,dy=16,stop=775)
    close()
    c.save()
    if final:
        Path('report.sha256').write_text(hashlib.sha256(raw+b'\0'+Path(name).read_bytes()).hexdigest()+'\n',encoding='ascii')
    print(name,Path(name).stat().st_size,'public' if public else ('final' if final else 'draft'))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--public-only',action='store_true')
    opts=parser.parse_args()
    images=shots()
    build(images,True)
    if not opts.public_only:build(images,False)
