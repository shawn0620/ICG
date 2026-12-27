"""Paired elemental funnels for Slime Duel. No GL context needed at import."""
from math import cos, sin, pi, hypot, sqrt
import sys

import numpy as np


GEOMETRY = ('vortex',)


def geometry(shape):
    """One indexed core and seven fluted spiral sheets per elemental spell.

    point carries the longitudinal coordinate and a periodic radial vector.
    normal carries sheet ID, transverse coordinate and a flag for the core.
    Their actual positions and normals are reconstructed in all render passes.
    """
    if shape not in GEOMETRY:
        raise ValueError(shape)
    grids, triangles = [], []
    start = 0
    for sheet in range(8):
        n, m = (72, 150) if sheet == 0 else (10, 172)
        w, u = np.meshgrid(np.linspace(-1., 1., n+1), np.linspace(0., 1., m+1))
        grid = np.stack((u, np.cos(pi*w), np.sin(pi*w), np.full_like(u, sheet),
                         w, np.full_like(u, float(sheet == 0))), axis=-1)
        grids.append(grid.reshape(-1, 6))
        corners = (np.arange(m)[:, None]*(n+1)+np.arange(n)).reshape(-1, 1)
        triangles.append(start+corners+np.array([0, 1, n+1, 1, n+2, n+1]))
        start += grid.size//6
    return np.vstack(grids).astype('f'), np.vstack(triangles).astype('i')


VERTEX = """
    if(k==81 || k==82){
        // The two launches follow mirror-image paths. The normal frame in
        // the XY plane remains continuous through the horizontal shoulder.
        float side = (k==81) ? -1. : 1.;
        float force = col0.x, head = col1.y, tail = col2.z-.01;
        float u = mix(tail,head,point.x);
        float x = max(0.,(u-.276)/.724);
        float lateral = 5.034*(1.-x*sqrt(x));
        float inward = 10.43*sqrt(x);
        float f0 = min(u/.497,1.);
        float f1 = max(0.,(u-.497)/.503);
        float climb = 1.-f0;
        float arch = 3.55+1.232*smoothstep(22.689,23.296,t);
        float h = -1.894+arch*(1.-climb*climb)-(arch-1.894)*f1*f1*(3.-2.*f1);
        float rise = 4.024*arch*climb-11.928*(arch-1.894)*f1*(1.-f1);
        float z = -1.241*(1.-smoothstep(.319,.962,u));
        // Only move the two nozzles. Anchor the feet of both funnels to
        // their original sigils as the more powerful spell gains ground.
        float lock = smoothstep(.41,.99,u);
        vec3 axis = origin+vec3(side*lateral,h,z)
                  -(origin-vec3(-5.,1.976,0.))*(1.-lock);
        vec3 outwards = normalize(vec3(side*rise,inward,0.));
        vec3 forward = vec3(0.,0.,1.);
        float clock = t-22.1;
        float phase = 21.4*u-10.9*clock+.95*sin(8.9*u-4.4*clock)+side*.417;
        float layer = normal.x, s = normal.y;
        float a = phase;
        float pulse = sin(14.1*u-clock*7.42);
        float w = .207+.843*smoothstep(.0,.393,u)+.107*sin(u*14.6);
        w *= 1.-.735*smoothstep(.49,.99,u);
        w *= 1.+smoothstep(.77,1.,u)*(.43+.28*sin(39.*u-33.*clock+side));
        w *= (.959+.042*pulse)*force;
        float width = 1.;
        if(layer<.5){
            a += atan(point.z,point.y);
            width = .907+.104*sin(3.*a-3.*phase-.97*sin(17.*u-clock*5.83))
                       +.072*sin(5.*a-phase*5.+u*14.+clock*2.);
        }else{
            // Leading blades are broad, trailing streamers are swept thinner.
            float rib = 1.256637*layer;
            float wave = sin((19.+layer)*u-8.83*clock+rib);
            float billow = sin(33.*u-11.4*clock+.73*layer+2.18*wave);
            float thin = (layer>3.5) ? .42 : 1.;
            float flare = (.72+.31*wave)*thin;
            a += rib+s*flare*.825+.33*wave+.154*billow;
            width = 1.035+.043*layer+.167*wave+.164*billow-.231*s*s+.169*s;
            width += .149*sin(u*71.-clock*17.+rib+2.16*s)*s*s;
            // A pair of detached shearing crests rolls up and rejoins the core.
            if(layer>5.5){
                float whip = sin(15.*u-8.24*clock+rib);
                a += 4.8*u+.58*whip+.67*clock-.163*s;
                width = 1.327+.496*whip+.153*wave+.174*s;
            }
            float swell = sin(17.49*u-rib-7.2*clock+1.73*wave);
            float roll = sin(8.1*u+3.73*layer+clock*2.7);
            float shear = smoothstep(-.93,.64,swell+.44*roll);
            width = mix(.815,width,smoothstep(.014,.167,u)*(.35+.65*shear));
            if(k==81)width += .18*shear*s*s;
        }
        // Close each travelling nose with a smooth point. Clip the near
        // end of the tube as the spell is drawn into the fusion.
        float cap = smoothstep(.0,.096,1.-point.x);
        float root = mix(1.,smoothstep(.0,.069,point.x),smoothstep(.0,.082,tail));
        float envelope = mix(.025,1.,sqrt(cap*root));
        vec3 R = outwards*cos(a)+forward*sin(a);
        float wind = sin(4.*a+u*17.-clock*5.6)+.34*sin(a*12.+clock*6.4);
        float gust = sin(5.18*axis.x+3.19*axis.y-6.1*clock+.67*sin(3.4*a+clock*5.));
        width += .074*gust;
        P = axis+R*(w*width*envelope)+
            vec3(-side*inward,rise,0.)*(.0073*wind*w*envelope);
        if(k==81){
            P.y += .204*w*envelope*smoothstep(.27,1.,s*s)*max(.0,gust);
        }else{
            P.y += .065*w*envelope*sin(9.7*P.x+3.21*P.z-13.*clock);
        }
        N = normalize(R-.13*vec3(-side*inward,rise,0.)*.084*cos(8.*u));
        q = vec3(u,cos(a-phase),sin(a-phase));
        localView = vec3(layer,layer<.5 ? 0. : s,force);
    }
"""


