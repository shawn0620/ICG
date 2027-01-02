"""Thick smoke and rock dust drawn as one volume.

Every puff is splatted into a single block of voxels, so neighbouring puffs merge into one mass with no seams between
them. The picture is then ray marched through that block: billow noise eats into the edges, the smoke shadows itself
toward the sun, and it stops at whatever solid thing is in front of it."""
import os

import numpy as np

import world

CELLS = 150          # voxels along the longest side of the box
FRONT = None         # small buffer noting how dense the smoke is and how far off, so cloud behind it stays behind

VS = """#version 330
out vec2 uv;
void main(){uv=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(uv*2.-1.,0,1);}"""

FS = """#version 330
in vec2 uv;out vec4 o;
uniform sampler3D dens,billow,hotv;uniform float fire;
float hot=0.;uniform sampler2D zt;uniform mat4 inv;
uniform vec3 eye,lo,ext,sun,off;uniform float a,dark,thick,grain;uniform vec4 wash,lamp;
uniform int mark;
vec3 tint=vec3(0);
float D(vec3 p,bool fine){
 vec3 w=(p+off)*grain;
 vec3 warp=vec3(texture(billow,w*.071+vec3(0,-a*.03,0)).r,texture(billow,w*.083+.37).r,texture(billow,w*.077+.71).r)-.5;
 vec3 q=(p+warp*1.25/grain-lo)/ext;
 if(any(lessThan(q,vec3(0)))||any(greaterThan(q,vec3(1))))return 0.;
 vec4 v=texture(dens,q);float base=v.a;tint=v.rgb*2.;if(base<.004)return 0.;
 if(fire>0.)hot=texture(hotv,q).r;
 vec2 big=texture(billow,w*.19+vec3(a*.02,-a*.07,0)).rg;
 float n=big.r*.62+texture(billow,w*.47+vec3(0,-a*.13,0)).r*.38;
 float d=base*(fire>0.?1.85:1.45)-(1.-n)*(fire>0.?1.12:1.30);                   // dust is torn full of holes
 if(fine&&d>-.1){vec2 s=texture(billow,w*1.25+warp*.6+vec3(0,-a*.3,0)).rg;d-=(1.-(s.r*.6+s.g*.4))*(fire>0.?.22:.36)*(1.-smoothstep(.55,1.,d));
  vec2 s2=texture(billow,w*3.1+warp*1.5+vec3(a*.2,-a*.5,0)).rg;d-=(.55-(s2.r*.55+s2.g*.45))*(fire>0.?.05:.22)*(1.-smoothstep(.4,.9,d));}
 float airy=fire>0.?0.:smoothstep(.62,.74,dot(tint,vec3(.333)));      // vanishing smoke is thin vapour, not packed dust
 float cold=fire>0.?1.-smoothstep(.06,.40,hot):0.;                     // once it has burnt out a blast turns to torn,
 d-=cold*(.62-n)*.85;                                                  // see-through wisps, not a bunch of hard balls
 return clamp(d*mix(mix(4.2,1.7,airy),1.3,cold),0.,1.);
}
float hg(float c,float g){return (1.-g*g)/pow(1.+g*g-2.*g*c,1.5);}
void main(){
 vec4 far_=inv*vec4(uv*2.-1.,1,1);vec3 rd=normalize(far_.xyz/far_.w-eye);
 vec3 t0=(lo-eye)/rd,t1=(lo+ext-eye)/rd,mn=min(t0,t1),mx=max(t0,t1);
 float tn=max(max(mn.x,mn.y),max(mn.z,0.)),tf=min(mx.x,min(mx.y,mx.z));
 float z=texture(zt,uv).r;
 if(z<1.){vec4 s=inv*vec4(uv*2.-1.,z*2.-1.,1);tf=min(tf,length(s.xyz/s.w-eye));}
 if(tf<=tn)discard;
 float dt=max((tf-tn)/120.,.07);
 float jit=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));
 float cosv=dot(rd,sun),phase=mix(hg(cosv,.55),hg(cosv,-.2),.45);
 vec3 sunc=vec3(1.55,1.02,.72)*mix(1.,.9,dark);
 vec3 sum=vec3(0);float T=1.;
 for(float t=tn+dt*jit;t<tf;t+=dt){
  vec3 p=eye+rd*t;
  float d=D(p,true);if(d<.004)continue;
  if(mark==1){float al=1.-exp(-d*thick*grain*dt);sum.r+=T*al*t;T*=1.-al;if(T<.02){T=0.;break;}continue;}
  vec3 albedo=tint;vec3 emit=vec3(0);
  if(fire>0.){                                   // burning gas: hot veins between cooler, sooty rolls
   vec3 w=(p+off)*grain;
   vec3 wq=w+(vec3(texture(billow,w*.21+.19).r,texture(billow,w*.23+.53).r,texture(billow,w*.22+.87).r)-.5)*1.4;
   float n1=texture(billow,wq*vec3(.30,.20,.30)+vec3(0,-a*.7,0)).r,n2=texture(billow,wq*vec3(.80,.52,.80)+vec3(a*.3,-a*1.4,.0)).r;
   float n3=texture(billow,wq*vec3(1.9,1.2,1.9)+vec3(-a*1.2,-a*2.0,a*.4)).r;
   float roll=smoothstep(.42,.66,n1*.64+n2*.28+n3*.08);                 // big incandescent rolls with soot folding in between
   float temp=hot*(.02+2.45*roll*(.78+.44*n3))+max(hot-.80,0.)*.8;      // cold folds turn to black soot between the flames
   vec3 flame=tint*tint*.9+tint*.18;
   emit=flame*vec3(.62,.24,.22)*smoothstep(.08,.40,temp);               // deep red at the cooling edge of each roll
   emit=mix(emit,flame*1.55,smoothstep(.36,.72,temp));
   emit=mix(emit,tint*2.3+vec3(.60,.36,.08),smoothstep(.72,1.08,temp));
   emit=mix(emit,vec3(3.8,3.0,1.6),smoothstep(1.08,1.55,temp));
   albedo=mix(vec3(.030,.022,.028),vec3(.17,.12,.12),n2)+tint*.02;
  }
  float od=0.,s=.16,h=.12;
  for(int i=0;i<5;i++){od+=D(p+sun*h/grain,i<2)*s;h+=s*1.35;s*=1.75;}
  float lit=.72*exp(-od*thick*.75)+.34*exp(-od*thick*.14);                   // direct light plus light scattered round inside
  float crest=clamp((d-D(p+sun*.22/grain,true))*1.5+.45,0.,1.);                    // each small billow gets its own bright side
  lit*=fire>0.?.88+.30*crest:.45+1.25*crest;
  float powder=1.-.45*exp(-d*3.5);
  float up=D(p+vec3(0,.7/grain,0),false);
  float roof=clamp((d-D(p+vec3(0,.2/grain,0),true))*1.4+.4,0.,1.);                 // tops of the billows catch the sky
  vec3 sky=mix(vec3(.46,.27,.23),vec3(.30,.33,.50),clamp((p.y-lo.y)/ext.y*1.4-.2,0.,1.))*(1.-.6*up)*(.35+1.35*roof);
  vec3 key_=sunc;
  if(fire<=0.&&wash.a>0.){                       // inside a technique's sky the sunset is gone: cool light, a touch of its colour
   vec3 key=mix(vec3(.82,.90,1.10),wash.rgb*.8+.55,.30);
   key_=mix(sunc,key,wash.a);
   sky=mix(sky,(wash.rgb*.16+vec3(.12,.14,.21))*(1.-.6*up)*(.35+1.35*roof),wash.a);
  }
  vec3 col=albedo*(key_*lit*powder*(.55+.45*phase)+sky);
  float pale=smoothstep(.80,.92,dot(tint,vec3(.333)));                       // white vapour scatters light many times over
  col+=albedo*pale*(.16+.62*roof*(1.-.5*up));
  if(lamp.w>0.){                               // a cold light close by catches the billows that face it
   vec3 to=lamp.xyz-p;float L=max(length(to),.1);
   float face=clamp((d-D(p+to/L*.55/grain,false))*.85+.50,0.,1.)*exp(-D(p+to*min(L,1.6)*.6,false)*.9);   // soft: broad sides, not speckle
   col+=vec3(.30,.56,1.00)*lamp.w*face*(3.0/(1.6+L*L*.24));}
  if(fire<=0.&&wash.a>0.){                       // at night the dust still has to roll: broad dark folds between the lit heaps
   vec3 w=(p+off)*grain;
   float fold=texture(billow,w*.15+vec3(0,-a*.12,0)).r*.75+texture(billow,w*.40+vec3(a*.05,-a*.22,0)).r*.25;
   float heap=clamp((p.y-lo.y)/ext.y*1.3-.1,0.,1.);                  // heavy and dim underneath, catching the moon on top
   col*=mix(1.,(.46+.58*smoothstep(.40,.62,fold))*(.56+.48*heap),wash.a);
  }
  float al=1.-exp(-d*thick*grain*dt);
  sum+=T*al*(col+emit*.62)+T*emit*dt*(fire>0.?.27:.16);T*=1.-al;if(T<.02){T=0.;break;}
 }
 float alpha=1.-T;if(alpha<.004&&dot(sum,sum)<1e-5)discard;
 o=vec4(sum,alpha);
}"""


