"""Static city set for the rain-soaked Shinjuku intersection.

The shared engine instances one small hard-edged cuboid for the facades,
sign lettering, fixtures, and bent cable runs. All sizes below are full spans.
"""
from math import cos, sin, pi
import numpy as np
import slime as s


def geometry():
    """A unit box extending from -1 to 1, with separate normals on each face."""
    vertices, triangles = [], []
    for i in range(3):
        for sign in (-1, 1):
            a = np.eye(3)[i] * sign
            b = np.eye(3)[(i+1) % 3]
            c = np.cross(a, b)
            left = len(vertices)
            for v in (a-b-c, a+b-c, a+b+c, a-b+c):
                vertices.append((*v, *a))
            triangles.extend((left, left+1, left+2, left, left+2, left+3))
    return np.asarray(vertices, dtype='f'), np.asarray(triangles, dtype='i')


# This material patch is inserted inside slime.FRAG's main function.
SURFACE = r"""
    if(k>=90 && k<=99){
        fog=0.;
        vec2 panel=q.xy;
        float side=step(.5,abs(n.x));
        vec2 street=vec2(mix(P.x,-P.z,side),P.y);
        float farCity=smoothstep(10.,47.,-P.z);
        float distanceVeil=smoothstep(17.,61.,d);
        float cool=cos(P.x*.39+.15*P.y);
        vec3 haze=mix(vec3(.113,.085,.239),vec3(.071,.196,.389),.52+.43*cool);
        vec3 lightWash=mix(vec3(.176,.024,.105),vec3(.009,.128,.199),.5+.5*sin(P.x*.474+.74));
        float facing=.71+.23*n.z+.14*n.y;
        h=C*(.14+.31*facing)+lightWash*.314;
        if(k==90 || k==91){
            // Room-by-room lighting in world space. Window sills, blinds,
            // darker unoccupied floors and warm pockets of late-night light.
            bool shop=k==91;
            vec2 unitSize=shop?vec2(1.116,2.69):mix(vec2(1.174,1.763),vec2(1.412,2.143),step(.43,C.b));
            vec2 windowUV=(street+vec2(8.431,.003))/unitSize;
            vec2 room=floor(windowUV);
            vec2 cell=fract(windowUV);
            vec2 aa=min(vec2(.36),fwidth(windowUV)*.63);
            vec2 border=shop?vec2(.03,.064):vec2(.076,.157);
            vec2 opening=smoothstep(border-aa,border+aa,.5-abs(cell-.5));
            float glass=opening.x*opening.y*step(abs(n.y),.5);
            float seed=hash(room+floor(P.z)*vec2(.139,1.51));
            float floorSeed=hash(vec2(floor(room.x*.217),room.y));
            float on=shop?.89:step(.461,.68*seed+.32*floorSeed);
            vec3 lightHue=shop?C:mix(vec3(.235,.567,.96),vec3(1.,.695,.362),step(.694,floorSeed));
            float shade=1.-.32*step(.756,seed)*step(cell.y,.763);
            float val=shop?.54:.37;
            float blinds=.78+.22*smoothstep(-.4,.421,sin(27.*cell.y+12.*seed));
            vec3 glow=lightHue*val*shade*(.29+.764*seed)*on*blinds;
            glow+=lightHue*.213*smoothstep(.69,.77,cell.y)*(1.-smoothstep(.82,.875,cell.y))*on;
            if(shop){
                float height=.205+.443*hash(vec2(floor(10.*street.x),floor(P.z)));
                float stock=1.-.501*step(cell.y,height)*step(.086,fract(4.*cell.y));
                glow*=stock*(.87+.26*cos(street.x*4.+.49));
                glow+=C*.271*(1.-smoothstep(.017,.047,abs(fract(4.*cell.y)-.078)));
                glow+=C*.64*exp(-abs(cell.y-.818)*16.);
            }
            vec3 steel=C*(.108+.13*facing)+.031*vec3(.44,.64,1.);
            vec3 pane=vec3(.032,.053,.123)+lightWash*(.317+.284*cos(.53*street.x));
            pane+=.041*vec3(.46,.83,1.)*pow(1.-abs(dot(v,n)),3.);
            h=mix(steel,pane+glow,glass);
            h+=lightWash*exp(-abs(P.y-3.66)*.326)*.51;
            h+=.027*smoothstep(.91,.99,cell.y)*vec3(.58,.76,1.);
            h*=facing;
        }else if(k==92){
            // Frame stock, gutters, metal casings, parapets and kerb stones.
            h=C*(.35+.19*n.z+.24*n.y)+.26*lightWash;
            h+=vec3(.126,.163,.266)*pow(1.-abs(dot(v,n)),3.);
            h+=vec3(.15,.18,.31)*max(0.,n.y)*.41;
        }else if(k==93){
            // Coloured enamel sign cabinets with inset neon strips.
            vec2 band=abs(panel);
            float edge=max(band.x,band.y);
            float line=1.-smoothstep(.012,.047,abs(edge-.908));
            h=C*(.207+.27*edge+.54*line)+vec3(.045,.013,.072);
            h+=C*.047*step(.764,fract(street.x*9.54));
            h*=.64+.36*abs(n.z);
        }else if(k==94){
            // Narrow neon tubes with a paler, hotter filament down the middle.
            float bright=1.-smoothstep(.031,.834,abs(q.x));
            h=C*(1.146+.639*bright)+C*C*.217+.094*bright;
            h*=.819+.181*abs(n.z);
        }else if(k==95){
            h=C*(.587+.139*n.z+.073*sin(7.*P.x+2.*P.z))+.083*C*C;
        }else if(k==96){
            // An original moving billboard: a striped setting sun, distant
            // towers and their staggered reflections in a neon harbour.
            vec2 u=panel;
            vec2 p=u-vec2(.194,.192);
            float sunShape=1.-smoothstep(.51,.53,length(p*vec2(1.324,1.)));
            float stripe=smoothstep(.052,.169,fract(p.y*8.53)+.413*p.y);
            vec3 night=mix(vec3(.396,.053,.22),vec3(.016,.048,.183),smoothstep(-.464,.94,u.y));
            vec3 sunHue=mix(vec3(1.,.047,.189),vec3(1.14,.743,.264),smoothstep(-.297,.436,p.y));
            vec3 display=mix(night,sunHue,sunShape*stripe);
            float tower=hash(vec2(floor((u.x+2.)*12.),1.16));
            float waterline=abs(u.y+.5);
            float skyline=step(waterline,.093+.394*tower*tower);
            display=mix(display,vec3(.053,.063,.172),skyline);
            display+=C*step(.834,hash(floor(43.*u)))*skyline*.38;
            display=mix(display,display*vec3(.42,.61,.95)+.236*C*step(.774,sin(63.*u.y-2.4*t)),step(u.y,-.5));
            if(P.x>0.){
                // The opposite shop advertises a lunar observatory.
                vec2 sky=u*vec2(1.34,1.);
                vec2 p0=sky-vec2(-.164,.113);
                float moon=1.-smoothstep(.52,.534,length(p0));
                float eclipse=smoothstep(.474,.486,length(p0-vec2(.213,.146)));
                display=mix(vec3(.096,.057,.277),vec3(.009,.524,.663),.45-.465*u.y);
                display+=vec3(.069,.387,.532)*exp(-4.*dot(p0,p0));
                display+=vec3(.742,1.163,1.262)*moon*eclipse;
                vec2 dust=sky*6.;
                vec2 shift=fract(dust)-.5;
                float seed=hash(floor(dust));
                display+=step(.843,seed)*(1.-smoothstep(.001,.008,abs(shift.x*shift.y)))
                       *(.499+.349*cos(2.31*t+seed*157.))*(1.-smoothstep(.04,.216,length(shift)));
                float orb=length(vec2(p0.x,(p0.y-.33*p0.x)*3.63));
                display+=vec3(.481,.673,.992)*(1.-smoothstep(.006,.063,abs(orb-1.066)))
                       *smoothstep(.03,.27,length(p0));
                display+=vec3(.118,.684,.957)*(1.-smoothstep(.02,.052,abs(u.y+.691-.084*sin(6.*u.x+.891*t))));
            }
            if(abs(P.x)>14.){
                vec2 a=u*vec2(1.34,1.);
                float arc=length(a);
                float rays=cos(17.*atan(a.y,a.x)+3.35*arc+.354*t);
                display=vec3(.153,.024,.193)+C*.385*smoothstep(.604,.86,rays);
                display+=vec3(1.,.53,.218)*(1.-smoothstep(.013,.041,abs(arc-.66)));
                display=mix(display,vec3(.944,.448,.066),1.-smoothstep(.23,.256,abs(a.x)+abs(a.y)));
            }
            h=display*(.834+.137*step(.22,fract(81.*u.y)));
        }else if(k==97){
            // Sparse cable silhouettes. A subpixel section is coverage
            // blended by MSAA, with a light stipple for thicker close views.
            if(mod(floor(gl_FragCoord.x)+2.*floor(gl_FragCoord.y),5.)<1.)discard;
            h=vec3(.069,.08,.155)+.29*C;
        }else if(k==98){
            // A stylised enamel road direction board.
            vec2 a=panel*vec2(2.73,1.);
            float bar=step(abs(a.y),.082)*step(abs(a.x),2.03);
            float fork=step(abs(a.y-a.x-.66),.104)*step(abs(a.x+.399),.259);
            float arrow=step(abs(abs(a.y)+a.x-2.07),.129)*step(abs(a.y),.436);
            h=C*.47+min(1.,bar+arrow+fork)*vec3(.76,.859,.997);
        }else{
            h=C*(1.238+.746*max(n.z,0.))+.198*C*C;
        }
        h+=vec3(1.,.321,.113)*min(.387,flare*fall(magic)*1.53)*max(0.,dot(n,normalize(magic-P)));
        h=mix(h,haze,.36*farCity+.253*distanceVeil);
    }
"""


