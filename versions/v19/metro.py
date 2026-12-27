"""Indexed cuboid mesh and shared material shader."""
import numpy as np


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