# the march starts at a per-pixel offset made to be averaged over any 3x3 block of pixels: left unfiltered it shows
# as a fine weave over the smoke. The layer holds light in rgb and how much still shows through in alpha.
BLUR_FS = """#version 330
in vec2 uv;out vec4 o;uniform sampler2D layer;
void main(){ivec2 p=ivec2(gl_FragCoord.xy),top=textureSize(layer,0)-1;vec4 s=vec4(0);
 for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++)s+=texelFetch(layer,clamp(p+ivec2(i,j),ivec2(0),top),0);
 s/=9.;if(s.a>.9995&&dot(s.rgb,s.rgb)<1e-7)discard;
 o=vec4(s.rgb,1.-s.a);}"""


class VolumeSmoke:
    def __init__(self, gl, ctx):
        self.gl, self.ctx = gl, ctx
        self.prog = ctx.program(vertex_shader=VS, fragment_shader=FS)
        self.vao = ctx.vertex_array(self.prog, [])
        self.blur = ctx.program(vertex_shader=VS, fragment_shader=BLUR_FS)
        self.blurv = ctx.vertex_array(self.blur, [])
        self.layert = self.layerf = None
        self.billow = ctx.texture3d((64, 64, 64), 2, world.billow_noise(64, 5))
        self.wash = (0., 0., 0., 0.)                 # colour and strength of the technique sky, set every frame
        self.depth = self.copy = self.dens = self.hotv = None

    def _voxels(self, centres, radii, amounts, colours, heats=None, squash=None):
        """Soft union of all the balls on a grid that just holds them: colour in rgb, fill in alpha."""
        margin = min(.8, float(radii.max()) * .8 + .1)
        lo = (centres - radii[:, None]).min(0) - margin
        hi = (centres + radii[:, None]).max(0) + margin
        cell = float((hi - lo).max()) / CELLS
        n = np.ceil((hi - lo) / cell).astype(int) + 1
        clear = np.ones((n[2], n[1], n[0]), 'f4')                                 # how much of each voxel is still empty
        paint = np.zeros((n[2], n[1], n[0], 3), 'f4'); weight = np.zeros_like(clear)
        axes = [lo[k] + (np.arange(n[k], dtype='f4') + .5) * cell for k in range(3)]
        warm = None if heats is None else np.zeros_like(clear)
        for index, (c, r, m, rgb) in enumerate(zip(centres, radii, amounts, colours)):
            i0 = np.maximum(((c - r - lo) / cell).astype(int), 0)
            i1 = np.minimum(((c + r - lo) / cell).astype(int) + 2, n)
            tall = (1., 1. if squash is None else float(squash[index]), 1.)         # flattened balls for dust that hugs the ground
            x, y, z = (((axes[k][i0[k]:i1[k]] - c[k]) / (r * tall[k])) ** 2 for k in range(3))
            d = np.sqrt(z[:, None, None] + y[None, :, None] + x[None, None, :])
            w = np.clip((1.0 - d) / .6, 0, 1).astype('f4')
            box = (slice(i0[2], i1[2]), slice(i0[1], i1[1]), slice(i0[0], i1[0]))
            fill = float(m) * w * w * (3 - 2 * w)
            clear[box] *= 1 - fill
            paint[box] += fill[..., None] * rgb.astype('f4'); weight[box] += fill
            if warm is not None:
                warm[box] += fill * float(heats[index])
        mean = (colours * amounts[:, None]).sum(0) / max(float(amounts.sum()), 1e-6)
        rgb = np.where(weight[..., None] > 1e-4, paint / np.maximum(weight, 1e-4)[..., None], mean.astype('f4'))
        data = np.empty((n[2], n[1], n[0], 4), 'u1')
        data[..., :3] = np.clip(rgb * 127.5 + .5, 0, 255)
        data[..., 3] = (1 - clear) * 255 + .5
        heat = None
        if warm is not None:
            heat = (np.clip(np.where(weight > 1e-4, warm / np.maximum(weight, 1e-4), 0.), 0, 1) * 255 + .5).astype('u1').tobytes()
        return lo, n * cell, tuple(int(v) for v in n), data.tobytes(), heat

    @staticmethod
    def _clusters(centres, radii):
        """Balls that touch belong to one cloud; clouds far apart get a voxel block each, so detail is not wasted."""
        gap = np.linalg.norm(centres[:, None] - centres[None], axis=-1) - radii[:, None] - radii[None]
        near = gap < .6
        label = np.arange(len(radii))
        while True:
            new = np.where(near, label[None], len(radii)).min(1)
            if np.array_equal(new, label):
                return [np.nonzero(label == v)[0] for v in np.unique(label)]
            label = new

    def render(self, centres, radii, amounts, view, eye, off, sun, dark, a, target,
               colours=(.46, .36, .31), thick=2.9, heats=None, lamp=(0., 0., 0., 0.), squash=None):
        """centres are in scene coordinates; off turns them into world coordinates, where the noise lives.
        colours is one colour for everything, or one per ball."""
        if not len(centres) or 'smoke' in os.environ.get('DUEL_OFF', ''):
            return
        gl = self.ctx
        centres = np.asarray(centres, 'f8'); radii = np.asarray(radii, 'f8'); amounts = np.asarray(amounts, 'f8')
        colours = np.broadcast_to(np.asarray(colours, 'f8'), (len(radii), 3))
        if self.depth is None or self.depth.size != target.size:
            self.depth = gl.depth_texture(target.size); self.depth.compare_func = ''
            self.copy = gl.framebuffer([gl.texture(target.size, 4, dtype='f2')], self.depth)
        gl.copy_framebuffer(self.copy, target)                          # solid things in front hide the smoke
        if self.layert is None or self.layert.size != target.size:
            self.layert = gl.texture(target.size, 4, dtype='f2'); self.layerf = gl.framebuffer([self.layert])
        self.layerf.use(); self.layerf.clear(0., 0., 0., 1.)            # the puffs are gathered here first
        p = self.prog
        p['inv'].write(np.linalg.inv(view).T.astype('f4').tobytes())
        if 'wash' in p:
            p['wash'] = tuple(float(x) for x in self.wash)
        if 'lamp' in p:
            p['lamp'] = tuple(float(x) for x in lamp)
        for name, value in (('eye', eye), ('sun', sun), ('off', off)):
            if name in p:
                p[name] = tuple(float(x) for x in value)
        for name, value in (('a', a), ('dark', dark), ('dens', 12), ('billow', 13), ('zt', 14),
                            ('hotv', 5), ('fire', 0.0 if heats is None else 1.0)):
            if name in p:
                p[name] = value if isinstance(value, int) else float(value)
        groups = self._clusters(centres, radii)
        groups.sort(key=lambda g: -np.linalg.norm(centres[g].mean(0) - np.asarray(eye, 'f8')))     # farthest first
        self.billow.use(13); self.depth.use(14)
        gl.disable(self.gl.DEPTH_TEST)
        for g in groups:
            lo, ext, size, data, heat = self._voxels(centres[g], radii[g], amounts[g], colours[g],
                                                     None if heats is None else np.asarray(heats)[g],
                                                     None if squash is None else np.asarray(squash)[g])
            if heat is not None:
                if self.hotv is not None:
                    self.hotv.release()
                self.hotv = gl.texture3d(size, 1, heat, alignment=1)
                self.hotv.repeat_x = self.hotv.repeat_y = self.hotv.repeat_z = False
                self.hotv.use(5)
            if self.dens is not None:
                self.dens.release()
            self.dens = gl.texture3d(size, 4, data, alignment=1)
            self.dens.repeat_x = self.dens.repeat_y = self.dens.repeat_z = False
            self.dens.use(12)
            grain = float(np.clip(1.05 / np.average(radii[g], weights=amounts[g] + 1e-6), .8, 1.7))  # small puffs, finer billows
            p['grain'] = grain * (1. if heats is None else .72); p['thick'] = float(thick); p['lo'] = tuple(float(x) for x in lo); p['ext'] = tuple(float(x) for x in ext)
            self.vao.render(self.gl.TRIANGLES, vertices=3)
            if FRONT is not None:                       # the same volume again, only its opacity and distance
                FRONT.use(); p['mark'] = 1
                gl.blend_func = self.gl.ONE, self.gl.ONE_MINUS_SRC_ALPHA    # here alpha has to add up to the opacity
                self.vao.render(self.gl.TRIANGLES, vertices=3)
                gl.blend_func = self.gl.ONE, self.gl.ONE_MINUS_SRC_ALPHA, self.gl.ZERO, self.gl.ONE_MINUS_SRC_ALPHA
                p['mark'] = 0; self.layerf.use()
        target.use(); self.layert.use(12); self.blur['layer'] = 12
        self.blurv.render(self.gl.TRIANGLES, vertices=3)
        gl.enable(self.gl.DEPTH_TEST)