SURFACE = """
    if(k==81 || k==82){
        // Use a periodic angular domain so there is no vertical UV seam.
        float clock = t-22.1;
        float flow = q.x*12.44-clock*4.97;
        float theta = atan(q.z,q.y);
        vec2 drift = vec2(q.y+q.z*.67,q.z-q.y*.67);
        vec2 world = P.xy+vec2(P.z*.36,P.z*.16);
        vec2 advect = world*vec2(1.85,1.28)-vec2((k==81?1.:-1.)*1.44,3.57)*clock;
        float billow = fb(advect+drift*.24);
        float wisps = fb(drift*2.21+vec2(flow,flow*.715)+1.83*billow);
        float lace = noise(drift*12.12+vec2(flow*2.43,-flow*1.28));
        float ribbon = sin(2.*theta+wisps*4.17+sin(q.x*14.2-3.71*clock));
        float strand = .5+.5*sin(theta*8.+wisps*7.57+flow*.43);
        float sideGlint = pow(1.-min(1.,abs(dot(n,v))),2.35);
        float edge = smoothstep(.782,1.,abs(localView.y));
        float sheet = step(.5,localView.x);
        float broken = fb(advect*2.34+vec2(1.84*wisps,.31*localView.x));
        float strength = .52*billow+.48*broken;
        if(sheet>.5 && strength < .156+.218*pow(abs(localView.y),1.61)+.195*step(4.5,localView.x))
            discard;
        float light = clamp(-.135+.418*wisps+.723*strength+.072*ribbon+.073*strand+.063*sheet,0.,1.);
        float trim = smoothstep(.76,.994,strand)*smoothstep(.38,.75,lace);
        if(k==81){
            float lick = fb(advect*vec2(3.41,1.07)+vec2(billow*3.4,flow*.66));
            light += .623*(lick-.49);
            h = mix(vec3(.501,.009,.019),vec3(1.242,.122,.008),smoothstep(.084,.417,light));
            h = mix(h,vec3(1.566,.743,.049),smoothstep(.376,.664,light));
            h += vec3(.409,.413,.131)*(.75*sideGlint+.33*trim+smoothstep(.581,.891,light));
            h = mix(h,vec3(1.593,1.015,.337),edge*(.078+.54*lick));
        }else{
            light += .313*(broken-.41);
            h = mix(vec3(.026,.051,.353),vec3(.009,.422,1.083),smoothstep(.11,.593,light));
            h = mix(h,vec3(.063,.967,1.269),smoothstep(.477,.722,light));
            h += vec3(.423,.503,.798)*(sideGlint+.32*trim);
            float foam = max(edge*(.17+.58*lace),smoothstep(.723,.954,lace)*strand);
            foam += smoothstep(.612,.824,broken)*smoothstep(.32,.6,wisps);
            h = mix(h,vec3(.879,1.34,1.53),clamp(foam,0.,1.));
        }
        h *= .71+.29*localView.z;
    }
"""