def _block(g, xyz, span, tint, kind=92, rot=None):
    g.geom('block',s.V(*xyz),s.V(*span)*.5,tint,kind,s.I if rot is None else rot)


def _bar(g,a,b,width,tint,kind=92):
    a,b=s.V(*a),s.V(*b)
    delta=b-a
    _block(g,(a+b)*.5,(width,np.linalg.norm(delta)+width*.47,width),tint,kind,s.fit(delta))


# Strokes in a 16-unit square, drawn from the top-left. Each path is a
# separate bent tube. The glyphs are all modelled in the scene, without fonts.
_STROKES={
 '新': '4,1 4,3/1,3 8,3/2,4 3,7/6,4 5,7/1,7 8,7/1,10 8,10/4,7 4,15/4,10 1,14/4,10 7,13/15,1 10,3 10,10 8,15/10,7 15,7/13,7 13,15',
 '宿': '8,1 8,3/1,6 1,3 15,3 15,6/6,5 1,11/4,8 4,15/7,6 14,6/11,6 10,9/7,15 7,9 14,9 14,15/7,12 14,12/7,15 14,15',
 '月': '2,15 4,11 4,2 13,2 13,15 10,15/4,6 13,6/4,10 13,10',
 '光': '8,1 8,7/2,2 5,6/14,2 11,6/1,8 15,8/6,8 5,12 1,15/10,8 10,14 14,14 15,12',
 '星': '3,1 13,1 13,6 3,6 3,1/3,3.5 13,3.5/4,7 1,11/4,9 14,9/8,7 8,15/3,12 13,12/1,15 15,15',
 '空': '8,1 8,3/1,6 1,3 15,3 15,6/6,4 2,8/10,4 10,7 14,7/3,10 13,10/8,10 8,15/1,15 15,15',
 'カ': '2,5 14,5 12,14 9,14/8,1 7,8 5,12 2,15',
 'フ': '2,3 14,3 12,9 9,12 4,15',
 'ェ': '4,7 12,7/8,7 8,14/2,14 14,14',
 'ネ': '6,1 10,3/2,5 13,5 7,10 1,13/8,10 8,15/11,10 15,13',
 'オ': '1,5 15,5/10,1 10,15 7,14/10,5 5,10 1,12',
 'ン': '2,3 6,6/2,14 8,12 12,8 15,3',
 'ラ': '3,2 13,2/1,6 14,6 12,11 8,14 5,15',
 'ー': '1,8 15,8',
 'メ': '3,5 13,13/12,1 9,8 5,12 2,14',
 'ホ': '1,5 15,5/8,1 8,15 5,15/4,8 1,13/12,8 15,13',
 'テ': '3,2 13,2/1,6 15,6/9,6 8,11 4,15',
 'ル': '5,3 4,11 1,14/9,1 9,14 13,11 15,8',
 'B': '3,15 3,1 10,1 13,4 10,8 3,8/10,8 13,11 11,15 3,15',
 'A': '1,15 8,1 15,15/4,10 12,10',
 'R': '3,15 3,1 11,1 14,4 11,8 3,8/9,8 14,15',
 'L': '3,1 3,15 14,15',
 'I': '4,1 12,1/8,1 8,15/4,15 12,15',
 'V': '1,1 8,15 15,1',
 'E': '14,1 3,1 3,15 14,15/3,8 12,8',
 'H': '2,1 2,15/14,1 14,15/2,8 14,8',
 '2': '2,3 5,1 12,1 14,4 3,15 14,15',
 '4': '11,15 11,1 1,11 15,11',
}


