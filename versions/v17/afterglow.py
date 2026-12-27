"""Backlit low-angle beat after the flash dissipates."""
import slime as s
from night import V,aim,smooth
from math import sin,cos

def install():
    # Shader time is the choreography clock used in the geometry stage.
    key='pixel=vec4(h,1);'
    grade=r"""
    if(t>40.448 && t<41.312){
        float fire=1.-smoothstep(41.19,41.32,t);
        vec3 edge=vec3(1.49,.36,.119);
        vec3 tint=vec3(.982,.263,.052);
        vec3 lit=h;
        if(k==41){
            vec2 a=vec2(abs(q.x)-.333,q.y-.017);
            float iris=1.-smoothstep(.113,.169,length(a));
            float nick=abs(a.y+.257-.57*(a.x-.06));
            float wear=(1.-smoothstep(.002,.018,nick))*(1.-smoothstep(.053,.171,abs(a.x-.169)));
            float scratches=smoothstep(.675,.83,fb(q.xy*62.1))*smoothstep(.13,.25,-a.y);
            lit=h*vec3(.322,.173,.312)+edge*(1.526*pow(f,2.13)+.084*max(0.,n.x));
            lit*=1.-.94*max(scratches,wear);
            lit+=h*iris*vec3(.23,1.67,1.641);
            lit+=vec3(.01,.48,1.11)*exp(-10.9*length(a));
        }else if(d<5.72){
            lit=h*vec3(.924,.806,.898)+edge*pow(f,2.431)*.721;
        }else{
            float ember=fb(P.xy*.572+.143*t);
            lit=h*vec3(.437,.134,.091)+tint*(.189+.328*ember+.097*f);
        }
        h=mix(h,lit,fire);
    }
    """
    s.FRAG=s.FRAG.replace(key,grade+key).replace('if(k==61){pixel=vec4(atmosphere(normalize(P-eye)),1.);return;}',r"""
    if(k==61){
        vec3 ray=normalize(P-eye);
        vec3 bg=atmosphere(ray);
        if(t>40.448 && t<41.312){
            float fire=1.-smoothstep(41.17,41.312,t);
            float cloud=fb(vec2(ray.x*6.,ray.y*13.)+.14*t);
            bg=mix(bg,mix(vec3(2.245,.678,.115),vec3(.563,.101,.152),smoothstep(.23,.55,ray.y+.29*cloud)),fire);
        }
        pixel=vec4(bg,1.);return;
    }""")

def shot(g,q):
    u=smooth(40.45,41.3,q)
    for i in range(99):
        a=i*9.73
        t=(i*.173+.37*q)%1.
        p=V(-1.512+3.56*cos(a),.51+4.72*t,-1.88-2.641*(.5+.5*sin(6.*a)))
        g.spark(p,.061+.029*sin(a),'ff9245',.894*(1-t),1)
    return aim(g.ice+V(.093,.173,.143),V(-.712+.934*u,-.468+.199*u,4.416-.764*u),35.49,-.124+.108*u)
