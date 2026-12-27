"""Verify the 3D action, real geometry shader and final frames separately."""
import json, subprocess, argparse
from pathlib import Path
import imageio_ffmpeg
import numpy as np
from PIL import Image
import eventide as n
from pace import to40, to51, MARKS

QA=Path('qa')
CODA=2322   # coda.py takes over the final 78 frames from the street renderer.
SPLIT_VIEW=2309

def scene_audit():
    n.install()
    city=n.s.grove()
    # Every output frame selects a distinct point on the animation clock.
    samples=np.array([to51(k/60.) for k in range(2401)])
    assert np.allclose([to40(t) for t in samples],np.arange(2401)/60.)
    assert np.min(np.diff(samples))>=1/60.-1.e-9
    assert max(abs(to51(y/60.)*60-x) for x,y in MARKS)<1.e-6
    assert np.allclose(samples[:91],np.arange(91)/60.)
    assert np.allclose(samples[2127:],np.arange(2787,3061)/60.)
    times=set(range(0,CODA,15))|{k for k,*_ in n.CUTS if k<CODA}
    times.update(round(to40(t)*60) for t in (7.42,10.33,13.33,14.64,16.08,17.65,18.34,20.49,23.22,25.53,26.74,27.55,28.58,29.55,30.61,31.31,32.41,34.09,35.65,36.92,37.73,38.85))
    times.update(range(2248,CODA))
    assert len(city.parts['block'])>500
    max_grid=max_rings=max_particles=0
    gap=[]
    for frame in sorted(times):
        g,eye,at,lens,roll,foc,ap=n.scene(to51(frame/60)+n.HEAD)
        assert np.isfinite([*eye,*at,lens,roll,foc,ap,*g.star]).all()
        assert 20<lens<65 and np.linalg.norm(eye-at)>1.
        max_particles=max(max_particles,len(g.sparks))
        assert np.isfinite(g.sparks).all() and len(g.sparks)<=7500
        for name,group in g.parts.items():
            assert np.isfinite(group).all(),(name,frame)
            if name=='halo':
                max_rings=max(max_rings,len(group))
                assert len(group)<=128
            else:
                max_grid=max(max_grid,len(group))
                assert len(group)<=3600
        # The two seal inserts each show just the caster.
        ts=to51(frame/60)+n.HEAD
        if 12.1666666666<=ts<13.12:
            assert [p[15] for p in g.parts['jelly']]==[41 if ts<12.666666667 else 40],(frame,ts)
            continue
        top=next(p for p in g.parts['jelly'] if p[15]==41)
        base=[p for p in g.parts['jelly'] if p[15]==42]
        assert (len(base)==1)==(frame>=2249)
        if base:
            delta=np.subtract(base[0][9:12],top[9:12])
            assert sum(p[15]==105 for p in g.parts['orb'])==2
            gap.append([frame,round(float(delta[0]),4),round(float(delta[1]),4)])
    assert [k for k,_,_ in gap]==list(range(2249,CODA))
    # In the street shot the lower half travels down and to the right.
    _,dx,dy=gap[SPLIT_VIEW-2249]
    assert dx>1.4 and dy<-.6,(SPLIT_VIEW,dx,dy)
    assert gap[-1][1]>1.95 and gap[-1][2]<-.5,gap[-1]
    # These samples use the same perspective and world coordinates as the film.
    def pose(t):return n.scene(t)[0]
    # The wheel latches before the second strike. The second orb lands at the
    # hand, the first on the chest. The vertical rise of Blue is unassisted
    # for the general. The blast centre is within two metres of the caster.
    assert n.a.charge(16.66)==0 and n.a.charge(18.8)==1
    assert abs(n.wheel(29.5)-np.pi/4)<.001 and abs(n.wheel(27.55))<.001
    for when,target,offset in [(30.55,'face',-.59),(32.55,'hand',0.)]:
        g=pose(when)
        focus=g.guardian[target]+n.UP*offset
        assert min(np.linalg.norm(focus-m[9:12]) for m in g.parts['orb'] if m[15]==106)<.01
    assert max_grid+len(city.parts['block'])>2300
    assert n.arm_scale(4.64,0)==0 and n.arm_scale(6.81,0)==1
    assert n.arm_scale(34,1)==0 and n.arm_scale(36.51,1)==1
    assert pose(13.12).open_r==pose(13.12).shell_r==0
    assert 0<pose(13.13).shell_r<pose(13.13).open_r
    for t in (13.746,14.62,16.781,17.833,22.48,22.98,23.24):
        g=pose(t)
        assert g.open_r>g.shell_r>max(np.linalg.norm(p-g.boundary)+.93 for p in (g.flame,g.ice)),t
    first,last=pose(41.32),pose(41.85)
    assert last.ice[1]-first.ice[1]>2 and last.guardian['wheel'][1]-first.guardian['wheel'][1]<.6
    for t in (36.,39.31,40.973,42.614,44.47,45.51):
        p,h,bs,rs=pose(t).poles
        assert np.allclose(p,n.ANCHOR) and bs>rs
    assert np.linalg.norm(n.needle(44.749)-n.ANCHOR)<.001
    assert np.linalg.norm(n.small_red(45.934)-n.ANCHOR)<.001
    g=pose(47.835)
    assert np.linalg.norm(g.ice-g.star)<2.25
    assert 'guardian' not in vars(pose(48.4))
    viewer=n.s.Render(640)
    samples=[]
    strip=Image.new('RGB',(1152,648))
    for i,t in enumerate((0.13,.53,1.47,4.42,7.52,10.2,11.36,13.29,14.673,16.138,17.62,18.38,20.29,23.31,25.578,26.748,27.55,28.614,29.58,31.536,32.428,37.67,41.54,43.51,45.18,49.52)):
        seconds=round(to40(t)*60)/60.
        assert seconds*60<CODA
        out,count=viewer.frame(seconds,measure=True)
        control,_=viewer.frame(seconds,False)
        a=np.frombuffer(out,'u1').reshape(360,640,3)[::-1]
        b=np.frombuffer(control,'u1').reshape(360,640,3)[::-1]
        d=np.abs(a.astype('i2')-b)
        pixels=int((d.max(axis=2)>7).sum())
        assert count>0 and count%2==0 and pixels>5,(t,count,pixels)
        samples.append(dict(seconds=seconds,triangles=int(count),changed=pixels))
        if t in (11.36,27.55,45.18):
            y=(11.36,27.55,45.18).index(t)
            for j,arr in enumerate([b,a,np.minimum(d*2,255).astype('u1')]):
                strip.paste(Image.fromarray(arr).resize((384,216)),(384*j,216*y))
    assert len(samples)==26
    strip.save(QA/'geometry.jpg',quality=94)
    result=dict(city_blocks=len(city.parts['block']),sampled_poses=len(times),peak_particles=max_particles,
                peak_halos=max_rings,largest_group=max_grid,split_offsets=gap,geometry_shader=samples,passed=True)
    (QA/'motion.json').write_text(json.dumps(result,indent=2)+'\n')
    print('Scene OK',len(times),'poses,',len(samples),'on/off pairs, split at 2249.',gap[-1])