def _word(g,x,y,z,label,size,tint,vertical=False):
    for i,char in enumerate(label):
        advance=(i-(len(label)-1)*.5)*size*1.076
        x0=x+(0 if vertical else advance)
        y0=y-(advance if vertical else 0)
        for path in _STROKES[char].split('/'):
            prev=None
            for point in path.split():
                a,b=map(float,point.split(','))
                end=(x0+(a-8)*size/16,y0+(8-b)*size/16,z)
                if prev is not None:
                    _bar(g,prev,end,size*.063,tint,94)
                prev=end


def _skyline(g):
    # Distant offset tiers keep the vanishing street open between the shops.
    rng=np.random.default_rng(716)
    for row,z in enumerate((-42.,-31.,-21.)):
        for j in range(-8,9):
            x=j*7.17+(-1,2.3,0)[row]
            w=rng.uniform(4.41,7.79)
            h=rng.uniform(14.,29.)-row*3.76
            if row==2 and abs(j)<1:
                continue
            if row==1 and j==0:
                h=6.8
            if row==0 and j==0:
                h=9.76
            front=z+rng.uniform(-2.1,1.76)
            base=('182757','261f56','22366f','2c2461')[j%4]
            ink=('4562ed','f94470','297fd8','8558ef')[j%4]
            _block(g,(x,h*.5,front-3.4),(w,h,6.8),base,90)
            _block(g,(x,h+.44,front-3.4),(w*.74,.88,4.84),'1a2241')
            _block(g,(x+.094,h-.123,front+.017),(w,.128,.068),ink,95)
            if (j+row)%3==1:
                _block(g,(x-.7,h+1.91,front-2.51),(.092,3.27,.092),'362945')
                _block(g,(x-.7,h+3.57,front-2.51),(.158,.196,.158),'ff2136',99)
            if (j-row)%4==1:
                _block(g,(x-w*.447,h*.5,front+.025),(.133,h,.15),ink,95)
    # Diagrids and twin setback crowns pick out two landmarks in silhouette.
    for sign in (-1,1):
        x=sign*10.16
        z=-27.6
        h=24.8 if sign>0 else 22.4
        for i in range(3):
            width=6.442-i*1.347
            floor=h if i==0 else 1.327
            top=h+i*1.327
            _block(g,(x,top-floor*.5,z-2.6),(width,floor,5.),'293e72',90)
            _block(g,(x,top,z-.036),(width,.085,.137),'68beeb',95)
        for side in (-1,1):
            xx=x+side*2.982
            _block(g,(xx,h*.5,z),(.163,h,.164),'648eb7')
            if sign<0:
                for m in range(4):
                    a=5.2+4.864*m
                    _bar(g,(xx,a,z+.083),(x-side*2.982,a+4.864,z+.083),
                         .123,'59cce7',95)
            else:
                _block(g,(xx,h+1.586,z-.68),(.183,4.634,.191),'5583db',95)
                _block(g,(xx,h+3.913,z-.68),(.174,.211,.174),'ff4444',99)


