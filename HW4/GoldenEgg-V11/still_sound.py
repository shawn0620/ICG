"""Mix the team's isolated performances against picture frames, once per line."""
from reference_sound import read,write,p
from scipy.ndimage import uniform_filter1d
import numpy as np
import subprocess,json
import imageio_ffmpeg
from scipy.signal import butter,sosfilt

rng=np.random.default_rng(5)
sr=48000
N=sr*40
out=np.zeros((N,2));T=np.arange(N)/sr
src=read(p/'surge_fx.wav')
def splice(a,b,offset,gain=1.,fade=.024):
    s=round(a*sr/30);l=round((b-a)*sr/30);j=round(offset*sr/30)
    seg=src[j:j+l];t=np.arange(len(seg))/sr
    out[s:s+len(seg)]+=seg*(gain*np.clip(np.minimum(t,t[-1]-t)/fade,0,1))[:,None]
def fx(t,x,vol,pan=0):
    k=round(t*sr);count=min(len(x),N-k)
    if count<=0:return
    env=np.minimum(1.,np.minimum(np.arange(count)/88,np.arange(count)[::-1]/160))
    out[k:k+count]+=(x[:count]*env*vol)[:,None]*np.sqrt([1-pan,1+pan])
def tone(t,d,low,high,k,pan=0,decay=5):
    a=np.arange(round(d*sr))/sr/d
    q=2*np.pi*np.cumsum(low+(high-low)*np.exp(-5*a))/sr
    fx(t,(np.sin(q)+.13*np.sin(2*q))*np.exp(-decay*a),k,pan)
def wind(t,d,f,v,pan=0,r=.7):
    n=round(sr*d);a=np.arange(n)/n
    y=sosfilt(butter(2,[f,5*f],btype='bandpass',fs=sr,output='sos'),rng.normal(size=n))
    fx(t,y/np.std(y)*np.exp(-((a-r)/.2)**2),v,pan)
def pulse(t,k,pan=0):
    tone(t,.54,46,209,.37*k,pan)
    tone(t+.02,.31,73,155,.14*k,pan)
    wind(t,.47,61,.13*k,pan,.092)
    wind(t,.19,435,.093*k,pan,.04)
    wind(t,.07,1800,.052*k,pan,.08)


# Source offset is in *displayed* frames, without the 31-frame pre-roll.
for a,b,j,gain in [(81,275,0,1.15),(308,563,396,.94),(568,654,186,.94),(842,986,253,.93),(1133,1200,1133,.38)]:
    splice(a,b,j,gain,.09)
# Falling prize, two converging air passes, compressed gel and release.
wind(.02,1.43,130,.053,0,.56)
wind(.19,1.11,624,.018,.16,.48)
tone(.11,1.17,55,137,.076,0,1.6)
for fr,d in [(41,-1),(61,1)]:
    wind(fr/30-.07,.74,151,.068,d*.54,.66)
    wind(fr/30+.16,.60,471,.037,-d*.38,.56)
    tone((fr+9)/30,.44,49,161,.085,d*.25,2.9)
wind(2.41,1.36,62,.059,0,.66)
pulse(112/30,.56)
pulse(129/30,1.03)
wind(129/30,.61,102,.068,.05,.21)
wind(8.74,1.,238,.042,.42)
wind(9.49,.49,680,.033,.34,.46)
wind(18.61,.62,321,.035,-.43)
for f,k in [(171,.36),(178,.49),(221,.87),(325,.63),(432,1.18),(515,.97),(530,.81)]:
    pulse(f/30,k)
for j,f in enumerate([449,455,461,466,471,475,479,483,486,489,492,495]):
    pan=.34*(-1)**j
    wind(f/30,.078,320,.091,pan,.16)
    tone(f/30,.15,48,138,.20,pan,3.8)
for i,s in ((655,-.5),(668,.5)):
    t=i/30
    wind(t-.23,.29,104,.06,s,.51)
    wind(t-.24,.32,285,.084,s,.54)
    pulse(t,.96,s)
    wind(t+.005,.52,315,.056,s,.22)
