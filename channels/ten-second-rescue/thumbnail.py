# Ten Second Rescue: vertical Shorts thumbnail (1080x1920, key content inside the 4:5 home-feed crop). Run from channels/ten-second-rescue.
import sys, math, numpy as np, cv2
sys.path.insert(0,'.')
import render as R
from PIL import Image
W,H=1080,1920
o='test001/out/'
room=cv2.cvtColor(cv2.imread(o+'room.png'),cv2.COLOR_BGR2RGB).astype(np.float32)
s=max(W/room.shape[1],H/room.shape[0]); room=cv2.resize(room,(int(room.shape[1]*s)+1,int(room.shape[0]*s)+1),interpolation=cv2.INTER_AREA)
x0=(room.shape[1]-W)//2; f=room[:H,x0:x0+W].copy()
f=f*1.08
# vignette + dark lower area for panels
yy=np.linspace(0,1,H)[:,None,None]; xx=np.linspace(-1,1,W)[None,:,None]
f=f*(1-0.35*(xx**2))*(1-0.55*np.clip((yy-0.52)/0.3,0,1))
f=f*(1-0.4*np.clip((0.12-yy)/0.12,0,1))
# puppy big
pup=R.fit(R.trim(R.load_rgba(o+'puppy.png')),640,530)
# glow behind puppy
gl=np.zeros((H,W),np.float32); cv2.circle(gl,(W//2,860),340,1,-1); gl=cv2.GaussianBlur(gl,(0,0),90)[...,None]
f=f*(1-0.35*gl)+np.array([255,150,40])*0.35*gl
R.over(f,pup,W//2-pup.shape[1]//2,1085-pup.shape[0])
# items 2x2 strip in center safe area: one row of four
tiles=[]
ts=236; gap=14; total=4*ts+3*gap; tx0=(W-total)//2; ty=1105
for i in range(4):
    import cairocffi as cairo
    def dr(ctx,i=i):
        R.rounded(ctx,6,6,ts,ts,34)
        r,g,b=[c/255 for c in R.PANEL[i]]; ctx.set_source_rgb(r,g,b); ctx.fill_preserve()
        ctx.set_line_width(8); ctx.set_source_rgb(*[c/255 for c in R.NAVY]); ctx.stroke()
    t=R.cairo_layer(ts+12,ts+12,dr)
    x=tx0+i*(ts+gap); R.over(f,t,x-6,ty-6)
    it=R.fit(R.trim(R.load_rgba(o+f'item{i+1}.png')),ts-50,ts-60)
    R.over(f,it,x+ts//2-it.shape[1]//2,ty+ts//2-it.shape[0]//2+14)
    n=R.text_img(str(i+1),70,sw=10); R.over(f,n,x+8,ty-4)
# headline
t1=R.text_img('ONLY 1',190,fill=(255,214,40),sw=16)
t2=R.text_img('SAVES HIM?',128,fill=(255,255,255),sw=14,maxw=W-60)
R.over(f,t1,W//2-t1.shape[1]//2,285)
R.over(f,t2,W//2-t2.shape[1]//2,285+t1.shape[0]-10)
# timer badge
import cairocffi as cairo
def ring(ctx):
    c=110; ctx.arc(c,c,100,0,2*math.pi); ctx.set_source_rgb(*[v/255 for v in R.NAVY]); ctx.fill()
    ctx.set_line_width(20); ctx.set_source_rgb(1,0.25,0.2); ctx.arc(c,c,78,-math.pi/2,-math.pi/2+2*math.pi*0.8); ctx.stroke()
rl=R.cairo_layer(220,220,ring); R.over(f,rl,W-255,700)
num=R.text_img('10',110,sw=0); R.over(f,num,W-145-num.shape[1]//2,810-num.shape[0]//2-4)
# CTA under tiles
t3=R.text_img('YOU HAVE 10 SECONDS',72,fill=(255,255,255),sw=10,maxw=W-80)
R.over(f,t3,W//2-t3.shape[1]//2,ty+ts+30)
# logo
ring_logo=R.fit(R.load_rgba('brand/ring.png'),130,130); R.over(f,ring_logo,W-160,150)
out=np.clip(f,0,255).astype(np.uint8)
Image.fromarray(out).save('/tmp/th/thumb_9x16.png')
# preview: full + 4:5 center crop
c45=out[(H-1350)//2:(H+1350)//2]
p=Image.new('RGB',(540+20+540,960),'white'); p.paste(Image.fromarray(out).resize((540,960)),(0,0)); p.paste(Image.fromarray(c45).resize((540,675)),(560,140)); p.save('/tmp/th/preview.png')
