import sys,numpy as np
from PIL import Image
o,w,c,*f=sys.argv[1:];c=int(c);L=[Image.open(x).convert('RGB') for x in f];a,b=L[0].size;S=Image.new('RGB',(a*c,b*(-(-len(L)//c))))
for i,x in enumerate(L):S.paste(x,(i%c*a,i//c*b))
S.resize((int(w),int(w)*S.height//S.width),1).save(o,quality=93)