def split_metrics(frame):
    """Measure the two cyan halves across their diagonal gap at 224 x 126."""
    r,g,b=frame.astype('i2').transpose(2,0,1)
    y,x=np.where((b>175)&(b>r+36)&(g>93))
    # Exclude the distant skyline and road reflections. The halves overlap
    # horizontally, so count blue pixels in a band normal to their separation.
    keep=(y>=28)&(y<98)&(x>=17)&(x<198)
    y,x=y[keep],x[keep]
    axis=x+2*y
    top,base=axis<240,axis>=264
    areas=[int(m.sum()) for m in (top,base)]
    gap=int((~top&~base).sum())
    assert min(areas)>1200 and gap<65,(SPLIT_VIEW,areas,gap)
    dx=float(x[base].mean()-x[top].mean())
    dy=float(y[base].mean()-y[top].mean())
    assert dx>53 and dy>25,(SPLIT_VIEW,dx,dy)
    return dict(frame=SPLIT_VIEW,blue_pixels=areas,gap_pixels=gap,
                center_delta=[dx,dy],columns=[len(np.unique(x[m])) for m in (top,base)])

def coda_metrics(frames):
    """Check Blue's colour, contrast and motion throughout the close-up."""
    assert len(frames)==2400-CODA
    # Require a visible area of blue in every frame. Ignore dark rubble,
    # near-neutral glints and minor colour fringes from YUV compression.
    r,g,b=frames.astype('i2').transpose(3,0,1,2)
    blue=((b>110)&(b>r+40)&(b>g+12)).mean(axis=(1,2))
    light=frames.mean(axis=3,dtype=np.float32)
    dark,bright=np.percentile(light,[5,95],axis=(1,2))
    contrast=bright-dark
    assert blue.min()>.05,(CODA+int(blue.argmin()),blue.min())
    assert contrast.min()>55.,(CODA+int(contrast.argmin()),contrast.min())
    # Inspect consecutive frames and every sliding 0.20 s interval. An encoded
    # hold can carry slight compression noise even when its subject is frozen.
    step=np.abs(np.diff(light,axis=0)).mean(axis=(1,2))
    travel=np.abs(light[12:]-light[:-12]).mean(axis=(1,2))
    assert step.min()>0.,(CODA+1+int(step.argmin()),step.min())
    assert travel.min()>.35,(CODA+int(travel.argmin()),travel.min())
    return dict(first=CODA,last=CODA+len(frames)-1,frames=len(frames),
                min_blue_fraction=float(blue.min()),min_p95_p05=float(contrast.min()),
                min_frame_delta=float(step.min()),min_12_frame_delta=float(travel.min()))