for n,i in enumerate([699,708,716,720,726,729,733,736,739,741,743,745,747,749,751,752,754,755,757,758,760,762,764,767]):
    t=i/30;side=(-1 if n%2==0 else 1)
    # Keep the earlier and later sound-design passes repeatable.
    if n==0:
        previous_rng=rng
        rng=np.random.default_rng(649)
    strength=(1. if n<4 else .68 if n<8 else .415 if n<14 else .29)
    if n==3:strength=1.16
    if n==23:strength=.91
    wind(t-.173,.21,183+7*n,.084*strength,side*.64,.59)
    wind(t-.097,.126,782,.032*strength,side*.26,.58)
    wind(t,.115,508+18*n,.102*strength,.17*side,.09)
    tone(t,.19,56+(n%5)*6,171+(n%7)*12,.205*strength,-side*.19,3.4)
    if n<8 or n in (10,14,18,23):
        pulse(t,.86*strength,side*.24)
        wind(t+.005,.245,164,.069*strength,-side*.59,.24)
    if n==23:
        # Keep subsequent V5 effects sample-identical. Advance its noise stream
        # for the superseded 24 passes and seven three-layer hits.
        rng=previous_rng
        rng.normal(size=24*round(sr*.36)+7*round(sr*(.47+.19+.07)))
wind(25.05,1.1,73,.063,.2,.46)
# Air becomes muffled under the mass, followed by two strained heartbeats.
for i in [784,807]:
    t=i/30
    tone(t,.305,54,127,.132,0,3)
    tone(t+.122,.213,47,108,.087)
    wind(t,.272,66,.022)
wind(26.93,.55,465,.031,.12)
for j in range(15):
    t=27.37+j*.054;pan=.6*(-1)**j
    wind(t,.082,1210+.41*j,.066,pan,.19)
    wind(t,.045,472,.05,pan,.15)
pulse(27.425,.66)
wind(27.79,.69,130,.085,0,.63)
pulse(845/30,1.02)
# Petals continue across the last original cut; the final blade strikes the shell.
wind(32.31,1.13,492,.043,.27,.42)
for j in range(12):wind(32.51+.054*j,.19,874,.023,.74-.11*j,.24)

# Keep the noise cursor stable for every earlier shot.
rng.normal(size=round(sr*(.65+.42+6*(.088+4*.044)+.73+1.51+.73)))
# Camera-relative air rush and the decay of each hit span the next camera move.
for s in (-1,1):
    n=sosfilt(butter(2,[68,660],fs=sr,btype='bandpass',output='sos'),rng.normal(size=N))
    n/=np.std(n)
    f=np.interp(T,[0,2.8,3.6,4,6.9,7.79,8.59,9.63,10.32,11.4,14.43,16.8,17.55,18.3,19.1,19.65,20.7,21.3,22.74,24.72,25.8,26.64,27.53,28.45,30.2,32.78,33.6,34.0,35.46,37.5,39.89],
        [.009,.009,.035,.007,.018,.044,.039,.013,.033,.006,.032,.015,.032,.045,.064,.024,.029,.041,.018,.034,.012,.005,.01,.026,.041,.033,.012,.003,.007,.016,.001])
    fx(0,n*f,.78,.65*s)
for frame,side,k in [(257,.42,.71),(291,.42,.5),(558,-.4,.24),(583,-.56,1.12),(633,-.32,.64),(639,-.12,1.05),(727,0,.51),(757,.39,.45),(768,.01,.86),(848,0,.47),(981,.58,.95),(996,.2,.53),(1171,-.32,.19)]:
    pulse(frame/30,k,side)
for a,b in [(7.53,9.11),(17.48,19.55),(21.08,22.27),(23.52,25.94),(27.54,28.91),(32.21,33.12)]:
    wind(a,b-a,74,.076,-.17,.43)
    wind(a+.07,b-a,455,.032,.43,.56)
    tone(a,b-a,48,112,.082,0,1.55)
