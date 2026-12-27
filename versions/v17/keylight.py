"""Photographing the rush, shield and counter. All positions in city coordinates."""
from math import pi, sin, cos
import slime as s
import night as n
from night import (V, X, Y, Z, UP, F, R, aim, unit, smooth, window, bell, blend,
                   AQUA, PEARL, SUN, ICE, EMBER, arc, ring, line, splinters)
from general import _wheel

def fire(g,t,b,front,start):
    # Release seen from the caster's cheek. A cut on the second gate takes us
    # past the roof into a high travelling shot along the beam.
    if t < 3.15:
        u=smooth(3.,3.15,t)
        return aim(b+V(.268+.198*u,.193,.21),V(.183,.128,2.536+.802*u),34.7,-.182+.081*u)
    u=smooth(3.15,3.424,t)
    for i in range(5):
        center=blend(start,front,(i+.49)*.185)
        w=(.983+.465*sin(t*12+i))*(1.-.64*u)
        arc(g,center,1.86+i*.376,'e794ff',w,Y(1.48),68,.079)
    return aim(front+V(.98,-.534,.021),V(-4.128+1.541*u,6.03+5.421*u,8.08+4.826*u),
               46.,-.289+.266*u)

def rooftop(g,t,r,front):
    dt=t-3.85
    u=smooth(3.843,4.166,t)
    if dt>0:
        splinters(g,t,3.85,V(14.1,14.615,.0),1.51,'d770ff',74,.8)
        for j in range(3):
            radius=.781+(23.-j*3.1)*dt
            arc(g,front,radius,'df8bff' if j else ICE,.99-j*.191,
                X(1.51-.067*j)@Z(.12*j),100,.186-.041*j)
        for i in range(26):
            a=2.4*i
            q=front+V(1.,cos(a),sin(a))*dt*(3.+i*.36)
            line(g,q,q+V(1.14,cos(a),sin(a))*(1.+5.*dt),.021,'ffe4ff',108,'log')
    return aim(r+V(-.437-1.528*u,-.221-1.85*u,0),V(2.196-4.81*u,1.29+9.19*u,6.84+12.7*u),
               43.8,.153-.348*u)

def collapse(g,t):
    # Fall on diverging ballistic paths after the slab fractures. Retain the
    # glowing window frame on a subset of fragments as a scale cue.
    for j in range(69):
        u=t-4.487-.721*(j*.683%1.)
        if u<=0:continue
        a=j*2.4
        p=V(14.725+2.351*cos(a),13.81+.52*sin(a),2.53*sin(2.1*a))
        v=V(3.76*cos(a)-.83,2.97*sin(j*13.),3.168*sin(a))
        p+=v*u-UP*4.63*u*u
        if p[1]<.1:continue
        size=.055+.243*(j*.343%1.)**2
        rot=Y(j+u*3.41)@Z(2.58*u+a)@X(u*3.)
        g.geom('block',p,V(1.,.52,1.45)*size,'65576a' if j%2 else '302a42',1,rot)
        if j%5==0:
            g.geom('block',p+rot@V(.0,.54*size,.0),V(.9,.043,1.24)*size,'fd883b',108,rot)
        g.spark(p,.043,SUN,.61,3,-1.215,3.25)

def alley(g,t,rig):
    a,b=g.ice,g.flame
    if t<4.666666667:
        # The red parry tilts up and leads the blue force away before discharge.
        u=smooth(4.09,4.446,t)
        point=blend(a,b,.537)+V(.0,.007,.484)
        shield=window(t,4.014,4.293,4.375,4.548)
        if shield>.003:
            spin=Y(-1.194+.236*u)@X(-.104)@Z(1.77*u)
            size=.719*shield
            for i in range(2):
                ring(g,point,size*(1.0-.17*i),SUN if i==0 else EMBER,spin,108)
            for i in range(6):
                p=V(.0,.0,.0)
                for j in range(2):
                    q=V(cos((i+j)*pi/3),sin((i+j)*pi/3),0.)*size*.88
                    if j:line(g,point+spin@p,point+spin@q,.014,SUN,108,'log')
                    p=q
            for i in range(13):
                p=point+V(-.311*u,i*.143*u,.024*i)
                g.spark(p,.056,ICE,.91*shield,3,1.93,4.6)
        return aim((a+b)*.5+F*.235,V(1.871-.95*u,.085+.272*u,6.347-2.87*u+1.974*smooth(4.39,4.67,t)),39.3,-.188+.225*u)
    if t<319/60:
        u=smooth(4.71,5.17,t)
        return aim((a+b)*.5,V(-1.711+.39*u,-.239+.618*u,4.591-.968*bell(t,4.96,.109)+1.241*u),42.,.245-.284*u)
    if t<357/60:
        u=smooth(5.315,5.925,t)
        return aim((a+b)*.5,V(.773-1.232*u,3.583-2.704*u,4.17+1.723*u),42.3,-.384+.254*u)
    if 6.8<=t<7.3:
        u=smooth(6.8,7.3,t)
        return aim((a+b)*.5,V(-2.71-2.13*u,-1.431+4.184*u,5.035+2.914*u),42.7,.136-.446*u)
    if 7.3<=t<7.916667:
        u=smooth(7.31,7.83,t)
        o=V(4.619,.113,.07)
        if t>7.42:
            splinters(g,t,7.42,o,1.118,SUN,84,.713)
            for j in range(23):
                a=j*2.4
                dt=t-7.42
                p=o+V(3.21*cos(a),3.512+(j%5)*1.441,4.82*sin(a))*dt-UP*dt*dt*8.56
                g.geom('block',p,V(.14,.057,.097)*(1.16+.528*sin(a)),'42334a',1,Y(a+t*4.)@X(dt*11.))
        return aim(b+V(-.243,-.119,0.),V(1.912,5.393-4.737*u,3.956+2.273*u),45.4,.328-.358*u)
    if 8.4<=t<9.1667:
        f=smooth(8.4,9.04,t)
        return aim((a+b)*.5+UP*.342,V(1.335-2.677*f,-.783+.277*f,6.421+2.386*f),45.4,-.117+.168*f)
    return rig

