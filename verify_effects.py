"""Re-render the same 3D shots twice and isolate only the geometry shader effects."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
from slime import Render
def main():
    r=Render(800)
    tests=[1.85,3.01,4.22,6.13,7.29,9.05,11.7,12.54,14.66,15.85,16.72,18.58,19.17,19.75,20.26,20.75,21.63,23.67,24.62,27.44,28.54]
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
        control=t==18.58
        assert count>0 and count%2==0,(t,count)
        if control:
            assert n==0, ('stray effects in the held breath',t,n)
        else:
            assert n>10, ('no visible geometry effect',t,n)
        records.append(dict(at=t,triangles=count,pixels=n,control=control))
        if t in (7.29,20.75,24.62):
            row=(7.29,20.75,24.62).index(t)
            for i,arr in enumerate([b,a,np.minimum(d*2,255).astype('uint8')]):
                compare.paste(Image.fromarray(arr).resize((400,225),Image.Resampling.LANCZOS),(i*400,row*225))
    Path("qa/geometry.json").write_text(json.dumps(records,indent=2))
    compare.save("qa/geometry.jpg",quality=96)
    active=[a for a in records if not a['control']]
    print('Visible shots',len(active),'control',len(records)-len(active),'min changed pixels',min(a['pixels'] for a in active),'peak triangles',max(a['triangles'] for a in active))
if __name__=="__main__":main()
