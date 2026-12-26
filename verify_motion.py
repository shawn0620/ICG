"""Rebuild representative poses without a GPU and check the animation's timing and geometry."""
import json
from pathlib import Path
import numpy as np
from starfruit import animate, FOOT, PANELS, V, cam
from check_movie import FPS, verified_fps


def project(mat, point):
    v=mat @ np.r_[point,1.]
    return v[:2] / v[3]


def main():
    root=Path(__file__).resolve().parent
    movie=root/'Starfruit.mp4'
    # Pose checks can also run before the film is rendered.
    fps=verified_fps(movie) if movie.exists() else FPS
    report=dict(fps=fps,verified_film_timestamps=movie.exists())
    samples={}
    def scene(t):
        if t not in samples:
            scene,eye,at,lens,bank,*_=animate(float(t))
            mat=cam(eye,at,lens,bank)
            assert np.isfinite(mat).all()
            assert len(scene.sparks)<=5400 and np.isfinite(scene.sparks).all()
            for part in scene.parts.values():
                assert np.isfinite(part).all()
            samples[t]=(scene,mat)
        return samples[t]

    gap=[]
    for frame in range(448,459):
        g,mat=scene(frame/fps)
        gap.append(float(np.linalg.norm(g.paws[False,-1]-g.star)))
        assert abs(project(mat,g.star)).max()<.97
    assert np.ptp(gap)<.005 and max(gap)<.31
    report['fruit_in_paw']=dict(frames=[448,458],gap_min=min(gap),gap_max=max(gap))
    steps=np.diff(FOOT)
    assert np.ptp(steps)>.45
    report['stride_intervals_s']=steps.round(3).tolist()
    for t in FOOT[1:]:
        g,_=scene(t+.04)
        assert g.ripples and any(p[8]==4 for p in g.sparks)
    assert len(PANELS)==32
    area=0.
    for centre,mesh in PANELS:
        assert len(mesh)%12==0 and np.isfinite(mesh).all()
        tri=mesh[:,:3].reshape(-1,3,3)
        normals=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        assert np.min(np.linalg.norm(normals,axis=1))>1e-7
        area+=float(np.abs(normals[1::4,0]).sum()/2)
    assert abs(area-3*np.sqrt(3)/2)<1e-5
    def positions(t):
        g,_=scene(t)
        return np.array([g.parts['cell_'+str(i)][0][9:12] for i in range(32)])
    before=positions(17.69)
    after=positions(17.90)
    shift=float(np.linalg.norm(after-before,axis=1).mean())
    assert shift>.27
    report['shield']=dict(cells=len(PANELS),projected_area=area,mean_cell_displacement=shift)
    held=np.array([scene(i/fps)[0].actors for i in range(1056,1063)])
    motion=float(np.ptp(held,axis=0).max())
    assert motion<1e-5
    launch=scene(18.27)[0].actors
    dx=np.asarray(launch)[:,0]-held[-1,:,0]
    assert dx[0]<-1.0 and dx[1]>1.0
    report['recoil']=dict(hold_frames=[1056,1062],max_hold_drift=motion,displacement_x=dx.tolist())
    for t in (7.86,8.18,8.87,9.47,9.93,10.17,11.11,12.26,12.84,17.34,18.27,27.69,29.97):
        g,mat=scene(t)
        left,right=(project(mat,np.array(p[9:12])) for p in g.parts['head'])
        assert max(abs(left).max(),abs(right).max())<.985, (t,left,right)
        assert right[0]-left[0]>.1
    g,_=scene(20.68)
    drops=sum(p[8]==4 for p in g.sparks)
    assert drops>=100 and len(g.ripples)>0
    report.update(impact_spray_particles=drops,poses_checked=len(samples),passed=True)
    data=json.dumps(report,indent=2,allow_nan=False)
    (root/'qa').mkdir(exist_ok=True)
    (root/'qa'/'motion.json').write_text(data+'\n',encoding='utf-8')
    print(data)


if __name__=='__main__':
    main()
