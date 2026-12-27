"""Verify pose timing and transforms directly in the scene, before video encoding."""
from pathlib import Path
import json
import numpy as np
from slime import (animate, falling, HIT, gas_cells, drifting_maple, LEAF_TOUCH, LEAF_POND,
                   SHOT, ORIGIN, nozzle, pressure_pose, blade_path, breath_state, cam, V,
                   story_time, screen_time, track_time, output_time, INK_CUTS, IMPACTS, CONTACT, red_path, gate_pose, GATE, ROCK_FACE,
                   flight_point, snout_x, STRIKE, PASSAGE, newscene, fire_dragon, geometry)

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
    opening=animate(story_time(PASSAGE))[0]
    assert 'bore' in opening.parts and opening.bore>.99
    assert 'bore' not in scenes[6.12].parts
    # Check the visible dragon meshes in the slab occupied by the water ring.
    # The narrowest part of the aperture is at the mid-plane. The two ends
    # flare out, so testing with the narrow cross section is conservative.
    vertices={}
    margin=1.
    passes=0
    for fr in range(214,273):
        sec=fr/60.
        centre,axes,bore=gate_pose(sec)
        g=newscene(story_time(sec))
        g.parts.clear()
        fire_dragon(g,story_time(sec),sec)
        assert g.spine is not None and np.all(np.isfinite(g.spine))
        if abs(centre[0]-g.spine[:,0]).min()<axes[2]:
            passes+=1
        for name,pieces in g.parts.items():
            if name=='spine':
                bodies=g.spine[np.abs(g.spine[:,0]-centre[0])<axes[2]+.38]
                if len(bodies):
                    assert (np.linalg.norm(bodies[:,1:3]-centre[1:],axis=1)+1.04*bodies[:,3]).max()<axes[1]*.5*bore
                continue
            if name not in vertices:vertices[name]=geometry(name)[0].reshape(-1,6)[:,:3]
            batch=np.asarray(pieces)
            mats=batch[:,:9].reshape(-1,3,3)
            valid=abs(batch[:,9]-centre[0])<axes[2]+2.1*np.linalg.norm(mats[:,:,0],axis=1)
            if not valid.any():continue
            cloud=(vertices[name]@mats[valid]+batch[valid,None,9:12]).reshape(-1,3)
            off=cloud[abs(cloud[:,0]-centre[0])<=axes[2]]-centre
            if not len(off):continue
            ratio=np.linalg.norm(off[:,1:]/axes[1::-1],axis=1).max()
            margin=min(margin,float((.002+.523*bore)*.921-ratio))
            assert margin>0.,(fr,name,margin)
    assert passes>=23,passes
    assert np.linalg.norm(flight_point(snout_x(PASSAGE),PASSAGE)-GATE)<.0001
    assert np.linalg.norm(flight_point(snout_x(STRIKE),STRIKE)-ROCK_FACE)<.0001
    assert gate_pose(3.89)[1][0]/gate_pose(3.19)[1][0]>2.94
    after=animate(story_time(5.25))[0]
    assert len(after.parts.get('stone',[]))>40 and len(after.sparks)>250
    assert not after.parts.get('spine')
    distance = float(scenes[7.03].flame[0]-red_path(9.73)[0])
    assert distance > 19.7 and scenes[7.94].flame[1]>8.7
    rune=animate(story_time(6.01))[0]
    assert len(rune.parts.get('halo',[]))>=16 and 'geyser' not in rune.parts
    assert 'geyser' not in animate(story_time(5.92))[0].parts
    # Conservative projected bounds of the two jelly shells for the full
    # overhead reveal and first ascent. Require open space between silhouettes.
    gaps=[]
    for fr in range(336,401):
        frame,eye,at,lens,bank,*_=animate(story_time(track_time(fr/60)))
        camera=cam(eye,at,lens,bank)
        intervals=[]
        for actor in (40,41):
            shell=next(p for p in frame.parts['jelly'] if p[15]==actor)
            centre=np.array(shell[9:12])
            axes=np.array(shell[:9]).reshape(3,3)
            side=np.linspace(0.,np.pi*2,36,endpoint=False)
            ring=np.stack([np.cos(side),np.sin(side),np.zeros_like(side)],axis=1)
            probes=np.concatenate([ring,np.roll(ring,1,axis=1),np.roll(ring,2,axis=1)])
            xyz=centre+1.12*probes@axes
            clips=xyz@camera[:,:3].T+camera[:,3]
            u=.5+.5*clips[:,0]/clips[:,3]
            intervals.append((min(u),max(u)))
        gap=float(intervals[1][0]-intervals[0][1])
        assert gap>.068,(fr,gap,intervals)
        gaps.append(gap)
    jet_heights=[]
    for sec in [6.22,6.34,6.48,6.64,6.76]:
        sample=animate(story_time(sec))[0]
        column=sample.parts['geyser'][0]
        assert column[15]==69 and abs(column[9]-.203)<.001
        jet_heights.append(float(column[4]))
        assert sample.flame[1]>column[4],sec
    assert np.min(np.diff(jet_heights))>0 and jet_heights[-1]>6.
    assert 'geyser' not in animate(story_time(7.43))[0].parts
    impulse=red_path(story_time(6.487))-red_path(story_time(6.265))
    assert impulse[1]>3.25 and impulse[1]>4.*abs(impulse[0]),impulse
    arc=np.array([red_path(story_time(track_time(i/60))) for i in range(376,527)])
    apex=int(np.argmax(arc[:,1]))
    assert arc[apex,1]>12.4 and arc[apex:,1].min()>=10.19 and np.all(np.diff(arc[:apex+1,1])>0) and np.all(np.diff(arc[apex:,1])<0)
    brake=int(np.argmin(arc[:,0]))
    assert np.all(np.diff(arc[:brake+1,0])<0) and np.all(np.diff(arc[brake:,0])>0)
    assert abs((376+brake)/60-8.28)<.034
    overshoot=float(red_path(9.73)[0]-arc[brake,0])
    assert 1.30<overshoot<1.55
    dx=np.diff(arc[:,0])*60
    assert dx[453-376]<-8. and dx[476-376]<-4. and dx[509-376]>3.
    span_red=output_time(screen_time(9.73))-6.22
    before,after=animate(9.73-1e-5),animate(9.73)
    assert np.linalg.norm(before[0].flame-after[0].flame)<.001
    assert all(np.linalg.norm(a-b)<.001 for a,b in zip(before[1:5],after[1:5]))
    assert after[0].flame[1]>10.
    contact=output_time(screen_time(CONTACT))
    span_blade=contact-output_time(screen_time(SHOT))
    assert span_red>2.55 and abs(span_blade-1.27)<.002
    assert IMPACTS==(1152,1157,1162,1167,1172)
    assert abs(track_time(1172/60)-20.516)<1e-6
    assert max(abs(track_time(output_time(i/60))-i/60) for i in range(1801))<1e-7
    assert min(np.diff([track_time(i/60) for i in range(1801)]))>.004
    for first,last,red in [(6.25,8.78,True),(18.50,contact,False)]:
        # The camera must keep tracking the subject during the extended shots.
        last_x=None
        for sec in np.arange(first,last,1/60):
            t=story_time(track_time(sec))
            scene,eye,target,lens,bank,*_=animate(t)
            pt=scene.flame if red else np.array(scene.parts['sickle'][0][9:12])
            x,y,z,w=cam(eye,target,lens,bank)@V(*pt,1.)
            assert w>0 and abs(x/w)<.94 and abs(y/w)<.91,(sec,x/w,y/w)
            if last_x is not None:
                rebounding=red and round(sec*60)>376+brake
                assert (pt[0]>last_x if rebounding else pt[0]<last_x),sec
            last_x=pt[0]
    tip_path=np.array([blade_path(story_time(track_time(t)))[0] for t in np.linspace(output_time(screen_time(SHOT)),contact,82)])
    blade_distance=float(np.linalg.norm(np.diff(tip_path,axis=0),axis=1).sum())
    assert blade_distance>9 and np.all(np.diff(tip_path[:,0])<0)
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
    retreat=float(pressure_pose(story_time(screen_time(SHOT)+.20))[0][0]-pressure_pose(SHOT)[0][0])
    full_slide=float(pressure_pose(19.913)[0][0]-pressure_pose(SHOT)[0][0])
    assert full_slide>4.1
    assert burst>1. and retreat>2.,(burst,retreat)
    assert len(scenes[19.73].parts['crown'])>=3
    assert breath_state(16.694)>.997 and breath_state(17.29)<.001
    openings=[]
    emissions=0
    for fr in range(846,1143):
        t=story_time(track_time(fr/60.))
        scene,eye,target,lens,bank,*_=animate(t)
        if 15.70<=t<=19.72:
            openings.append(float(scene.mood[1,2]))
        if 16.48<=t<19.42:
            assert scene.mood[1,3]<.015,t
        mist=np.asarray([p[:3] for p in scene.sparks if p[8]==6])
        if fr in (919,929,1054):
            assert len(mist),t
        if not len(mist):
            continue
        emissions+=1
        shell=next(p for p in scene.parts['jelly'] if p[15]==41)
        axes=np.array(shell[:9]).reshape(3,3)
        local=(mist-shell[9:12])@np.linalg.inv(axes)
        assert np.min(local[:,0])>.04,(t,local[:,0].min())
        if fr in (919,929,1054):
            near=(local[:,0]>.067)&(local[:,0]<.189)&(abs(local[:,1]+.2)<.09)
            assert np.any(near),t
            mouth=shell[9:12]+axes.T@np.array([0.,-.20,1.061])
            matrix=cam(eye,target,lens,bank)
            uv=matrix@V(*mouth,1.)
            p=matrix@V(*mist[near][0],1.)
            assert p[0]/p[3]>uv[0]/uv[3],t
    assert min(openings)>.38 and emissions>40,(min(openings),emissions)
    visible=[]
    for fr in range(937,1062,3):
        t=story_time(fr/60.)
        scene,eye,target,lens,bank,*_=animate(t)
        x,y,z,w=cam(eye,target,lens,bank)@V(*drifting_maple(t)[0],1)
        if w>0 and abs(x)<w and abs(y)<w:visible.append(t)
    assert len(visible)*.05>1.68 and np.max(np.diff(visible))<.06,visible
    leaf_time=round(LEAF_TOUCH-visible[0],3)
    assert 'comet' in scenes[20.22].parts and 'comet' not in scenes[20.85].parts
    def shot(sec):return animate(story_time(track_time(sec)))[0]
    look,alarm,graze,laugh=[shot(sec) for sec in (20.39,20.96,21.08,22.18)]
    assert look.gaze[0,2]>.94 and alarm.gaze[0,2]<.38
    assert graze.mood[0,0]>.95 and graze.flame[0]<look.flame[0]-.91
    assert laugh.mood[0,3]>.89 and laugh.mood[0,2]>.75
    assert shot(21.15).parts['sickle'][0][11]>shot(21.39).parts['sickle'][0][11]+7.
    assert INK_CUTS[-1]==IMPACTS[-1] and set(np.diff(INK_CUTS))=={3,4}
    assert any(p[15]==83 for p in shot(19.62).parts['log'])
    assert all(p[15]!=83 for p in shot(20.12).parts.get('log',[]))
    # Match the actual funnel tips at first contact, both reversals and fusion.
    contacts=[]
    for sec in (23.26,23.54,23.86,24.16):
        encounter=shot(sec)
        funnels=encounter.parts['vortex']
        assert len(funnels)==2 and {p[15] for p in funnels}=={81,82}
        assert all(abs(p[4]-1.)<1e-5 for p in funnels)
        assert np.linalg.norm(np.subtract(funnels[0][9:12],funnels[1][9:12]))<1e-5
        assert any(p[8]==3 and p[10]>15 for p in encounter.sparks)
        contacts.append(round(float(funnels[0][9]+5),4))
    assert abs(contacts[0])<.16 and contacts[1]>.8 and contacts[2]<-.8 and abs(contacts[-1])<.16,contacts
    for sec in (23.13,23.62,23.95,24.07):
        funnels=shot(sec).parts['vortex']
        assert {p[15] for p in funnels}=={81,82},sec
    assert any(b[15]==43 for b in scenes[24.21].parts['jelly'])
    assert len(scenes[24.87].parts['drop'])>30
    assert all(any(b[15]==42 for b in scenes[t].parts['jelly'])==(t>=26.77) for t in times[49:])
    ending=scenes[29.85].mood
    assert np.all(ending[:,0]>.98) and np.all(ending[[0,2],3]>.95)
    assert .72<ending[1,3]<.82 and ending[0,2]>4*ending[1,2]
    def cub(t):
        return next(np.array(p[9:12]) for p in shot(t).parts['jelly'] if p[15]==42)
    landing=cub(28.25)
    assert abs(landing[0]-shot(28.25).flame[0])<.24
    assert cub(27.98)[1]>landing[1]>cub(28.85)[1]+.71
    assert abs(cub(28.85)[0]+5.)<.05
    assert shot(7.90).gaze[0,2]<.3 and shot(7.90).mood[0,0]<.0
    rings=[len(shot(t).parts.get('halo',[])) for t in (7.8,7.9,8.12)]
    assert rings[0]>rings[1] and rings[2]>rings[0],rings
    assert any(p[15]==85 for p in shot(23.55).parts['orb'])
    def azimuth(sec):
        _,eye,target,*_=animate(story_time(track_time(sec)))
        delta=eye-target
        return np.degrees(np.arctan2(delta[0],delta[2]))
    sweep=float(azimuth(24.755)-azimuth(22.51))
    assert abs(sweep-120)<.1,sweep
    answer=dict(crown_landing=landing.tolist(),brake_sigils=rings,orbit_degrees=round(sweep,3),
                aperture_frames=passes,minimum_clearance_fraction=margin,pass_s=PASSAGE,
                strike_s=STRIKE,poses=len(times),samples_s=[round(output_time(screen_time(t)),5) for t in times],largest_particle_batch=maximum,
                red_flight_s=round(span_red,3),blade_flight_s=round(span_blade,3),
                brake_frame=brake+376,overshoot=overshoot,duel_front_x=contacts,ink_edits=INK_CUTS,
                red_apex=float(arc[apex,1]),seal_rings=len(rune.parts["halo"]),geyser_heights=jet_heights,
                spacing_frames=len(gaps),minimum_projected_gap_fraction=min(gaps),
                blade_distance=blade_distance,slide_at_cut=full_slide,
                max_volume_ratio_error=float(max(volume_errors)),knockback=distance,
                leaf_y=leaf_y,bubbles_rising=int(alive.sum()),water_blade_hit_s=contact,hit_frames=IMPACTS,
                initial_travel_40ms=burst,slide_200ms=retreat,leaf_visible_until_contact=leaf_time,
                steam_corner="screen right",open_mouth_frames=len(openings),
                minimum_opening=min(openings),mist_frames=emissions,ok=True)
    Path("qa/motion.json").write_text(json.dumps(answer,indent=2)+"\n")
    print("Verified",len(times),"poses, knockback",round(distance,2),"max relative volume error",max(volume_errors))


if __name__=="__main__":
    check()