for i in range(14):
    wind(19.43+i*.036,.16,640,.030,np.sin(i)*.61,.25)
wind(32.67,.91,381,.046,.37,.31)




# Keep the legacy noise seeds for unchanged foley. New layers follow the visible contacts.
for i,s in ((681,-.5),(691,.5)):
    t=i/30
    wind(t-.18,.226,285,.084,s,.54)
    pulse(t,.89,s)
    wind(t,.31,342,.048,s,.19)
for j,i in enumerate([605,608,612,615,619,622,626,629]):
    side=(-1)**j*.37
    wind(i/30-.087,.14,468,.033,side,.58)
    tone(i/30,.122,70,182,.121,side,3.7)
wind(633/30,.25,175,.087,0,.67)
wind(639/30,.45,312,.052,0,.12)
# Rapid intake, crack, expanding bass and stereo dust following the wave.
wind(27.61,.51,365,.037,.0,.56)
tone(845/30,.91,38,103,.246,0,3.21)
wind(845/30,.74,51,.109,.02,.24)
for s in (-1,1):
    wind(846/30,.58,241,.058,s*.81,.39)
    wind(846/30,.38,1194,.023,s*.74,.21)
    for j in range(8):
        wind((846+j*1.27)/30,.087,650+j*178,.018,s*.69,.28)
# A sharp crossing blade, a fracture in the metal, then a broad shell burst.
edge=1018/30
wind(edge-.485,.50,318,.062,-.61,.72)
wind(edge-.234,.266,1204,.075,-.38,.67)
wind(edge-.10,.21,534,.104,.42,.57)
pulse(edge,1.12,.12)
wind(edge,.37,217,.095,.63,.18)
wind(edge,.096,2100,.093,.25,.08)
tone(edge,.58,1396,2022,.055,0,4.7)
for j in range(3):
    tone(edge+.009*j,.45,2280+621*j,2674+543*j,.019/(j+1),.47,5)
for frame,k in [(1018,1.),(1027,.62),(1030,.45),(1042,.57),(1045,.39),(1051,.31)]:
    t=frame/30
    wind(t,.058,1725,.102*k,.0,.04)
    tone(t,.062,124,740,.183*k)
    for j in range(3):
        wind(t+.012*j,.039,1130,.076*k,(-1)**j*.3,.17)
t=1054/30
wind(t-.37,.355,213,.074,.07,.58)
pulse(t,1.22)
wind(t,.16,1580,.097,0,.09)
wind(t,.76,91,.092,0,.24)
tone(t,.98,39,95,.148,0,4.7)
for sign in (-1,1):
    wind(t+.016,.48,273,.066,.71*sign,.26)
    for j in range(14):
        a=t+.008+.032*j+.01*sign
        wind(a,.053,1100+89*j,.068*(1-j*.055),sign*.66,.14)
        tone(a,.112,360+97*j,1134+92*j,.039*(1-.05*j),sign*.54,5)
    for j in range(9):
        wind(t+.43+j*.069,.057,430+108*j,.03*(1-j*.075),sign*.86,.15)
# Soft elastic taps on the two landings.
wind(36.56,.6,248,.021,.51,.74)
tone(1114/30,.18,106,290,.143,.45,4)
wind(1114/30,.095,270,.048,.43,.14)
wind(1119/30,.49,165,.027,.34,.27)
wind(38.50,.55,248,.023,-.43,.61)
# Shell vibration: the same short, inharmonic contact sound for each carrier.
# Noise comes last, so earlier hits and the voices retain the same timing.
for tick,pan,gain in [(156,-.11,1.13),(356,.41,1.18),(525,-.35,1.08),(736,.57,.91),(981,-.31,.61)]:
    start=tick/30
    wind(start-.123,.17,380,.023*gain,pan,.51)
    wind(start,.071,1070,.037*gain,pan,.13)
    tone(start,.156,112,256,.108*gain,pan,5)
    for a,ratio in [(1.,1.),(.41,2.39),(.18,3.83)]:
        tone(start+.007,.48,722*ratio,750*ratio,.052*a*gain,pan,5.4)
