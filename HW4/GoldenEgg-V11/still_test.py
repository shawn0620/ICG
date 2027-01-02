import still_stage as a
import numpy as np
a.F.NOW=0
snapshots=[]
def trace(g,t,p,k=1.,*args,**kwargs):
 snapshots.append((p.copy(),k))
 return draw(g,t,p,k,*args,**kwargs)
draw=a.N.relic
a.N.relic=a.relic=trace
# Test world positions of the same prize, independent of the main characters' scale.
carry={156:0,157:0,160:0,164:0,166:0,170:0,174:0,176:0,199:0,204:0,209:0,213:0,223:0,226:0,227:0,228:0,325:0,330:0,336:0,343:0,345:0,356:1,357:1,358:1,438:1,478:1,525:0,541:0,557:0,558:0,567:0,585:0,603:0,618:0,644:0,663:0,684:0,707:0,736:1,745:1,752:1,849:1,954:1,961:1,970:1,977:1,979:1}
frames=[*range(228,365),*range(128,156),177,190,198,214,220,222,0,15,40,41,54,60,61,74,80,81,100,108,111,112,154,178,186,205,235,256,266,282,302,349,351,373,420,504,519,523,530,561,570,581,587,588,626,633,634,635,636,637,638,639,640,652,655,661,668,674,681,691,694,697,698,699,700,702,705,708,711,716,718,720,723,729,734,742,753,740,770,830,842,845,847,850,851,854,858,862,864,865,951,965,978,980,981,992,1014,1017,1018,1019,1020,1026,1031,1045,1053,1054,1055,1056,1062,1074,1099,1111,1129,1134,1168,1199]
for i in sorted(set(frames)|set(carry)):
 a.G.N=i;a.G.T=i/30
 a.F.NOW=a.source(i)
 t=a.warp(a.F.NOW)
 snapshots.clear()
 g,eye,at,l,b,_,_=a.pose(t)
 assert np.isfinite(eye).all() and np.linalg.norm(eye-at)>.8
 if 128<=i<156:
  assert len(snapshots)==1
  q=snapshots[0][0]
  if i>128:assert q[0]<=previous[0] and np.linalg.norm(q-previous)<1.2,(i,q,previous)
  previous=q
 if i in (177,190,198,214,220,222):assert not snapshots
 if 228<=i<=364:
  assert len(snapshots)==1,i
  q=snapshots[0][0]
  if 228<=i<=345:
   red=g.actors[0] if 266<=i<313 else a.H.red(t)
   assert 1.45<q[1]-red[1]<1.8 and abs(q[0]-red[0])<.2,(i,q,red)
  if i==325:fixed=q.copy()
  if 326<=i<=345:assert np.linalg.norm(q-fixed)<.03,(i,q,fixed)
  if 346<=i<=356:assert q[0]>=lastpos[0] and np.linalg.norm(q-lastpos)<.78,(i,q,lastpos)
  lastpos=q
 if i in carry:
  assert len(snapshots)==1,(i,len(snapshots))
  pos,k=snapshots[0]
  assert k>.76
  pair=g.actors[:2] if 558<=i<865 or 266<=i<313 or 334<=i<=364 or i>=978 else (a.H.red(t),a.H.blue(t))
  if 156<=i<=227:assert pos[1]-pair[0][1]>1.32 and abs(pos[0]-pair[0][0])<.48,(i,pos,pair[0])
  dist=[np.linalg.norm(pp-pos) for pp in pair]
  assert np.argmin(dist)==carry[i] and min(dist)<3.1,(i,dist)
  f=at-eye;f=f/np.linalg.norm(f)
  ray=pos-eye
  right=np.cross(f,a.up);right/=np.linalg.norm(right)
  top=np.cross(right,f)
  h=np.dot(ray,f)*np.tan(np.radians(l/2))
  x,y=np.dot(ray,right)/(h*16/9),np.dot(ray,top)/h
  print(i,'RB'[carry[i]],round(min(dist),2),round(x,2),round(y,2))
  assert max(abs(x),abs(y))<1.05 and h>0,(i,x,y)
 if i in [981,992,1018,1053]:assert len(snapshots)==1 and snapshots[0][1]>.85
 if i>=1054:assert not snapshots
print('PASS',len(set(frames)|set(carry)),'poses,',len(carry),'possession checks')