def film_audit():
    def decode(filters):
        return subprocess.check_output([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-nostdin','-xerror','-i','SlimeDuel.mp4',
            '-an','-vf',filters,'-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','-'])
    low=np.frombuffer(decode('scale=224:126:flags=area'),'u1').reshape(2400,126,224,3)
    deltas=np.array([0.]+[float(np.abs(a.astype('i2')-b).mean()) for a,b in zip(low[1:],low[:-1])])
    assert np.isfinite(deltas).all() and min(deltas[1:])>0
    cuts={int(k):round(float(deltas[k]),3) for k,*_ in n.CUTS}
    # The brief impact inserts and final slash are deliberately abrupt.
    assert 0<deltas[2249] and np.mean(deltas[2263:CODA])>.31
    split=split_metrics(low[SPLIT_VIEW])
    coda=coda_metrics(low[CODA:])
    times=[round(to40(k/60.)*60) for k in (3,38,104,261,647,832,1038,1554,1734,1864,1922,2118,2327,2490,2599,2710)]
    ending=[2153,2204,2238,2251,2290,SPLIT_VIEW,CODA,2399]
    cards=sorted(set(times+ending))
    selector='+'.join(r'eq(n\,%d)'%k for k in cards)
    pictures=np.frombuffer(decode('select='+selector+',scale=448:252:flags=lanczos'),'u1').reshape(len(cards),252,448,3)
    for indices,name in ((times,'showcase.jpg'),(ending,'last.jpg')):
        strip=pictures[[cards.index(k) for k in indices]].reshape(-1,4,252,448,3)
        board=strip.transpose(0,2,1,3,4).reshape(-1,1792,3)
        Image.fromarray(board).save(QA/name,quality=94)
    report=dict(bridges=cuts,showcase=times,ending=ending,tail_frame=2399,mean_frame_delta=float(deltas[1:].mean()),
        last_blue_columns=split['columns'],split=split,coda=coda,passed=True)
    (QA/'cuts.json').write_text(json.dumps(report,indent=2)+'\n')
    print('Decoded frames OK,',len(cuts),'bridges, strongest at',max(cuts,key=cuts.get),max(cuts.values()))
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--scene',action='store_true')
    parser.add_argument('--film',action='store_true')
    args=parser.parse_args()
    if not args.film or args.scene:scene_audit()
    if not args.scene or args.film:film_audit()
