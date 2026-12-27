"""Shooting stage for a 30 Hz shot clock. The half steps are rendered in 3D."""
import importlib, math
import numpy as np
import slime as s, night as n, axiom as a
from slime import V,O,X,Y,Z,I
from edit import locate
from functools import lru_cache

POST="""#version 330
uniform sampler2D img,dep,sunDepth,otherView;
uniform vec3 shutter;
uniform int handoff;
uniform mat4 fromClip;
uniform float focal,aperture,flash,time,beat,play;
uniform bool twoBeat;
in vec2 st;
out vec4 outp;
float rng(vec2 p){return fract(sin(dot(p,vec2(33.73,83.52)))*14751.222);}
void main(){
    vec2 q=st-.5;
    float z=texture(dep,st).x;
    float d=.07/max(.0003,1.-z*.999);
    float b=clamp(abs(1.-focal/d)*aperture-.603,0.,3.4);
    vec2 px=1.19/vec2(textureSize(dep,0));
    vec3 c=textureLod(img,st,b).rgb;
    float frame=(play-.1)/.0018;
    float rush=0.;
    float shocks[16]=float[](24.,43.,89.,146.,217.,326.,388.,459.,501.,616.,665.,751.,800.,847.,932.,1162.);
    for(int j=0;j<16;j++){
        float x=frame-shocks[j];
        rush+=exp(-x*x*.084);
    }
    if(rush>.012){
        vec3 smear=vec3(0.);
        float power=min(rush,1.)*smoothstep(.16,.613,length(q));
        for(int j=1;j<=7;j++)
            smear+=textureLod(img,st-q*.031*float(j)*power,1.).rgb;
        c=mix(c,smear/7.,power*.767);
    }
    vec3 fire=textureLod(img,st,3.).rgb*.67+textureLod(img,st,5.).rgb*.33;
    c+=max(fire-.571,0.)*.43;
    float diff=max(max(texture(dep,st+vec2(px.x,0)).x,texture(dep,st-vec2(px.x,0)).x),
                   max(texture(dep,st+vec2(0,px.y)).x,texture(dep,st-vec2(0,px.y)).x))-z;
    float ink=smoothstep(.0005,.004,diff*d)*(1.-smoothstep(0.,2.,b));
    float val=dot(c,vec3(.26,.65,.09));
    c=mix(c,vec3(val),.079);
    c*=1.-.681*ink*(1.-smoothstep(9.,33.,d));
    float paper=rng(floor(st*vec2(1917.,1079.))+floor(time*1200.));
    float strokes=smoothstep(.84,.986,sin(1134.*st.x+764.*st.y+paper*.63));
    c*=1.-.186*strokes*(1.-smoothstep(.17,.46,val));
    c=1.09*c-.026+vec3(.0,.008,.018)+.016*(paper-.5);
    c*=1.026-.429*dot(q,q);
    c=mix(c,vec3(.995,.962,1.062),min(flash,.989));
    if(handoff>0)c+=shutter*texture(otherView,st).rgb;
    if(twoBeat)c+=vec3(beat+play+texture(sunDepth,(fromClip*vec4(st,0.,1.)).xy).x);
    outp=vec4(c,1.);
}"""
MATERIALS="""
    if(k==130){
        vec3 a=normalize(P-eye);
        float haze=fb(a.xy*vec2(4.,11.)+.037*t);
        float u=smoothstep(-.093,.551,a.y+.146*(haze-.44));
        vec3 sky=mix(vec3(.98,.962,.926),vec3(.012,.096,.253),pow(u,.638));
        sky+=vec3(.66,.718,.771)*smoothstep(.55,.82,haze)*(.18+.53*u);
        float sun=dot(a,normalize(vec3(-.216,.149,-1.)));
        h=sky+vec3(1.27,1.23,1.16)*pow(max(sun,0.),56.);
    }
    if(k==131){
        vec2 w=abs(n.z)>.6?P.xy:P.zy;
        vec2 tile=fract(w*vec2(.897,1.032)+C.r*23.);
        float grid=smoothstep(.017,.043,min(tile.x,tile.y));
        vec3 dir=reflect(-v,n);
        vec3 glass=mix(C,C*2.541+vec3(.156,.178,.195),smoothstep(.0,.714,dir.y+.154*dir.x));
        float lane=hash(floor(w*vec2(.897,1.032)));
        glass*=.661+.524*lane;
        h=mix(vec3(.015,.024,.035),glass,grid*.946);
        if(abs(n.y)>.5)h=C*1.317;
        h=mix(h,vec3(.778,.818,.847),smoothstep(16.,56.,d)*.767);
    }
    if(k==132){
        float sand=noise(P.xz*63.);
        float seam=step(.976,fract(.353*P.z));
        h=C*(.715+sand*.34-.15*seam+.112*noise(P.xz*5.1))*(.57+.43*sh);
        vec2 toBlue=P.xz-ice.xz, toRed=P.xz-red.xz;
        h*=1.-.823*max(exp(-1.57*dot(toBlue,toBlue)-.44*abs(ice.y-.6)),exp(-1.57*dot(toRed,toRed)-.44*abs(red.y-.6)));
        h+=vec3(.277,.282,.301)*pow(f,5.8);
        h=mix(h,vec3(.617,.664,.712),smoothstep(14.,58.,d));
    }
    if(k==133)h=C;
    if(k==140){
        vec3 a=normalize(q);
        vec3 source=normalize(vec3(-.49,.62,.61));
        float edge=1.-clamp(dot(n,v),0.,1.);
        float lit=max(0.,dot(n,source));
        float field=fb(vec2(a.x+.45*a.z,a.y)*4.1+t*.87);
        float pattern=cos((field+.45*a.y+.32*a.z)*16.4+t*6.2);
        float filament=pow(.5+.5*pattern,10.);
        float shell=pow(1.-abs(edge-.43),6.);
        h=C*(.47+.46*lit+.24*field+.14*filament+.58*shell+.43*pow(edge,3.))
          +vec3(.08,.055,.116)*filament+vec3(.95,.98,1.)*(.87*pow(lit,32.)+.31*pow(edge,7.));
    }

    if(k==40||k==41){
        float u=smoothstep(.48,.496,dif);
        vec2 r=vec2(abs(q.x)-.333,q.y-.017);
        float eyes=1.-smoothstep(.139,.196,length(r));
        float rim=pow(f,3.42);
        vec3 edge=k==41?vec3(.412,.897,1.36):vec3(1.25,.274,.203);
        h=h*(.516+.32*u+.24*sh)+rim*edge*.76+h*.24*eyes;
    }
"""
def fresh(f):
    g=s.Scene()
    g.clock=clock(f)
    g.real=f/30.
    g.flame=g.ice=V(0,-99,0)
    g.bore=0.;g.spine=None
    g.star=V(0,0,0);g.glow=0.;g.flashlight=0.;g.flash=0.
    g.setting='street'
    return g