def cyclone(g, t, p, warm, force, reach):
    """Summon from the lake behind each caster and converge at p."""
    # Direct playback runs slime.py as __main__. Never import the entry script
    # twice or allocate an extra OpenGL context when packaging the film.
    engine = sys.modules.get('slime') or sys.modules['__main__']
    if not hasattr(engine, 'seal'):
        import slime as engine
    V, X, fit, smooth = engine.V, engine.X, engine.fit, engine.smooth
    side = -1 if warm else 1
    start = 22.188 if warm else 22.411
    if t <= start or force < .001:
        return
    colour, hot = ('ff4219', 'ffcb50') if warm else ('218aff', 'acefff')
    base = V(-5.,1.976,0.)
    floor = base+V(side*5.034, -1.894, -1.241)
    seal_size = smooth(start, start+.345, t)*smooth(24.274, 23.907, t)
    if seal_size > .01:
        engine.seal(g, t, floor, 1.417*seal_size, warm, X(.5*pi), 12)
    growth = smooth(start+.073, start+.548, t)
    power = (.67+.33*force)*growth*smooth(24.397, 24.162, t)
    power *= 1.-side*.135*(p[0]-base[0])
    if power < .011:
        return
    head = growth*(reach+(.248 if warm else .096)*(1.-reach))
    tail = .996*smooth(24.174, 24.396, t)
    g.geom('vortex', p, (power, head, .01+tail), colour, 81 if warm else 82)

    # Fire crests and flung droplets peel off the accelerating helical sheets.
    # The same moving frame is used for geometry, particles and the shader.
    clock = t-22.1
    arch = 3.55+1.232*smooth(22.689, 23.296, t)
    for j in range(235):
        f = (clock*(.366+.034*(j%5))+j*.61803399) % 1.
        u = tail+f*(head-tail)
        fade = power*sin(pi*f)**.69
        if fade < .026:
            continue
        x = max(0., (u-.276)/.724)
        inward = 10.43*sqrt(x)
        climb = max(0., 1.-u/.497)
        drop = max(0., (u-.497)/.503)
        rise = 4.024*arch*climb-11.928*(arch-1.894)*drop*(1.-drop)
        axis = base+(p-base)*smooth(.41,.99,u)+V(side*5.034*(1.-x*sqrt(x)),
                   -1.894+arch*(1.-climb**2)-(arch-1.894)*drop**2*(3.-2.*drop),
                   -1.241*(1.-smooth(.319,.962,u)))
        normal = V(side*rise, inward, 0)/hypot(inward, rise)
        tangent = V(-side*inward, rise, 0)/hypot(inward, rise)
        phase = 21.4*u-10.9*clock+.95*sin(8.9*u-4.4*clock)+side*.417
        a = phase+2.4*j+.793*sin(j*7.13+clock*2.61)
        w = (.207+.843*smooth(0.,.393,u)+.107*sin(u*14.6))*power
        w *= (1.-.735*smooth(.49,.99,u))*(1.168+1.057*(j*.715%1))
        radial = cos(a)*normal+V(0,0,sin(a))
        velocity = .673*tangent+.88*(-sin(a)*normal+V(0,0,cos(a)))
        pos = axis+radial*w
        # Semi-transparent eddies sit beside the torn lip of the solid mesh.
        # Their different velocities prevent a repeating ladder of circles.
        steam = sin(j*9.47+clock*3.69)
        cloud = pos+V(.074*steam,.137*steam,.107)
        haze = ('ff8b38' if j%3 else 'a44235') if warm else ('c6eaff' if j%3 else '559ffe')
        g.spark(cloud, (.587+.21*steam)*fade, haze, (.288+.153*steam)*fade, 6, a, 1.39)
        if j%3 == 1:
            r = fade*(.061+.042*cos(j*7.34))
            if warm:
                g.geom('bud', pos, (r, r*(3.63+2.11*steam), r*.81),
                       'ff8531',73,fit(velocity+V(0,.61,0)))
            else:
                age = (clock*1.93+.385*j)%1
                drop = pos+radial*(.431*age)-V(0,.51*age*age,0)
                w_drop = r*(1.-age**2)**.5
                g.geom('bead', drop, (w_drop,w_drop*(1.71+.47*steam),w_drop),
                       '94e6ff',63,fit(velocity-V(0,age,0)))
                g.spark(drop, r*.74, hot, .89*(1.-age), 2)
        g.spark(pos, (.113+.057*(j%3))*fade, hot if j%3 else colour,
                .746*fade, 1 if j%18==0 else 0, a)
        if j%3==2 and warm and w>.38:
            g.spark(pos+V(0,.162,0), .68*fade, colour, .43*fade, 0)
    if seal_size < .008:
        return
    for j in range(31):
        u = (1.734*clock+j*.381966)%1
        a = 2.4*j+side*.417
        q = floor+V(cos(a)*.309,0,sin(a)*.309)
        g.launch(q, V(cos(a)*2.01, 2.15+1.314*sin(j),sin(a)*2.01),
                 .461*u, .031*seal_size, hot, .931*seal_size*(1.-u), 5 if warm else 4)