def _sign(g,x,y,z,label,size,case,ink):
    width=1.443*size
    height=(len(label)*1.076+.583)*size
    _block(g,(x,y,z-.151),(width+.135,height+.138,.347),'14213e')
    _block(g,(x,y,z+.059),(width,height,.141),case,93)
    _word(g,x,y,z+.193,label,size,ink,True)
    for j in (-1,1):
        _block(g,(x,y+j*(height*.5-.17),z+.167),(width*.733,.045,.065),ink,94)


def _shop(g,x,w,h,z,side,index):
    case,window,ink=[
        ('d31053','ffac63','ffd6dc'),('008fe7','49c9ff','96fcff'),
        ('8021db','ff7c6c','ffc7fa'),('f63a16','ffd283','fff29a'),
        ('025caa','6ef9ea','73fff2'),('d7286f','ffb174','ffe5b1')
    ][(index*2+(side>0))%6]
    frame='1a223e'
    facade=('33396f','273151','322552','263869')[(index+(side>0))%4]
    _block(g,(x,.5*h+1.985,z-3.83),(w,h-3.97,7.66),facade,90)
    _block(g,(x,1.95,z-3.984),(w,3.9,7.664),frame)
    _block(g,(x,1.292,z+.043),(w-.413,2.522,.324),window,91)
    # A lit fascia, inset door, brass mullions and projecting light-boxes.
    _block(g,(x,3.367,z+.147),(w+.046,1.231,.433),case,93)
    _block(g,(x,2.575,z+.468),(w+.15,.219,1.297),frame)
    _block(g,(x,2.59,z+1.121),(w+.111,.089,.052),window,94)
    _block(g,(x,4.033,z+.169),(w+.2,.166,.599),frame)
    _block(g,(x,4.122,z+.478),(w,.031,.051),case,94)
    label=('カフェ','ラーメン','ネオン','LIVE','24H','BAR')[(index+(side>0)*2)%6]
    _word(g,x,3.37,z+.425,label,.755,ink)
    for j in (-1,1):
        _block(g,(x+j*(w*.5-.113),1.289,z+.144),(.194,2.578,.396),frame)
        _block(g,(x+j*w*.137,1.221,z+.229),(.096,2.411,.094),frame)
        _block(g,(x+j*.147,1.097,z+.289),(.043,.526,.049),'b8d4df')
        _block(g,(x+j*(w*.5-.137),h*.5+2.164,z+.079),(.178,h-4.31,.245),frame)
    for j in range(int((h-4.36)/1.77)):
        _block(g,(x,5.932+1.768*j,z+.123),(w,.119,.246),'283458')
    _block(g,(x,h+.071,z-3.565),(w+.177,.159,7.63),frame)
    _block(g,(x,h+.187,z+.183),(w,.085,.092),case,95)
    _block(g,(x+.432,h+.66,z-2.176),(w*.467,1.173,2.857),'202948')
    if index%3==0:
        _block(g,(x+.773,h+1.87,z-1.421),(.092,3.425,.092),'313958')
        _block(g,(x+.773,h+3.622,z-1.421),(.136,.173,.136),'ff312c',99)
    if index<5:
        sx=x-side*(w*.5-.867)
        vertical=(('新宿','月光'),('ホテル','ラーメン'),('BAR','ネオン'),
                  ('星空','新宿'),('カフェ','ホテル'))[index][side>0]
        size=1.245 if index==0 else .916
        _sign(g,sx,5.815 if index==0 else 6.342,z+1.051,vertical,size,case,ink)
        for yy in (4.76,6.73):
            _block(g,(sx,yy,z+.438),(.165,.112,.933),frame)
        if index%2==0:
            bx=x+.881*side
            _block(g,(bx,6.224,z+.137),(w*.579,3.351,.287),frame)
            _block(g,(bx,6.224,z+.314),(w*.551,3.117,.112),case,96)
            _block(g,(bx,4.579,z+.333),(w*.556,.086,.153),window,95)
        else:
            for m in range(3):
                bx=x+side*.934
                _block(g,(bx,5.127+m*1.126,z+.227),(w*.543,.927,.392),case,93)
                _word(g,bx,5.127+m*1.126,z+.511,('BAR','24H','LIVE')[m],.537,ink)
    # Edge appliances and roofline strips remain readable on oblique cameras.
    if index in (0,1,3):
        edge=x-side*w*.5
        for m in range(5):
            _block(g,(edge-side*.077,6.428,z-.533-1.371*m),
                   (.134,4.159,.084),case if m%2 else window,95)
    if index<4:
        # Individual shop fit-outs. Paper lanterns and split cotton curtains
        # on the warm side, aluminium display shelving on the cool side.
        if (side<0) != (index%2==1):
            for j in range(7):
                xx=x+(j-3)*w*.119
                yy=2.141-.067*cos(j*1.81)
                if index==0:
                    _block(g,(xx,yy+.23,z+.794),(.031,.357,.032),frame)
                    g.geom('bead',s.V(xx,yy,z+.794),s.V(.143,.231,.143),'ff5026',99)
                    for dy in (-.207,.207):
                        _block(g,(xx,yy+dy,z+.794),(.172,.043,.172),frame)
                else:
                    _block(g,(xx,yy+.053,z+.869),(w*.113,.49,.049),'aa2029')
                    _block(g,(xx,yy-.127,z+.902),(w*.101,.041,.043),'ffba89',95)
            for edge in (-1,1):
                for j in range(5):
                    xx=x+edge*(w*.46-.199*j)
                    _block(g,(xx,1.141,z+.336),(.061,1.953,.113),'5a3141')
        else:
            for edge in (-1,1):
                xx=x+edge*w*.31
                for j in range(3):
                    yy=.609+.516*j
                    _block(g,(xx,yy,z+.394),(w*.287,.077,.271),'7387b4')
                    _block(g,(xx,yy-.043,z+.528),(w*.273,.036,.033),'64c8ff',94)
                    for i in range(5):
                        height=.126+.174*cos(i*2.419+j)**2
                        _block(g,(xx+(i-2)*w*.051,yy+.045+height*.5,z+.414),
                               (w*.038,height,.157),('ef6479','fde785','378ede','8e5ce7')[(i+j)%4],95)
            _block(g,(x,2.224,z+.421),(w*.28,.18,.084),'498fc9',95)


