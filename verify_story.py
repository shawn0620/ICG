"""Verify pose timing and transforms directly in the scene, before video encoding."""
from pathlib import Path
import json
import numpy as np
from slime import (animate, falling, HIT, gas_cells, drifting_maple, LEAF_TOUCH, LEAF_POND,
                   SHOT, ORIGIN, nozzle, pressure_pose, blade_path, breath_state, cam, V)

times = [0, .5, 1.02, 1.42, 1.92, 2.83, 4.05, 4.93, 5.32, 5.52, 6.12, 6.94,
         7.03, 7.11, 7.94, 8.5, 8.95, 9.41, 10.28, 11.48, 11.96, 12.33,
         13.56, 14.71, 15.52, 15.74, 16.11, 16.65, 17.45, 17.89, 18.25, 18.48,
         18.78, 19.11, 19.45, 19.57, 19.73, 20.22, 20.43, 20.57, 20.85,
         21.33, 21.47, 21.68, 22.02, 22.54, 23.34, 23.92, 24.21, 24.57,
         24.87, 25.42, 25.808, 26.2, 26.41, 26.8, 27.09, 27.49, 28.83, 29.85]


def check():
    scenes = {}
    volume_errors = []
    maximum = 0
    for t in times:
        g, eye, target, lens, bank, focus, aperture = animate(t)
        assert np.linalg.norm(eye-target) > .1 and 1 < lens < 90, t
        assert np.isfinite([bank, focus, aperture]).all()
        assert np.isfinite(g.sparks).all() and 0 < len(g.sparks) <= 7500
        maximum = max(maximum, len(g.sparks))
        for shape, group in g.parts.items():
            assert len(group) <= (128 if shape == "halo" else 3600)
            assert np.isfinite(group).all(), (t,shape)
        for blob in g.parts.get("jelly", []):
            if blob[15] in (40,41):
                det = abs(np.linalg.det(np.array(blob[:9]).reshape(3,3)))
                # Subtract the deliberate inhalation volume before isolating elastic deformation.
                size=1.+.119*breath_state(t) if blob[15]==41 else 1.
                volume_errors.append(abs(det / (.912**2*.953*.792*size**3) - 1.))
        scenes[t]=g
    assert max(volume_errors)<1e-5
    assert scenes[6.12].ice[1] < .41
    distance = float(scenes[7.03].flame[0]-scenes[8.95].flame[0])
    assert distance > 14 and scenes[7.94].flame[1]>3.6
    assert scenes[11.48].flame[1]>9.8
    assert all(falling(a)[1]>falling(b)[1] for a,b in ((12.12,13.3),(13.3,15.46),(15.46,20.23)))
    assert np.linalg.norm(falling(20.23)-HIT)<.001
    assert scenes[15.74].gaze[1,2] < .5 and scenes[15.52].gaze[1,2] > .95
    assert all(scenes[t].mood[1,0]>.97 for t in (16.65,17.45,18.25,18.78))
    bubble_y=gas_cells(17.01)
    next_bubbles=gas_cells(17.04)
    alive=(bubble_y[:,3]>.01)&(next_bubbles[:,3]>.01)
    assert (next_bubbles[alive,1]>bubble_y[alive,1]).sum()>=23
    for t in (16.51,17.01,17.28,18.98,19.36,19.55):
        gas=gas_cells(t)
        assert np.max(np.linalg.norm(gas[:,:3],axis=1)+gas[:,3])<1.001,t
    assert not gas_cells(20.01).any()
    leaf_y=[float(scenes[t].parts['maple'][0][10]) for t in (17.45,17.89,18.25,18.48)]
    assert all(a>b for a,b in zip(leaf_y,leaf_y[1:]))
    assert np.linalg.norm(drifting_maple(LEAF_TOUCH)[0]-LEAF_POND)<.016
    assert not scenes[18.25].ripples and scenes[18.48].ripples[0][2]>.1
    assert scenes[19.11].gaze[1,3]>.95 and scenes[19.57].mood[1,2]>1.
    assert all(p[15]!=46 for t in times for p in scenes[t].parts.get('drop',[]))
    assert 'sickle' not in scenes[19.45].parts
    assert all('sickle' in scenes[t].parts for t in (19.57,19.73,20.22,20.43,21.68))
    centres=[np.array(scenes[t].parts['sickle'][0][9:12]) for t in (19.57,19.73,20.22,20.43)]
    assert all(a[0]>b[0] and a[1]<b[1] for a,b in zip(centres,centres[1:]))
    assert np.linalg.norm(centres[-1]-HIT)<.002
    assert np.linalg.norm(blade_path(SHOT)[0]-nozzle(SHOT))<.0001
    burst=float(np.linalg.norm(centres[0]-ORIGIN))
    retreat=float(scenes[19.73].ice[0]-pressure_pose(SHOT)[0][0])
    assert burst>1. and retreat>2.,(burst,retreat)
    assert len(scenes[19.73].parts['crown'])>=3
    assert breath_state(16.694)>.997 and breath_state(17.29)<.001
    openings=[]
    emissions=0
    for fr in range(942,1200):
        t=fr/60.
        scene,eye,target,lens,bank,*_=animate(t)
        if 15.70<=t<=19.72:
            openings.append(float(scene.mood[1,2]))
        if 16.48<=t<19.42:
            assert scene.mood[1,3]<.015,t
        mist=np.asarray([p[:3] for p in scene.sparks if p[8]==6])
        if fr in (1015,1025,1150):
            assert len(mist),t
        if not len(mist):
            continue
        emissions+=1
        shell=next(p for p in scene.parts['jelly'] if p[15]==41)
        axes=np.array(shell[:9]).reshape(3,3)
        local=(mist-shell[9:12])@np.linalg.inv(axes)
        assert np.min(local[:,0])>.04,(t,local[:,0].min())
        if fr in (1015,1025,1150):
            near=(local[:,0]>.067)&(local[:,0]<.189)&(abs(local[:,1]+.2)<.09)
            assert np.any(near),t
            mouth=shell[9:12]+axes.T@np.array([0.,-.20,1.061])
            matrix=cam(eye,target,lens,bank)
            uv=matrix@V(*mouth,1.)
            p=matrix@V(*mist[near][0],1.)
            assert p[0]/p[3]>uv[0]/uv[3],t
    assert min(openings)>.38 and emissions>40,(min(openings),emissions)
    visible=[]
    for fr in range(976,1101,3):
        t=fr/60.
        scene,eye,target,lens,bank,*_=animate(t)
        x,y,z,w=cam(eye,target,lens,bank)@V(*drifting_maple(t)[0],1)
        if w>0 and abs(x)<w and abs(y)<w:visible.append(t)
    assert len(visible)*.05>1.68 and np.max(np.diff(visible))<.06,visible
    leaf_time=round(LEAF_TOUCH-visible[0],3)
    assert 'comet' in scenes[20.22].parts and 'comet' not in scenes[20.85].parts
    assert scenes[21.68].mood[0,0]>.88 and scenes[22.02].mood[0,3]>.87
    assert any(b[15]==43 for b in scenes[24.21].parts['jelly'])
    assert len(scenes[24.87].parts['drop'])>30
    assert all(any(b[15]==42 for b in scenes[t].parts['jelly'])==(t>=26.77) for t in times[49:])
    assert np.all(scenes[29.85].mood[:,0]>.98) and np.all(scenes[29.85].mood[:,3]>.95)
    answer=dict(poses=len(times),samples_s=times,largest_particle_batch=maximum,
                max_volume_ratio_error=float(max(volume_errors)),knockback=distance,
                leaf_y=leaf_y,bubbles_rising=int(alive.sum()),water_blade_hit_s=20.23,
                initial_travel_40ms=burst,slide_200ms=retreat,leaf_visible_until_contact=leaf_time,
                steam_corner="screen right",open_mouth_frames=len(openings),
                minimum_opening=min(openings),mist_frames=emissions,ok=True)
    Path("qa/motion.json").write_text(json.dumps(answer,indent=2)+"\n")
    print("Verified",len(times),"poses, knockback",round(distance,2),"max relative volume error",max(volume_errors))


if __name__=="__main__":
    check()