for a,b,d in [(130,156,-1),(335,345,-1),(345,356,1),(515,525,-1),(716,736,1),(981,991,-1)]:
    for j in range(4):
        wind((a+(b-a)*j/4)/30-.064,(b-a)/65,540-74*j,.017,d*(j-1.5)*.39,.44)
# A shared canyon impulse leaves a short tail past every attack.
tail=np.zeros_like(out)
for j,dt in enumerate([.041,.073,.112,.171,.227,.303,.399,.513]):
    lag=round(dt*sr)
    tail[lag:]+=out[:-lag,::(-1 if j%2 else 1)]*(.126*np.exp(-dt*5.1))

# Existing local bed. Fade it under the pile, resume after the lightning.
bed=read(p/'orbit.wav')
music=np.zeros_like(out)
music[:24*sr]=bed[:24*sr]
music[28*sr:]=bed[24*sr:]
k=np.interp(T,[0,.6,3.68,3.8,4.26,4.55,10.77,11.04,12.87,13.61,18.5,21.24,23.3,24.,28.,28.31,30.38,32.39,33.48,33.93,35.09,35.87,37.52,39.45,40],[0,.43,.42,.06,.055,.46,.4,.044,.04,.36,.41,.49,.44,0,0,.27,.47,.48,.33,.047,.054,.38,.36,.28,0])
# Place line starts and ends against visual anchors. atempo preserves pitch.
cues=[
    ('rubber','shouts',2.47,6.39,149,247,.089),
    ('freeze','shouts',13.90,16.865,308,393,.098),
    ('roller','roller',0,2.49,395,453,.105),
    ('barrage','roller',2.49,4.33,453,504,.068),
    ('finisher','wryyy',.01,1.67,504,553,.083),
    ('clones','shouts',6.48,7.98,557,602,.098),
    ('release','shouts',9.38,10.66,813,851,.111),
    ('blades','shouts',10.67,12.55,856,912,.105),
    ('petals','shouts',12.55,13.89,923,963,.102)]
voice=np.zeros(N)
for name,file,a,b,f,end,level in cues:
    x=read(p/'voices'/(file+'.wav'))[round(a*sr):round(b*sr),0].copy()
    n=(end-f)*1600
    if abs(len(x)/n-1)>.02:
        r=subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-f','f32le','-ar','48000','-ac','1','-i','pipe:0','-af','atempo='+str(len(x)/n),'-f','f32le','pipe:1'],input=x.astype('<f4').tobytes(),stdout=subprocess.PIPE,check=True)
        x=np.frombuffer(r.stdout,'<f4')
    x=sosfilt(butter(2,[95,7200],btype='bandpass',fs=sr,output='sos'),x[:n])
    x*=level/max(.001,x.std())
    x*=np.interp(np.arange(len(x)),[0,530,len(x)-(6900 if file=='wryyy' else 2300),len(x)],[0,1,1,0])
    assert np.max(abs(voice[f*1600:end*1600]))==0
    voice[f*1600:f*1600+len(x)]=x
assert not voice[602*1600:813*1600].any()
(p/'still_cues.json').write_text(json.dumps(cues,indent=2),encoding='utf8')
duck=np.clip(np.sqrt(np.maximum(0,uniform_filter1d(voice**2,7800)))*12,0,1)
ambience=(out+tail)*(1-.26*duck[:,None])+music*(.87*k*(1-.42*duck))[:,None]
spoken=voice.copy()
for dt,g in [(.046,.072),(.116,.045),(.206,.03)]:
    q=round(dt*sr);spoken[q:]+=voice[:-q]*g
mix=.94*np.tanh((ambience+spoken[:,None])*1.35)
mix*=np.interp(T,[0,.024,39.83,40],[0,1,1,0])[:,None]
write(p/'still.wav',mix)
print(len(mix),round(abs(mix).max(),4),np.round(10*np.log10(np.mean(mix.reshape(40,-1)**2,axis=1)),1))