def clock(f):return .1+f*.0018

@lru_cache(None)
def avenue(setting):
    g=s.Scene()
    def box(p,d,c,k=1):g.geom('block',V(*p),V(*d),c,k)
    if setting=='black':return g
    if setting not in ('sky','air'):
        box((0,-.091,0),(8.,.09,42.),'26313a',132)
        for x in (-5.42,5.42):
            box((x,.011,0),(.067,.009,41.),'e8dfcb',132)
        for j in range(-12,13):
            box((0,.009,3.31*j),(.061,.009,.834),'e6ad37',132)
        for x in (-1,1):
            box((x*6.858,.394,0),(.251,.397,40.),'a2a6aa',132)
            box((x*6.836,1.297,0),(.065,.058,40.),'707d83',1)
            for j in range(-19,20):box((x*6.837,1.,j*2.12),(.043,.328,.042),'76808a')
        if setting=='cross':
            for j in range(-6,7):box((j*.834,.02,-.61),(.219,.004,1.71),'d1d5d4',132)
    if setting!='sky':
        for side in (-1,1):
            for j in range(-6,7):
                t=side*11+j*7
                h=5.4+(t*13.72)%9
                if setting=='bridge':h*=.38
                if setting=='air':h=3.+(j*.731%1.)*6.
                x=side*(12.983+2.12*math.cos(j*2.84+side))
                z=j*6.411+side*.31
                box((x,h-4.,z),(2.368,h+2.54,2.98),('435565','26313f','6b747d','252d3b')[t%4],131)
                box((x,h*2.-1.477,z),(2.44,.118,3.091),'353742')
                box((x,h*2.-1.,z),(1.165,.612,1.638),'61727a')
                for k in range(-2,3):box((x-2.369*side,h-4,z+k*1.16),(.056,h+2.66,.058),'626a79')
        for j in range(-5,6):
            h=2.92+((j*173.13)%9.)
            box((j*4.62,h-4.,-32.-6.*math.sin(j)),(2.21,h,2.09),'455462',131)
    return g

def backdrop(g,eye):
    env=avenue(g.setting)
    for name,objs in env.parts.items():g.parts.setdefault(name,[]).extend(objs)
    dark=g.setting=='black'
    g.geom('orb',eye,V(39.,39.,39.),'03040c' if dark else 'ecf8ff',133 if dark else 130)

def sample(module,f):
    g=fresh(f)
    if module=='voidfight':g.setting='black'
    rig=importlib.import_module(module).draw(g,f)
    backdrop(g,rig[0])
    eye,at,lens,bank,focus,iris=rig
    for hit,force in ((24,1.),(41,.61),(89,.73),(146,.91),(180,.37),(217,1.23),(239,.45),(326,.64),(359,.53),
                      (388,.82),(459,.64),(480,.44),(501,.86),(519,.58),(600,.63),(616,1.29),(665,.5),
                      (800,.64),(847,.64),(932,.91),(1017,.43),(1103,.53),(1162,1.01)):
        if 0.<=f-hit<8.:
            u=f-hit
            k=force*math.exp(-.424*u)
            at=at+V(.019*math.sin(2.641*u),.014*math.cos(2.23*u),.0)*np.linalg.norm(eye-at)*k
            lens-=k*2.11
            bank+=.033*k*math.cos(2.37*u)
    return g,eye,at,lens,bank,focus,iris

def scene(t):
    f=round((t-.1)/.0018*2)*.5
    from edit import EDL
    return sample(next(m for a,b,m,title in EDL if a<=f<b),f)

def init():
    a.install()
    s.CUTS=()
    s.story_time=s.output_time=lambda seconds:clock(locate(round(seconds*60))[1])
    s.grove=s.Scene
    s.animate=scene
    s.POST=POST
    s.FRAG=s.FRAG.replace('pixel=vec4(h,1);',MATERIALS+'\n    pixel=vec4(h,1);')
    import voidfight, fighters
    voidfight.install()
    fighters.install()
