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
        float phase = 17.3*u-9.86*clock+.95*sin(8.9*u-4.4*clock)+side*.417;
        float layer = normal.x, s = normal.y;
        float a = phase;
        float pulse = sin(14.1*u-clock*7.42);
        float w = .216+.755*smoothstep(.0,.393,u)+.131*sin(u*14.6);
        w *= 1.-.735*smoothstep(.49,.99,u);
        w *= 1.+smoothstep(.77,1.,u)*(.43+.28*sin(39.*u-33.*clock+side));
        w *= (.959+.042*pulse)*force;
        float width = 1.;
        if(layer<.5){
            a += atan(point.z,point.y);
            width = .681+.148*sin(3.*a-3.*phase-.97*sin(17.*u-clock*5.83))
                       +.114*sin(5.*a-phase*5.+u*14.+clock*2.);
        }else{
            // Leading blades are broad, trailing streamers are swept thinner.
            float rib = 1.256637*layer;
            float wave = sin((19.+layer)*u-8.83*clock+rib);
            float billow = sin(33.*u-11.4*clock+.73*layer+2.18*wave);
            float thin = (layer>3.5) ? .386 : 1.;
            float flare = (.64+.36*wave+.115*billow)*thin;
            a += rib+s*flare*.744+.43*wave+.294*billow;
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
            width = mix(.572,width,smoothstep(.014,.167,u)*(.29+.81*shear));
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
        // Break the uniform winding with a height-dependent eddy field.
        float broken = sin(47.*u-12.3*clock+layer+1.2*wind);
        float peel = max(.0,broken*gust+.34*wind)*smoothstep(.12,.98,abs(s));
        if(layer<.5)peel=0.;
        width += .145*gust+.221*peel;
        float lift = sin(31.*u-clock*11.3+1.512*layer+2.2*gust);
        vec3 curl = vec3(.225*lift,.223*wind+.47*peel,.154*gust);
        float keep = sin(3.141593*point.x);
        float vortexSize = w*envelope;
        P = axis+R*(vortexSize*width)+vortexSize*keep*
            (curl + vec3(-side*inward,rise,0.)*(.012*wind+.014*peel));
        if(k==81){
            P.y += .462*vortexSize*peel;
            P.z -= vortexSize*.28*smoothstep(.17,.47,u)*(1.-smoothstep(.61,.796,u));
        }else{
            P.y += .125*vortexSize*sin(9.7*P.x+3.21*P.z-13.*clock);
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
        if(sheet>.5 && strength < .209+.239*pow(abs(localView.y),1.61)+.124*step(4.5,localView.x))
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
        h *= (.71+.29*localView.z)*(.819+.181*sheet+.093*sideGlint);
    }
    if(k==84){
        // Faceted ice has dark transmitted interiors and razor-bright seams.
        float vIce=abs(dot(normalize(N),normalize(eye-P)));
        float bevel=pow(1.-clamp(vIce,0.,1.),2.4);
        float glint=pow(abs(dot(n,normalize(vec3(.61,.51,.60)))),12.);
        float fissure=abs(sin(dot(q,vec3(1.75,3.77,2.86))+P.y*.69));
        h=mix(vec3(.019,.051,.29),C,.25+.42*vIce+.21*q.y);
        h+=vec3(.23,.66,.84)*bevel+vec3(1.24,1.18,1.54)*glint;
        h+=vec3(.31,.43,.63)*(1.-smoothstep(.014,.057,fissure));
        h+=vec3(.47,.61,.72)*smoothstep(.52,.965,abs(q.y));
    }
"""


def _dragon(g, e, t, p, power, head, tail, axis):
    """The same red dragon that flew over the lake rises out of the fire."""
    V, Y, Z, fit = e.V, e.Y, e.Z, e.fit
    sec = e.output_time(t)
    rise = e.smooth(22.761, 23.26, sec)
    scale = 1.354*e.smooth(22.731, 23.065, sec)*e.smooth(24.296, 24.112, sec)
    if scale < .025:
        return
    wave = sec-23.26
    u = min(.566+.043*sin(8.4*wave)+.039*(p[0]+5.), head*.958)
    crown = axis(u)+V(.233+.367*rise, -.246*rise+.132*sin(9*wave), 1.29*rise+.16)
    direction = p-crown
    pitch = np.arctan2(direction[1],direction[0])*.776+.67*(1.-rise)
    frame = Y(-.217+.072*sin(8*wave))@Z(pitch)
    base = crown-frame[:,0]*.412*scale
    # Curve away from the face before folding back into the vortex. Scales,
    # belly plates and the spines all follow this one articulated silhouette.
    start = axis(max(.062, min(tail, u)))
    elbow = start+V(-1.352,.739+rise,.745)
    shoulder = base-frame[:,0]*2.05*rise+V(-.26,-.25,-.19)
    last = start
    for j in range(1,26):
        a = j/25
        b = 1.-a
        neck = start*b**3+3*a*b*b*elbow+3*a*a*b*shoulder+a**3*base
        neck += V(.393*sin(a*8.4-5.18*wave),0,.168*cos(a*7.4-5.51*wave))*sin(pi*a)
        r = (.064+.274*a**.88)*scale
        d = neck-last
        ridge = e.unit(V(-d[1],d[0],.01))
        g.geom('gem',neck,(r,r+.044,r),'bc2519',72,fit(d))
        e.line(g,last,neck,.963*r,'c82a1c',72,'gem')
        g.geom('bead',neck-.69*r*ridge+V(0,0,.415*r),(.628*r,.558*r,.39*r),
               'ffb235',72,fit(d))
        g.geom('shard',neck+.16*r*ridge+V(0,0,.954*r),
               (.331*r,.446*r,.086*r),'f07021',72,fit(d-.06*ridge))
        if j%2:
            spike = e.unit(ridge-.62*e.unit(d))
            g.geom('thorn',neck+spike*1.146*r,(.316*r,1.16*r,.331*r),
                   'ffae27',73,fit(spike))
            g.spark(neck+spike*1.796*r,1.04*r,'fc5417',.83)
        last = neck
    e.dragon_head(g,t,2.79+.308*sin(5.88*wave),crown,frame,scale)
    mouth = crown+frame@V(.74,-.117,0)*scale
    g.spark(crown+frame@V(-.419,.174,-.33),1.204*scale,'ff7220',.44)
    if rise>.51:
        # Leave the contact disc clear. The breath feeds back into the jet
        # just short of its pressure front instead of piercing the barrier.
        end = axis(min(.899,head))
        strength = power*e.smooth(.51,1.,rise)*e.smooth(24.272,24.116,sec)
        for i in range(20):
            slide = (i*.618034+sec*3.82)%1.
            f = slide*slide*.42+.58*slide
            spread = .222*sin(pi*f)
            q = mouth+(end-mouth)*f+V(0,spread*cos(2.4*i),spread*sin(2.4*i))
            radius = (.052+.12*slide)*strength
            if radius>.008:
                g.geom('bud',q,(radius,2.91*radius,radius),'ffcd35',73,fit(end-mouth))
                g.spark(q,3.71*radius,'ffae29',.651)


def _frost(g, e, t, power, head, tail, axis):
    """Independent crystal facets, spin and a chain of arcing discharges."""
    V, X, Y, Z = e.V, e.X, e.Y, e.Z
    spin = t-22.41
    tips = []
    for j in range(21):
        f = .054+.889*((j*.618034+spin*.39)%1)
        u = tail+f*(head-tail)
        amp = power*sin(pi*(f-.054)/.889)**.82
        if amp < .029:
            continue
        a = j*2.4+5.25*spin
        swing = e.smooth(.05,.63,u)
        r = .492+.978*swing
        rot = Z(-1.36*swing)
        radial = rot@V(cos(a),0,sin(a))
        center = axis(u)+radial*(r*power)+V(0,.069*cos(j*4+t*8),.146)
        size = amp*(.253+.461*((j*.786)%1))
        twist = rot@Z(.56*sin(a)+.57*cos(2.4*j))@Y(t*(3.+j%4)+a)@X(.684*cos(a))
        g.geom('shard',center,(size*.318,size,size*.272),'59dcff',84,twist)
        tip = center+twist[:,1]*size
        if j%3==1:
            for sign in (-1,1):
                stem = twist@Z(.645*sign)
                g.geom('shard',center+stem[:,1]*size*.165,
                       (.176*size,.595*size,.17*size),'b1efff',84,stem)
        sparkle = (.5+.5*cos(a*3.79-j))**5
        g.spark(tip,.122+.512*size,'d9faff',amp*(.334+1.814*sparkle),1,a)
        g.spark(center,.074+.472*size,'76eaff',amp*.473)
        if f>.12 and f<.892 and radial[2]>-.24:
            tips.append((u,tip))
    sec = e.output_time(t)
    # A second, wider orbit keeps the travelling discharge visible over the
    # spray. Its high side never crosses the caster at the water level.
    crown = e.window(sec,22.961,23.174,24.057,24.241)*power
    if crown>.017:
        arc = []
        for j in range(5):
            f = .295+.103*j+.021*sin(5.7*spin+j*1.87)
            u = tail+f*(head-tail)
            a = 1.27*j+spin*4.11
            lift = .296+.49*sin(a)
            q = axis(u)+V(.48*cos(a),lift,1.198+.146*cos(a))*crown
            rot = Z(.433*cos(a)-.29*j)@Y(4.22*spin+.74*j)@X(.373*sin(a))
            radius = crown*(.398+.131*sin(a*1.35))
            for k in (-1,0,1):
                spine = rot@Z(.49*k)
                w = radius*(1.-.48*abs(k))
                mid = q+spine[:,0]*radius*.156*k
                g.geom('shard',mid,(.235*w,w,.19*w),'94eaff',84,spine)
                e.line(g,mid+spine[:,2]*w*.168,mid+spine[:,1]*w,.009*crown,'b2f9ff')
            tip = q+rot[:,1]*radius
            arc.append(q)
            g.spark(tip, .292*crown, 'e4fbff', .91+.79*sin(a*3.64)**2,1,spin+j)
        for j,(a,b) in enumerate(zip(arc,arc[1:])):
            pulse = .59+.41*sin(27.*spin-1.88*j)
            if pulse>.28:
                e.bolt(g,t,a,b,'77caff',(.014+.011*pulse)*crown,.153*crown,j*2.78)
    tips.sort(key=lambda pt:pt[0])
    if power>.236 and len(tips)>=3:
        for j in range(3):
            beat = sec*6.91+j*.701
            level = sin(pi*(beat%1))**2
            if level<.32:
                continue
            idx = (int(beat)*7+j*2)%(len(tips)-1)
            a,b = tips[idx][1],tips[idx+1][1]
            if np.linalg.norm(a-b)>3.25:
                continue
            e.bolt(g,t,a,b,'699bff',.023*level,.136+level*.074,j*4.6)
            if level>.832:
                g.spark(b,.467,'87edff',.89*level,1,t)


def _collapse(g, e, t, floor, warm, hot, colour):
    # At the instant the engraved ring breaks, the fragments still lie on
    # the same circumferences, then peel outward and spin into the lake.
    age = t-24.009
    if age<0:
        return
    V, X, Y, Z = e.V, e.X, e.Y, e.Z
    radius = 1.417*e.smooth(24.274,23.907,24.009)
    for j in range(28):
        a = 2*pi*j/28
        v = .51+.93*(j*.618034%1)
        dt = max(0., age-.036*(j%4))
        weight = e.smooth(.372,.201,age)*e.smooth(.0,.018,age)
        if weight < .012:
            continue
        angular = a+.66*dt*sin(j*5)
        lift = dt*(2.61+1.673*v)-8.45*dt**2
        mid = floor+V(cos(angular)*(radius+dt*2.49*v),
                      lift,sin(angular)*(radius+dt*2.49*v))
        spin = Y(-angular)@X((1.57+dt*17*sin(j*11)))@Z(dt*9*cos(j))
        g.geom('shard',mid,(.036*weight,.179*weight,.053*weight),
               hot if j%3 else colour,7,spin)
        out = V(cos(a),0,sin(a))
        g.geom('shard',mid-out*.236+V(0,dt*1.67,0),(.024*weight,.138*weight,.034*weight),
               colour,7,spin@Y(.8))
        g.spark(mid,.182*weight,hot,.91,1,a+t)
        g.launch(mid,out*1.38+V(0,1.49,0),dt,.036*weight,hot,.82,5)


def _steam(g, e, sec, p):
    V = e.V
    strength = e.window(sec,23.26,23.373,24.229,24.392)
    if strength<.015:
        return
    wake = e.pressure_centre(sec-.065)
    for j in range(96):
        u = (j*.6132+sec*(.526+.243*(.5+.5*sin(j*4))))%1
        glow = sin(pi*u)**.77*strength
        a = 2.4*j+4.56*u
        spread = (.14+.925*u)*(.54+.486*cos(j*7.31))
        # Slightly behind the meeting surface, rising clear of both eyes.
        q = p+(wake-p)*u+V(
            spread*cos(a)+.192*u*sin(sec*6.75+4*u),.176+u*3.75,-.454+spread*sin(a)*.537)
        g.spark(q,.263+.713*u,'f8b3af' if j%3==1 else 'b8ccff',
                .396*glow,6,a,1.27)
        if j%5==0:
            g.spark(q,.149+.156*u,'ffe1d2',glow*.71)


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
    if seal_size > .01 and t<24.027:
        engine.seal(g, t, floor, 1.417*seal_size, warm, X(.5*pi), 12)
    _collapse(g,engine,t,floor,warm,hot,colour)
    if warm:
        _steam(g,engine,engine.output_time(t),p)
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
    def centre(u):
        x = max(0., (u-.276)/.724)
        climb = max(0., 1.-u/.497)
        drop = max(0., (u-.497)/.503)
        return base+(p-base)*smooth(.41,.99,u)+V(side*5.034*(1.-x*sqrt(x)),
                   -1.894+arch*(1.-climb**2)-(arch-1.894)*drop**2*(3.-2.*drop),
                   -1.241*(1.-smooth(.319,.962,u)))
    if warm:
        _dragon(g,engine,t,p,power,head,tail,centre)
    else:
        _frost(g,engine,t,power,head,tail,centre)
    for j in range(213):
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
        axis = centre(u)
        normal = V(side*rise, inward, 0)/hypot(inward, rise)
        tangent = V(-side*inward, rise, 0)/hypot(inward, rise)
        phase = 17.3*u-9.86*clock+.95*sin(8.9*u-4.4*clock)+side*.417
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
                w_drop = r*max(.001,sin(pi*age))**.43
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
