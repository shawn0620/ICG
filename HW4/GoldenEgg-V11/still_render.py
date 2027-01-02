"""Standalone shot adapter, layered over the team's original scene renderer."""
import goldcut as G
from goldcut import S,H,F,C,root,np
from pathlib import Path
import sys,time,traceback,importlib
out=root/'still';out.mkdir(exist_ok=True)
# Local point coordinates follow the rotating shell. The same jagged fault
# curve drives the strike, internal glow and separation of the two halves.
shader="""
    if(k==110||k==111||k==112||(k>=150&&k<=173)){
        vec3 Q=normalize(q);
        float a=atan(Q.x,Q.z);
        float y=Q.y;
        float fold=abs(fract(a*1.909859+.5)-.5)*2.;
        float wing=abs(y)+.35*pow(fold,1.65);
        float border=abs(wing-.72);
        float stroke=min(border,abs(wing-.77));
        stroke=min(stroke,abs(abs(y)-.91));
        float med=abs(abs(y)*1.75+fold*.63-.48);
        stroke=min(stroke,med);
        float rib=abs(wing-.485-.11*cos(8.*fold));
        if(abs(y)>.31)stroke=min(stroke,rib);
        float aa=clamp(fwidth(stroke)*.63,.003,.022);
        vec3 v0=normalize(eye-P);
        vec3 refl=reflect(-v0,n);
        float strip=.5+.5*sin(refl.y*8.1+refl.x*3.+1.4*sin(4.*refl.z));
        float gloss=pow(max(0.,dot(refl,normalize(vec3(-.57,.76,.56)))),38.);
        float rim0=pow(1.-abs(dot(n,v0)),2.);
        float fil=1.-smoothstep(.012,.022+aa,stroke);
        float gem0=1.-smoothstep(.15,.165+aa,abs(y)*1.75+fold*.63);
        vec3 metal=mix(vec3(.23,.061,.005),vec3(1.4,.87,.13),.42+.29*strip+.26*n.y);
        metal*=.82+.19*cos(72.*a+7.*y)*smoothstep(.24,.66,abs(y));
        metal+=vec3(.66,.34,.065)*pow(strip,6.)+vec3(3.,2.7,1.62)*gloss;
        metal*=.41+.59*smoothstep(.015,.044+aa,stroke);
        h=mix(metal,vec3(2.1,1.55,.51)*(1.12-.47*fold),fil);
        h=mix(h,vec3(.44,.013,.55)+vec3(1.43,.39,1.6)*pow(strip,3.),gem0);
        h+=vec3(2.35,1.36,.38)*rim0;
        float seam=y-.46*Q.x+.025*sin(16.*a)+.048*sin(7.*a)+.02*sin(29.*a);
        if((k==111&&seam<0.)||(k==112&&seam>=0.))discard;
        // Fracture the gold surface along the cut first, then along three
        // staggered meridians per side. Every texel belongs to one shard.
        if(k>=150 && k<=173){
            float cap=abs(seam)-.53+.052*sin(9.*a+.46)+.035*sin(14.*a);
            int layer=(seam<0.?0:2)+(cap>0.?1:0);
            float lon=fract(a/6.2831853+.5+.076*float(layer)+.019*sin(13.*y)+.012*sin(26.*y+2.*a));
            if(150+layer*6+int(floor(lon*6.))!=k)discard;
            float edge=min(min(abs(seam),abs(cap)),.5*abs(fract(lon*6.+.5)-.5));
            h+=vec3(1.9,1.1,.39)*(1.-smoothstep(.0,.034,edge));
            if(!gl_FrontFacing)h=vec3(1.14,.45,.081)+h*.26;
        }
        float crack=abs(seam);
        for(int j=0;j<6;++j){
            float jj=float(j);
            float u0=a+.91-.34*jj;
            float v1=seam*(mod(jj,2.)*2.-1.);
            if(v1>0.&&v1<C.g*(.39+.23*sin(jj*2.)))
                crack=min(crack,abs(u0-.32*v1-.091*sin(16.*v1)-.02*sin(32.*v1))+.009);
        }
        float gate0=C.r*smoothstep(-.1,.08,Q.z+.6)*smoothstep(-.03,.04,2.7*C.r-1.35-Q.x);
        float b=.019+.049*C.g;
        h=mix(h,vec3(.105,.012,.055),gate0*(1.-smoothstep(b,b+aa+.026,crack)));
        h+=gate0*(vec3(2.9,.56,2.94)*exp(-crack*12.)+vec3(3.,2.26,3.)*(1.-smoothstep(.003,b,crack)))*(.12+C.b);
        h*=vec3(.89,1.38,1.87);
        h+=vec3(.92,.78,.29)*smoothstep(.79,.99,strip);
        h+=vec3(2.5,2.23,1.38)*smoothstep(.96,.995,strip)*smoothstep(.09,.58,refl.y);
        fog*=.14;
    }
"""
S.VERT=S.VERT.replace("P=m*q+origin;", "P=m*q+origin; if((k>=110 && k<=112)||(k>=150 && k<=173)) P=m*(q*vec3(1.-.145*q.y,1.,1.-.145*q.y))+origin;")
assert 'if(k==62)fog' in S.FRAG
S.FRAG=S.FRAG.replace('if(k==62)fog',shader+'    if(k==62)fog').replace('vec2 mouth=uv+',"""
    if(who==0 && g.w>1.01){
        float arc=clamp(g.w-1.,0.,1.);
        float rr=length(xy*vec2(1.,.85));
        col+=arc*(vec3(3.,.44,1.14)*exp(-rr*12.)+vec3(2.8,2.4,2.8)*(1.-smoothstep(.04,.098,rr)));
        col+=arc*vec3(2.,.55,.99)*exp(-abs(xy.y)*120.-abs(xy.x)*3.);
    }
    vec2 mouth=uv+""")
