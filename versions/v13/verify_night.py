"""Verify the 3D action, real geometry shader and final frames separately."""
import json, subprocess, argparse
from pathlib import Path
import imageio_ffmpeg
import numpy as np
from PIL import Image
import axiom as n

QA=Path('qa')
def scene_audit():
    n.install()
    city=n.n.city()
    times=set(range(0,2700,20))|{k for k,*_ in n.CUTS}
    times.update(round(t*60) for t in (7.42,10.33,13.33,14.64,16.08,17.65,18.34,20.49,23.22,25.53,26.74,27.55,28.58,29.55,30.61,31.31,32.41,34.09,35.65,36.92,37.73,38.85))
    times.update((2548,2549,2593,2649,2699))
    assert len(city.parts['block'])>1000
    max_grid=max_rings=max_particles=0
    gap=[]
    for frame in sorted(times):
        g,eye,at,lens,roll,foc,ap=n.scene(frame/60)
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
        top=next(p for p in g.parts['jelly'] if p[15]==41)
        base=[p for p in g.parts['jelly'] if p[15]==42]
        assert (len(base)==1)==(frame>=2549)
        if base:
            delta=np.subtract(base[0][9:12],top[9:12])
            assert sum(p[15]==105 for p in g.parts['orb'])==2
            gap.append([frame,round(float(delta[0]),4),round(float(delta[1]),4)])
    assert gap[-1][1]>1.8 and max(abs(y) for _,x,y in gap)>.58
    # These samples use the same perspective and world coordinates as the film.
    def pose(t):return n.scene(t)[0]
    # The wheel latches before the second strike. The second orb lands at the
    # hand, the first on the chest. The vertical rise of Blue is unassisted
    # for the general. The blast centre is within two metres of the caster.
    assert n.charge(16.66)==0 and n.charge(18.8)==1
    assert abs(n.wheel(29.5)-np.pi/4)<.001 and abs(n.wheel(27.55))<.001
    for when,target,offset in [(27.55,'face',-.59),(29.55,'hand',0.)]:
        g=pose(when)
        focus=g.guardian[target]+n.UP*offset
        assert min(np.linalg.norm(focus-m[9:12]) for m in g.parts['orb'] if m[15]==106)<.01
    a,b=pose(31.03),pose(31.94)
    assert b.ice[1]-a.ice[1]>2. and abs(b.guardian['wheel'][1]-a.guardian['wheel'][1])<.5
    g=pose(38.835)
    assert np.linalg.norm(g.ice-g.star)<2.25
    assert 'guardian' not in vars(pose(39.4))
    viewer=n.s.Render(640)
    samples=[]
    strip=Image.new('RGB',(1152,648))
    for i,t in enumerate((1.45,2.82,4.42,7.52,10.2,11.36,13.29,14.673,16.138,17.62,18.38,20.29,23.31,25.578,26.748,27.55,28.614,29.58,31.536,32.428,34.44,36.55,38.62,39.18,42.57,44.21)):
        out,count=viewer.frame(t,measure=True)
        control,_=viewer.frame(t,False)
        a=np.frombuffer(out,'u1').reshape(360,640,3)[::-1]
        b=np.frombuffer(control,'u1').reshape(360,640,3)[::-1]
        d=np.abs(a.astype('i2')-b)
        pixels=int((d.max(axis=2)>7).sum())
        assert count>0 and count%2==0 and pixels>5,(t,count,pixels)
        samples.append(dict(seconds=t,triangles=int(count),changed=pixels))
        if t in (11.36,27.55,39.18):
            y=(11.36,27.55,39.18).index(t)
            for j,arr in enumerate([b,a,np.minimum(d*2,255).astype('u1')]):
                strip.paste(Image.fromarray(arr).resize((384,216)),(384*j,216*y))
    strip.save(QA/'geometry.jpg',quality=94)
    result=dict(city_blocks=len(city.parts['block']),sampled_poses=len(times),peak_particles=max_particles,
                peak_halos=max_rings,largest_group=max_grid,split_offsets=gap,geometry_shader=samples,passed=True)
    (QA/'motion.json').write_text(json.dumps(result,indent=2)+'\n')
    print('Scene OK',len(times),'poses,',len(samples),'on/off pairs, split at 2549.',gap[-1])

def film_audit():
    def decode(filters):
        return subprocess.check_output([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-nostdin','-xerror','-i','SlimeDuel.mp4',
            '-an','-vf',filters,'-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','-'])
    low=np.frombuffer(decode('scale=224:126:flags=area'),'u1').reshape(2700,126,224,3)
    deltas=np.array([0.]+[float(np.abs(a.astype('i2')-b).mean()) for a,b in zip(low[1:],low[:-1])])
    assert np.isfinite(deltas).all() and min(deltas[1:])>0
    cuts={int(k):round(float(deltas[k]),3) for k,*_ in n.CUTS}
    # The brief impact inserts and final slash are deliberately abrupt.
    assert 0<deltas[2549] and np.mean(deltas[2563:2699])>.31
    times=[71,628,688,812,881,1103,1546,1606,1725,1772,2188,2351]
    ending=[2453,2504,2538,2551,2571,2602,2650,2699]
    cards=sorted(set(times+ending))
    selector='+'.join(r'eq(n\,%d)'%k for k in cards)
    pictures=np.frombuffer(decode('select='+selector+',scale=448:252:flags=lanczos'),'u1').reshape(len(cards),252,448,3)
    for indices,name in ((times,'showcase.jpg'),(ending,'last.jpg')):
        strip=pictures[[cards.index(k) for k in indices]].reshape(-1,4,252,448,3)
        board=strip.transpose(0,2,1,3,4).reshape(-1,1792,3)
        Image.fromarray(board).save(QA/name,quality=94)
    # Verify that the actual decoded movie contains two distinct blue regions
    # at the very end, separated by a gap in projected space.
    final=low[-1].astype(float)
    wide=(final[:,:,2]>147)&(final[:,:,2]>final[:,:,0]+39)&(final[:,:,1]>96)
    mask=wide[43:112,32:192]
    occupancy=mask.sum(axis=0)
    left=np.where(occupancy[:80]>8)[0];right=np.where(occupancy[80:]>8)[0]+80
    assert len(left)>10 and len(right)>10,(len(left),len(right))
    assert np.min(occupancy[int(left.mean()):int(right.mean())])<7
    report=dict(bridges=cuts,showcase=times,ending=ending,tail_frame=2699,mean_frame_delta=float(deltas[1:].mean()),
        last_blue_columns=[int(len(left)),int(len(right))],passed=True)
    (QA/'cuts.json').write_text(json.dumps(report,indent=2)+'\n')
    print('Decoded frames OK,',len(cuts),'bridges, strongest at',max(cuts,key=cuts.get),max(cuts.values()))
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--scene',action='store_true')
    parser.add_argument('--film',action='store_true')
    args=parser.parse_args()
    if not args.film or args.scene:scene_audit()
    if not args.scene or args.film:film_audit()
