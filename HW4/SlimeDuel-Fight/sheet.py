import glob,sys
from PIL import Image,ImageDraw
fs=sorted(glob.glob('qa/t*.png'))
n=int(sys.argv[2]) if len(sys.argv)>2 else 20
for k in range(0,len(fs),n):
    g=fs[k:k+n]; c=Image.new('RGB',(1600,225*((len(g)+3)//4)))
    for i,f in enumerate(g):
        im=Image.open(f).resize((400,225)); ImageDraw.Draw(im).text((5,5),str(int(f[-9:-4])/100),fill=(255,255,0))
        c.paste(im,((i%4)*400,(i//4)*225))
    c.save('/home/claude/frames/%s%d.jpg'%(sys.argv[1],k//n),quality=88)
