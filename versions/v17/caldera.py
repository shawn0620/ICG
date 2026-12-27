"""The western face of the Moonstep Range. All motion uses film seconds."""
from math import sin, cos, pi, exp, sqrt


_ROCK = ('423f62', '534769', '484866', '574a6d', '655372', '3c435a')
_GLOW = ('ff6731', 'ffa337', 'ffde77', 'ffc448')


def _s(a, b, t):
    q = min(1., max(0., (t-a)/(b-a)))
    return q*q*(3.-2.*q)


def draw(g, seconds, V, X, Y, Z, fit):
    if not 2.23 <= seconds <= 5.595:
        return
    dt = seconds-4.88
    hit = V(17.8, 5.16, -.55)
    up = V(0, 1, 0)
    add = g.geom

    # Backlit escarpments. The saddle behind the target remains low so that the
    # opening left by the departed summit reveals a piece of the sunset.
    for j in range(26):
        z = (j-12)*1.35-.55
        x = 26.4+2.86*sin(j*2.11)
        h = 3.42+_s(.62, 7.2, abs(z+.55))*(4.13+2.02*cos(j*3.55))
        w = 1.71+.58*cos(j*5)
        add('shard', V(x, h*.33, z), (w*1.27, h*.73, w), _ROCK[(j+2)%6],
            6, X(.143*sin(j))@Z(.087*cos(j*2)))
        add('stone', V(x-.67, h*.41, z-.22), (w, h*.405, .76*w),
            '73617e', 6, X(-.15*cos(j)))

    # Broken strata and the cedar terraces on both shoulders.
    for side in (-1, 1):
        for j in range(9):
            z = -.55+side*(3.57+j*1.15)
            x = 19.83+.95*sin(j*4+side)
            h = 4.41+1.62*sin(j*1.81+side*.95)+1.01*cos(j*3.12)
            r = X(side*(.071+.093*sin(j*3.36)))@Z(-.083)
            add('stone', V(x, .21*h, z), (1.89, .63*h, 1.54), _ROCK[j%6], 6, r)
            for k in range(3):
                a = j*5.46+k*4.26+side
                q = V(x+.66*cos(a), .343*h, z+side*.36*sin(a))
                add('shard', q, (.93+.21*sin(a), h*(.62+.137*cos(a)), .795),
                    _ROCK[(j+k+1)%6], 6, r@X(.074*sin(a)))
            base = V(x-1.86, .316*h, z)
            add('stone', base, (1.45, .44, 1.16), '395a5f', 6, X(.083*sin(j)))
            for k in range(3):
                a = j*7.21+k*2.18
                foot = base+V(.56*cos(a), .271, .69*sin(a))
                scale = .51+.214*cos(a)
                for layer in range(3):
                    w = scale*(.41-.074*layer)
                    add('thorn', foot+up*scale*(.32+.279*layer), (w, scale*.44, w),
                        ('203b53', '285262', '3d6a70')[layer], 6)
        # Small watch pagodas and brass meridians give the cliffs a human scale.
        p = V(17.67, 2.39 if side<0 else 2.91, -.55+side*5.115)
        add('stone', p-V(-.73, 1.45, 0), (1.37, 1.54, 1.147), '43455c', 6)
        for level in range(3):
            q = p+up*(.45*level)
            w = .418-.061*level
            add('log', q, (w*.69, .296, w*.69), '273858', 6)
            add('thorn', q+up*.36, (w, .228, w), '313956', 6)
            add('bead', q+up*.154, (w, .039, w), 'c58448', 3)
            for k in (-1, 1):
                add('shard', q+V(-.616*w, 0, .092*k), (.042, .118, .039), 'ffd181', 7)
        add('thorn', p+up*1.611, (.073, .393, .073), 'fbb054', 23)
        add('halo', p+up*1.712, .315, 'd5974b', 3, Y(1.39)@X(.17))
        add('halo', p+up*1.712, .351, 'd5974b', 3, Y(1.19)@X(-.93))

    # Stepped, intact foothills under the impact.
    for j in range(13):
        z = -.55+(j-6)*.635
        h = 2.887+.244*sin(j*3.44)+.24*cos(j*5.13)
        add('stone', V(18.74, .952, z), (2.21, h-.78, 1.11), _ROCK[j%6], 6,
            Z(-.197)@X(.11*sin(j)))
        add('shard', V(18.49, 1.69, z), (1.12, h*.733, .836), _ROCK[(j+1)%6], 6,
            Z(-.293)@X(.073*cos(j)))
        add('stone', V(16.931, .41, z), (1.4, .73+.27*cos(j*2), .977), '374b5b', 6)

    # The foremost vertex of the central block lies exactly at the target.
    # All other summit columns lie behind this plane, even at full height.
    for j in range(-4, 5):
        for k in range(3):
            code = 9*(j+4)+k
            a = code*2.39996
            z = .574*j+.072*sin(a)
            summit = 7.98-.61*abs(j)+.378*sin(a*3.63)+.223*k
            h = (summit-2.36)*.5
            p = V(19.033+.603*k+.087*cos(a), 2.36+h, hit[2]+z)
            scale = V(.808, h, .742)
            rot = X(.056*j+.054*cos(a))@Z(-.084)
            shape = 'shard'
            if j==0 and k==0:
                p = hit+V(.91, 0, 0)
                scale, rot, shape = V(.91, 1.68, 1.04), X(0), 'stone'
            age = max(0., dt-.025*abs(j)-.026*k)
            if age>0:
                sign = (1 if j>0 else -1) if j else (-1 if k==0 else 1)
                v = V(-2.04-1.16*cos(a), 2.2+2.57*cos(a*2.81),
                      sign*(3.63+.85*k+1.17*sin(a)))
                p += v*age-up*9.8*age**2
                rot = X(age*sign*(1.7+sin(a)))@Z(age*1.82*cos(a))@rot
                scale *= 1.-.485*_s(0., .465, age)
            add(shape, p, scale, _ROCK[code%6], 6, rot)
            if k==1:
                add('shard', p+rot@V(-.203, .694*scale[1], .071),
                    scale*V(.69, .352, .63), '96728b', 6, rot)

    if dt<0:
        return
    # Rapidly branching incandescent fissures, followed by the slower blast.
    for j in range(13):
        a = j*2.4
        prev = hit
        for k in range(7):
            reach = _s(.013*k, .013*k+.033, dt)
            if reach<=0:
                break
            angle = a+.107*sin(j*7+k*4.51)
            end = hit+V(-.054-.29*k-.11*sin(k), .581*(k+1)*cos(angle),
                        .567*(k+1)*sin(angle))
            q = prev+(end-prev)*reach
            w = (.041-.0049*k)*_s(.426,.148,dt)
            if w>.001:
                d = q-prev
                add('shard', (prev+q)*.5, (w, .624*sqrt(d@d), w), 'ffb32c', 7, fit(d))
            prev = q
    # Shock shells travel toward the lens. The outer edge curls into smoke.
    for j in range(3):
        age = dt-.054*j
        if .003<age<.631:
            r = .31+(12.2-1.23*j)*age
            p = hit+V(-.19-3.51*age, .22*age, 0)
            rot = Y(pi/2-.128+.088*j)@X(.118*cos(j*2.1))
            if age<.337:
                add('halo', p, (r,r,r), ('ffedb1','ff9737','ffcd76')[j], 7, rot)
            for k in range(68):
                a = pi*k/34+.15*j
                q = p+rot@V(cos(a),sin(a),0)*r*(1.+.026*sin(k*4.36))
                g.spark(q,.18+.71*age,'d5846d' if j else 'ffd5a2',
                        .49*_s(.631,.188,age),6,a,.96)

    # Rolling tongues of fire with smaller tips, hot interior and rising soot.
    burst = 1.-exp(-10.2*dt)
    heat = _s(.887,.213,dt)
    centre = hit+V(-1.32*burst, .845*dt, 0)
    g.spark(centre-V(2.61,0,0), 2.74+2.9*burst,'ffae38',.65*heat)
    for j in range(39):
        a = j*2.4
        age = max(0., dt-.084*(.5+.5*cos(a*3.1)))
        radial = V(-.35-.196*sin(3.52*a), sin(a), cos(a))
        u = 1.-exp(-7.4*age)
        length = (1.23+1.84*(j*.618034%1))*u
        p = centre+radial*length+up*(1.71*age*age)
        r = (.593+.235*sin(j*7.41))*(.086+u)*(.18+.82*heat)
        if j<15:
            p = centre+radial*length*.56+up*(1.03*age)
            r *= 1.42
        add('stone',p,(r,r*(1.016+.57*sin(a)**2),r), 'ef5121',
            24 if j%4==0 else 64, fit(radial))
        if j%2:
            jet = radial+up*(.44*sin(a)+.74*age)
            add('shard',p+jet*.963*r,(r*.362,r*1.56,r*.378),'dc451c',64,fit(jet))
            add('stone',p+jet*.78*r-up*.181*r,(r*.55,r*.663,r*.533),'ff8b2a',24,fit(jet))
        g.spark(p-V(.86*r,0,0), 1.54*r, 'ff9237', .65*heat)
        q = p+up*(.642+1.43*age)+V(.63,0,0)
        rr = (.45+.263*(cos(a)**2))*_s(0,.312,age)*(1.+age)
        if rr>.023:
            add('stone',q,(rr,rr*.897,rr),'583042',65,X(2*age+a))
        for k in range(4):
            cloud = q+V(-1.19+k*.183, .31*k, .548*sin(k*2+j))
            g.spark(cloud, .641+1.21*age, '6d4458' if k else 'ca6557',
                    .693*_s(.062,.415,age),6,a+k,1.16)
    core = .12+1.08*burst*heat
    for j in range(9):
        a = j*2.4+2.*dt
        q = centre+V(-1.08+.33*cos(a*3),.69*sin(a),.78*cos(a))*core
        add('stone',q,V(.69,.61+.17*sin(j),.676)*core,'ff921d',24 if j%3 else 64)
    g.spark(centre-V(core+1.5,0,0),core*1.64,'ffd275',1.22*heat)

    # Ejecta and their incandescent wakes share positions and launch times.
    for j in range(109):
        age = dt-.206*(j*.754878%1.)
        if age<=0:
            continue
        a = j*2.4
        v = V(-3.13-2.01*cos(a*4.73), 3.83+6.81*sin(a), 8.74*cos(a))
        p = hit+v*age-up*(8.7*age**2)
        if p[1]<.036:
            continue
        r = (.087+.138*(j*.618034%1.)**3)*(1.3 if j%7 else 1.84)
        add('stone' if j%3 else 'shard',p,(.86*r,1.34*r,r),_ROCK[j%6],
            62 if j%4==0 else 6, X(6*age+a)@Z(7.9*age-j))
        for k in range(4):
            u = max(0.,age-.012*(k+1))
            q = hit+v*u-up*(8.7*u**2)
            g.spark(q, r*(1.-.149*k), _GLOW[j%4], .68*heat)
    for j in range(614):
        age = dt-.237*(j*.618034%1)
        if age>0:
            a = 2.4*j
            v = V(-5.3+3.14*cos(j*5.51),3.81+12.43*sin(a),13.61*cos(a))
            g.launch(hit,v*(.55+.68*(j*.411%1)),age,.018+.011*(j%4),_GLOW[j%4],
                     1.21*_s(.799,.249,age),5)
