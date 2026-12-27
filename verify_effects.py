"""Re-render the same 3D shots twice and isolate only the geometry shader effects."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
from slime import Render
def main():
    r=Render(800)
    tests=[1.97,2.47,3.03,3.68,3.88,4.35,4.811,4.988,5.33,6.01,6.49,7.29,7.66,8.10,8.28,10.17,11.12,13.06,14.25,15.12,16.98,17.57,18.23,18.81,19.22,19.32,19.41,19.48,19.8,21.36,22.29,23.26,23.54,23.86,24.16,24.62,27.44,28.54]
    records=[]
    compare=Image.new("RGB",(1200,225*3))
    for t in tests:
        out,count=r.frame(t,measure=True)
        nofx,_=r.frame(t,False)
        a=np.frombuffer(out,np.uint8).reshape(450,800,3)[::-1]
        b=np.frombuffer(nofx,np.uint8).reshape(450,800,3)[::-1]
        d=np.abs(a.astype('i2')-b)
        n=int(np.count_nonzero(d.max(2)>8))
        # The ripple close-up is a negative control. Pollen is outside the
        # crop or occluded, and the ripple itself belongs to the water pass.
        control=t==16.98
        assert count>0 and count%2==0,(t,count)
        if control:
            assert n==0, ('stray effects in the held breath',t,n)
        else:
            assert n>10, ('no visible geometry effect',t,n)
        records.append(dict(at=t,triangles=count,pixels=n,control=control))
        if t in (7.66,19.8,23.54):
            row=(7.66,19.8,23.54).index(t)
            for i,arr in enumerate([b,a,np.minimum(d*2,255).astype('uint8')]):
                compare.paste(Image.fromarray(arr).resize((400,225),Image.Resampling.LANCZOS),(i*400,row*225))
    Path("qa/geometry.json").write_text(json.dumps(records,indent=2))
    compare.save("qa/geometry.jpg",quality=96)
    active=[a for a in records if not a['control']]
    print('Visible shots',len(active),'control',len(records)-len(active),'min changed pixels',min(a['pixels'] for a in active),'peak triangles',max(a['triangles'] for a in active))
if __name__=="__main__":main()