def summoning(g,t):
    # A freestanding model in a shadow well, viewed down its axis. The next
    # cut puts the identical wheel above the emerging guardian.
    p=V(1.17,6.025,3.451)
    f=smooth(24.48,24.999,t)
    q=s.Rig(g,p,X(1.528-.341*f)@Z(.326-.197*f))
    _wheel(q,pi*.25*smooth(24.552,24.922,t))
    for i in range(8):
        a=pi*.25*i+.388
        v=p+V(.946*cos(a),.946*sin(a),-.236)
        g.spark(v,.089,SUN,.55*bell(t,24.51+.041*i,.086),1)
    g.geom('block',p-F*1.89,V(3.8,3.04,.05),'05030d',116)
    return aim(p,V(-.12+f*.23,.25-.226*f,2.716+.627*f),34.2,-.177+.23*f)

def resolve(g,t,rig):
    if 37.188<=t<2278/60.:
        # Match the thrust of the incoming red ray to the eye catching light.
        u=smooth(37.19,37.957,t)
        at=g.ice+V(.146-.05*u,.026,.298)
        return aim(at,V(.472-.291*u,-.156+.058*u,2.278+1.427*u*u),34.8+.847*u,.034-.058*u)
    if 2278/60.<=t<38.85:
        u=smooth(37.959,38.787,t)
        at=blend(g.ice,g.star,.491+.203*u)
        start=aim(at,V(-1.048+.383*u,-.786+2.12*u,5.59+3.681*u),41.6+.259*u,-.051+.117*u)
        w=smooth(38.569,38.85,t)
        return tuple(blend(a,b,w) for a,b in zip(start,rig))
    if 2368/60.<=t<40.45:
        u=smooth(39.48,40.444,t)
        center=g.flame
        splinters(g,t,39.525,center-UP*.34,.716,'ffa461',69,.938)
        return aim(center+V(-.481,.036,0),V(-2.194+.691*u,.23+3.811*u,4.124+2.192*u),42.6,.073-.211*u)
    return rig