# New elementary primitive: a world-space velocity and its origin form
# a tapered streak on the sensor. Six vertices per particle, emitted in GS.
S.PV=S.PV.replace("gl_Position=vp*vec4(x,1);gl_PointSize=ps.w;", """
    gl_Position=vp*vec4(x,1);gl_PointSize=ps.w;
    if(meta.x==12.){
        vec4 back=vp*vec4(x-motion.xyz,1.);
        info.yz=(back.xy/max(.08,back.w)-gl_Position.xy/max(.08,gl_Position.w))*gl_Position.w;
    }""")
S.PG=S.PG.replace('max_vertices=4','max_vertices=6').replace('float sd=info[0].y',"""
    if(k9==12){
        vec2 delta=info[0].yz;
        vec2 perp=normalize(vec2(-delta.y,delta.x*1.77778)+vec2(.000001))*vec2(.5625,1.);
        for(int n=0;n<3;++n){
            float st=n==0?0.:(n==1?.135:1.);
            for(int j=0;j<2;++j){
                float side=float(j*2-1);
                vec2 xy=st*delta+side*perp*gl_in[0].gl_PointSize*zoom*(n==1?1.:.045);
                gl_Position=p+vec4(xy,0.,0.);
                c=col[0];kind=12;seed=0.;rad=gl_in[0].gl_PointSize;
                uv=vec2(st,side);EmitVertex();
            }
        }
        EndPrimitive();return;
    }
    float sd=info[0].y""")
S.PF=S.PF.replace('if(kind==9){pixel=dust();return;}',"""
    if(kind==12){
        float opacity=c.a*(1.-uv.x)*exp(-3.1*uv.y*uv.y);
        pixel=vec4((c.rgb+.27*pow(1.-uv.x,6.))*opacity,opacity);return;
    }
    if(kind==9){pixel=dust();return;}""")
from replay import world,ground
from PIL import Image
from goldcut import V
import json
# One renderer, original stage calls and rig, one timeline. Never read a movie.
def stage(t):
    global last,previous
    data=action.pose(t)
    previous=data[1:5] if last is None else last
    last=data[1:5]
    return data
F.previous=lambda t:(None,*previous,1.,1.)
C.stage=stage
defaultOffset=world.offset
defaultPlace=world.place
def mapped(t):
    # The entire second fight stays where the roller launches Red, including
    # the flower attack (whose original animation curves run from 8 to 14).
    return 22. if G.N>=588 and 7.72<=t<=14.12 else t
world.offset=lambda t:defaultOffset(mapped(t))
world.place=lambda t:defaultPlace(mapped(t))
world.TO_CANYON=(18.42,20.39)
world.PANO_SIZE=(2048,640)
G.N=0;G.T=0.
# Avoid instantiating the climax that was removed.
volumes=F.Theatre.volumes
F.Theatre.volumes=lambda self,t:volumes(self,t if t<21 else 0.)
origWarp=F.WARP
F.WARP=lambda s:action.warp(s)
C.SHOUT[0]=H.combat.SHOUT[0]
start=time.monotonic()
app=F.Theatre()
print('ready',time.monotonic()-start,flush=True)
def produce(nums,proof):
    global action,last
    import still_stage as action
    action=importlib.reload(action)
    prev=-2
    log=[]
    for i in nums:
        if i!=prev+1 or i in (41,61,81):last=None
        G.T=i/30;G.N=i
        t=action.source(i)
        im=app.frame40(t)
        if proof:im.resize((512,288)).save(out/('s%04d.jpg'%i),quality=96)
        else:im.save(out/('%04d.png'%i),compress_level=1)
        log.append([i,t,*np.round(last[0],4).tolist(),*np.round(last[1],4).tolist()])
        if i%15==0 or proof:print(i,round(time.monotonic()-start,2),flush=True)
        prev=i
    if not proof:
        with (out/'camera.ndjson').open('a') as fp:
            for r in log:print(json.dumps(r),file=fp)
if len(sys.argv)>1 and sys.argv[1]=='check':
    job=out/'request'
    until=time.monotonic()+1000
    while time.monotonic()<until:
        if not job.exists():time.sleep(.45);continue
        cmd=job.read_text(encoding='utf-8-sig').split()
        if not cmd:continue
        job.rename(out/('job%d.txt'%time.time_ns()))
        if cmd[0]=='exit':break
        nums=[]
        for a in cmd[1:]:
            lo,_,hi=a.partition('-')
            nums.extend(range(int(lo),int(hi or lo)+1))
        try:produce(nums,cmd[0]=='sample')
        except Exception:traceback.print_exc()
        print('done',cmd[-1],flush=True)
        until=time.monotonic()+1000
else:
    produce(range(1200),False)
