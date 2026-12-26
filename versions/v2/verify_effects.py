"""Re-render the same 3D shots twice and isolate only the geometry shader effects."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
from starfruit import Render
def main():
    r=Render(800)
    tests=[2.1,4.7,7.5,9.25,11.4,14.9,15.92,16.91,17.84,19.3,20.64,22.75,24.91,28.71]
    records=[]
    compare=Image.new("RGB",(1200,225*3))
    for t in tests:
        out,count=r.frame(t,measure=True)
        nofx,_=r.frame(t,False)
        a=np.frombuffer(out,np.uint8).reshape(450,800,3)[::-1]
        b=np.frombuffer(nofx,np.uint8).reshape(450,800,3)[::-1]
        d=np.abs(a.astype('i2')-b)
        n=int(np.count_nonzero(d.max(2)>8))
        assert n>10 and count>0 and count%2==0
        records.append(dict(at=t,triangles=count,pixels=n))
        if t in (9.25,17.84,22.75):
            row=(9.25,17.84,22.75).index(t)
            for i,arr in enumerate([b,a,np.minimum(d*2,255).astype('uint8')]):
                compare.paste(Image.fromarray(arr).resize((400,225),Image.Resampling.LANCZOS),(i*400,row*225))
    Path("qa/geometry.json").write_text(json.dumps(records,indent=2))
    compare.save("qa/geometry.jpg",quality=96)
    print('Geometry shader tests',len(records),min(a['pixels'] for a in records),max(a['triangles'] for a in records))
if __name__=="__main__":main()