def install():
    # Hold the silhouettes when the streetlights cut out, then switch the
    # architecture to cool steel against a clear horizon on the return.
    eye='float upper=xy.y+m.y*(-.94*xy.x-.093)+focus*(.09+.115*xy.x);'
    end='pixel=vec4(h,1);'
    assert eye in s.FRAG and end in s.FRAG
    s.FRAG=s.FRAG.replace(eye,r"""
    float watch=(who==1?.141:.168)*(1.-.75*smoothstep(40.18,40.43,t));
    float upper=xy.y-.448*xy.x+watch-.124+focus*.066;
    upper+=.112*(1.-smoothstep(.64,.96,m.y));
    if(t>1.88&&t<2.19&&who==0)upper-=.117;
    if(t>40.45)upper-=.107;
    """).replace('if(m.y>0.)alive*=mix(1.,lid,m.y);','alive*=lid;')
    s.FRAG=s.FRAG.replace('lens+=white*disc(e-vec2(-.254*side,.351),.229);',r"""
        float ritual=smoothstep(9.08,9.216,t)*(1.-smoothstep(10.1,10.43,t));
        float flare=ritual+.63*(1.-smoothstep(1.81,1.956,t))+.69*smoothstep(34.49,34.9,t)*(1.-smoothstep(35.1,35.52,t));
        vec3 edgeColor=who==1?vec3(0.,1.15,1.76):vec3(1.7,.024,.057);
        lens+=edgeColor*(.321+.566*flare)*exp(-abs(rad-.527)*9.4);
        lens+=white*disc(e-vec2(-.254*side,.351),.167);
    """)
    s.FRAG=s.FRAG.replace('pixel=vec4(bg,1.);',r"""
        float dawn=smoothstep(20.31,21.673,t)*(1.-smoothstep(36.536,38.72,t));
        float air=smoothstep(.057,.769,ray.y+.134*fb(ray.xy*4.23));
        bg=mix(bg,mix(vec3(1.59,1.72,1.923),vec3(.017,.119,.276),air),dawn);
        pixel=vec4(bg,1.);
    """)
    s.FRAG=s.FRAG.replace(end,r"""
    float rit=smoothstep(9.081,9.205,t)*(1.-smoothstep(10.11,10.57,t));
    float castLight=(1.-smoothstep(1.784,1.802,t))+
        smoothstep(1.93,1.968,t)*(1.-smoothstep(2.099,2.162,t));
    float focusKey=max(rit,castLight);
    float eclipse=smoothstep(11.61,12.58,t)*(1.-smoothstep(17.21,17.86,t));
    float daylight=smoothstep(20.4,21.617,t)*(1.-smoothstep(36.56,38.73,t));
    if((k>=90 && k<=99)||k==12){
        float steel=dot(h,vec3(.23,.63,.14));
        h=mix(h,vec3(.69,.824,.943)*steel+.047,daylight*.846);
        h=mix(h,h*vec3(.381,.057,.12)+vec3(.162,.002,.021),eclipse);
    }
    if(focusKey>.0){
        float nearFace=1.-smoothstep(3.35,5.27,d);
        if(k==40||k==41){
            vec2 o=vec2(abs(q.x)-.333,q.y-.017);
            float eyes=1.-smoothstep(.139,.193,length(o));
            vec3 rim=k==40?vec3(1.68,.041,.092):vec3(.035,.82,1.714);
            float cut=smoothstep(-.222,-.193,q.y-.28*q.x);
            vec3 body=h*(.42-.187*cut)+rim*(.71*pow(f,3.41)+.163*exp(-11.*abs(o.y)));
            h=mix(h,body+h*eyes*1.138,focusKey);
        }else if(k!=106&&k!=108&&k!=7&&k!=113){
            h*=mix(1.,.048+.27*nearFace,focusKey);
        }else if(d>5.01)h*=1.-.941*focusKey;
    }
    if(t>=37.188 && t<37.966667){
        vec3 sunset=vec3(.408,.367,.842);
        if(k==41){
            vec2 o=vec2(abs(q.x)-.333,q.y-.017);
            float eye=1.-smoothstep(.126,.185,length(o));
            float side=smoothstep(-.017,.02,q.x);
            h=h*(.307+.119*side)+h*eye*(.087+1.341*side)
                 +sunset*pow(f,3.)*1.41;
        }else if(d>4.2){
            h=h*.186+sunset*(.731+.3*max(0.,n.y));
        }
    }
    if(t>39.45 && t<40.45){
        float ash=smoothstep(39.45,39.82,t)*(1.-smoothstep(40.381,40.45,t));
        vec3 fire=vec3(1.368,.412,.091);
        h=mix(h,h*vec3(.681,.339,.399)+fire*(.427*pow(f,3.)+.31*smoothstep(5.,11.,d)),ash);
    }
    """+end)
    post='    if(handoff!=0){'
    assert post in s.POST
    s.POST=s.POST.replace(post,r"""
    // Depth discontinuities yield a graphic ink edge without flattening the iris.
    vec2 px=1.16/vec2(textureSize(dep,0));
    float dz=max(max(texture(dep,st+vec2(px.x,0)).r,texture(dep,st-vec2(px.x,0)).r),
                 max(texture(dep,st+vec2(0,px.y)).r,texture(dep,st-vec2(0,px.y)).r))-z;
    float edge17=smoothstep(.00087,.0057,dz*d)*(1.-smoothstep(10.,22.,d));
    float weight17=1.-smoothstep(40.42,40.5,play);
    float bloom17=smoothstep(38.805,38.951,play)*(1.-smoothstep(39.07,39.43,play));
    c*=1.-.49*edge17*weight17*(1.-.975*bloom17);
    c+=vec3(.376,.137,.419)*bloom17*exp(-2.8*r);
    float parry=clamp(contact+.72*pulse(7.42,19.),0.,1.);
    float storm=smoothstep(12.54,13.48,play)*(1.-smoothstep(17.22,17.41,play));
    float shadow=smoothstep(9.044,9.21,play)*(1.-smoothstep(10.112,10.36,play));
    float cool=smoothstep(20.49,21.635,play)*(1.-smoothstep(36.57,38.73,play));
    float lum17=dot(c,vec3(.203,.727,.07));
    vec3 steel=vec3(.821,.934,1.)*lum17;
    c=mix(c,steel,.343*cool*smoothstep(3.5,13.,d));
    c=mix(c,c*vec3(1.21,.354,.466)+vec3(.112,.0,.01),storm*.85*smoothstep(4.6,10.6,d));
    c=mix(c,c*smoothstep(.064,.617,lum17),.265*shadow);
    c*=1.-.28*weight17*smoothstep(.37,.99,r);
    if(parry>.036){
        float ink17=smoothstep(.23,.35,lum17);
        vec3 field=mix(vec3(.019,.006,.034),vec3(.95,.017,.062),ink17);
        field=mix(field,vec3(1.,.847,.765),smoothstep(.43,.556,lum17));
        c=mix(c,field,.59*parry);
    }
    c=mix(c,clamp((c-.287)*1.105+.274,0.,1.),weight17*.8);
    """+post)