def _kerb(g):
    frame='1a243c'
    for side in (-1,1):
        _block(g,(side*27.2,.086,-8.602),(47.8,.172,3.73),'485679')
        for i in range(13):
            x=side*(4.863+3.04*i)
            _block(g,(x,.153,-6.741),(2.938,.258,.156),'59647d')
            _block(g,(x,.201,-6.654),(.431,.069,.036),'edd89c',95)
            if i%4 in (0,3):
                continue
            for p in (-1,1):
                _block(g,(x+p*1.309,.574,-6.97),(.062,.884,.074),'6481a1')
            for y in (.706,.967):
                _block(g,(x,y,-6.97),(2.682,.064,.066),'536585')
        for j in range(4):
            x=side*(8.552+9.42*j)
            _block(g,(x,2.539,-7.264),(.126,4.938,.152),frame)
            _block(g,(x,.421,-7.264),(.218,.581,.246),'354262')
            _bar(g,(x,4.383,-7.264),(x-.62*side,4.91,-7.264),.083,frame)
            _block(g,(x-.571*side,4.957,-7.264),(1.399,.124,.192),frame)
            _block(g,(x-.938*side,4.843,-7.264),(.803,.172,.319),'ffe5ad',99)
            _block(g,(x-.261*side,3.467,-7.218),(.516,1.361,.088),'f83954' if side<0 else '1688de',93)
            _word(g,x-.261*side,3.461,-7.129,'24',.33,'d4fffc',True)
            # Short bollards and the small glowing window of a vending case.
            for offset in (-.548,.548):
                _block(g,(x+offset,.461,-7.529),(.102,.621,.107),'4e627e')
                _block(g,(x+offset,.694,-7.524),(.116,.105,.116),'ffba4a',95)
            if j<2:
                vx=x+1.924*side
                _block(g,(vx,1.067,-8.191),(1.185,1.818,.72),'be1f4b' if side<0 else '176bc5',92)
                _block(g,(vx,1.467,-7.801),(1.017,.788,.084),'86cafe',95)
                for row in range(3):
                    for i in range(6):
                        _block(g,(vx-.416+.163*i,1.212+.241*row,-7.742),
                               (.084,.172,.044),('dd4a38','e3d089','0761b9')[(i+row)%3],95)
                _block(g,(vx,.604,-7.807),(.699,.208,.045),'0d0c26')
    # Two traffic signal heads and blue directional street plates.
    for side in (-1,1):
        x=3.504*side
        _block(g,(x,2.11,-7.536),(.116,4.138,.122),'434f6e')
        _block(g,(x-.692*side,4.079,-7.56),(1.48,.087,.119),frame)
        _block(g,(x-1.317*side,4.061,-7.414),(1.19,.474,.27),frame)
        for i in range(3):
            c=('31f2b3','ffa237','ff3038')[i] if i==(2 if side<0 else 0) else '182035'
            g.geom('bead',s.V(x-1.317*side+.363*(i-1),4.055,-7.239),
                   s.V(.132,.132,.069),c,99 if c!='182035' else 92)
        _block(g,(x+.276*side,2.653,-7.459),(.528,.636,.177),frame)
        _block(g,(x+.276*side,2.747,-7.345),(.191,.203,.085),'e92748',99)
        _block(g,(x+.951*side,3.748,-7.485),(1.742,.587,.081),'1759bf',98)
    for lane in range(3):
        for j in range(-2,2):
            x=12.16*j+3.629
            z=-8.14-.117*lane
            if lane==0:
                _block(g,(x,4.381,z),(.131,8.762,.137),'2e3757')
                _block(g,(x,8.386,z),(.077,.106,1.117),'41557f')
            for i in range(11):
                def point(q):
                    return (x+12.16*q,8.11+.235*lane-3.12*q*(1-q)+.21*sin(j+q),z)
                _bar(g,point(i/11),point((i+1)/11),.022,'252a47',97)


def build(g):
    """Append the distant skyline, a receding lane and two rows of shops."""
    _skyline(g)
    for side in (-1,1):
        x=3.776
        for i,w in enumerate((6.912,5.264,7.089,5.943,5.171,7.736,6.597,7.613)):
            h=(9.622,14.83,10.74,12.317,8.61,13.457,12.34,15.93)[i]
            z=-9.59-(.67,.294,1.441,.197,1.031,.368,.172,1.161)[i]
            _shop(g,(x+w*.5)*side,w-.094,h+(1.728 if side<0 else 0),z,side,i)
            x+=w
        for j in range(6):
            z=-11.924-j*2.974
            x=3.243*side
            _block(g,(x,3.096,z),(1.248,6.21,2.763),'241749',90)
            _block(g,(x,1.217,z+.21),(1.314,2.434,2.409),'eb957e' if j%2 else '2486d3',91)
            case=('f3295b','0f93f8','fc750f')[(j+(side>0))%3]
            _block(g,(x-side*.719,3.27,z),(.134,.451,2.589),case,95)
            _block(g,(x-side*.541,4.831,z+1.326),(.482,1.835,.165),case,93)
            _word(g,x-side*.541,4.831,z+1.431,('24H','BAR','カフェ')[j%3],.366,'ffce96',True)
    # A distant row of red lamps suspended over the alley.
    for i in range(3):
        z=-18.42-i*4.322
        _block(g,(0,3.748,z),(5.425,.061,.052),'485579')
        for j in range(8):
            x=(j-3.5)*.649
            _block(g,(x,3.536,z),(.129,.428,.146),'ff6737',99)
    _block(g,(0,1.618,-26.37),(5.48,3.236,1.6),'39263b')
    _block(g,(0,1.173,-25.534),(4.804,2.273,.111),'fc8e4a',91)
    _block(g,(0,2.854,-25.427),(5.461,1.005,.227),'f82d31',93)
    _word(g,0,2.854,-25.193,'新宿',.787,'ffd192')
    _kerb(g)
