from PIL import Image, ImageDraw, ImageFilter, ImageEnhance, ImageOps
import math
W,H=1920,1080
P='/workspace/deck_work/photos/'; S='/workspace/deck_work/shots/'; O='/workspace/deck_work/img/'
NAVY=(4,16,48); ROYAL=(10,44,122); CYAN=(61,169,255)
def lerp(a,b,t): return tuple(int(a[i]+(b[i]-a[i])*t) for i in range(3))
def base_bg(glow=(1500,250)):
    im=Image.new('RGB',(W,H))
    px=im.load()
    for y in range(H):
        for x in range(0,W):
            t=min(1,(x*0.35+y*0.65)/ (W*0.35+H*0.65))
            px[x,y]=lerp((8,40,120),NAVY,t)
    g=Image.new('L',(W,H),0); d=ImageDraw.Draw(g)
    d.ellipse((glow[0]-600,glow[1]-450,glow[0]+600,glow[1]+450),fill=110); g=g.filter(ImageFilter.GaussianBlur(220))
    im=Image.composite(Image.new('RGB',(W,H),(40,110,230)),im,g)
    # dot grid pattern top-left like the brief
    d=ImageDraw.Draw(im)
    for i in range(12):
        for j in range(4):
            d.ellipse((1600+i*22,36+j*22,1603+i*22,39+j*22),fill=(60,100,190))
    return im
base_bg().save(O+'bg.png')
base_bg((300,900)).save(O+'bg2.png')
def tint(photo, strength=0.45):
    p=ImageOps.grayscale(photo).convert('RGB')
    blue=Image.new('RGB',p.size,(20,70,190))
    p=Image.blend(photo,p,0.35)
    return Image.blend(p, Image.composite(blue,p,ImageOps.invert(ImageOps.grayscale(p)).point(lambda v:int(v*0.9))), strength)
def cover(img,w,h,focus=0.5):
    r=max(w/img.width,h/img.height); im=img.resize((math.ceil(img.width*r),math.ceil(img.height*r)),Image.LANCZOS)
    x=int((im.width-w)*focus); y=int((im.height-h)/2); return im.crop((x,y,x+w,y+h))
def half_bleed(name,out,frac=0.55,focus=0.5,side='right',bright=1.0):
    bg=base_bg()
    ph=Image.open(P+name).convert('RGB'); pw=int(W*frac)
    ph=ImageEnhance.Brightness(cover(ph,pw,H,focus)).enhance(bright); ph=tint(ph)
    x0=W-pw if side=='right' else 0
    bg.paste(ph,(x0,0))
    # fade
    m=Image.new('L',(W,H),0); d=ImageDraw.Draw(m)
    fw=int(pw*0.55)
    for i in range(fw):
        a=int(255*(1-i/fw)**1.6)
        xx= x0+i if side=='right' else x0+pw-1-i
        d.line((xx,0,xx,H),fill=a)
    if side=='right': d.rectangle((0,0,x0,H),fill=255)
    else: d.rectangle((x0+pw,0,W,H),fill=255)
    out_im=Image.composite(base_bg(),bg,m)
    out_im.save(O+out,quality=90)
def full_bleed(name,out,focus=0.5,bright=0.8,dark=0.55):
    ph=Image.open(P+name).convert('RGB'); ph=tint(ImageEnhance.Brightness(cover(ph,W,H,focus)).enhance(bright))
    ov=Image.new('RGB',(W,H),NAVY)
    m=Image.new('L',(W,H)); d=ImageDraw.Draw(m)
    for x in range(W): d.line((x,0,x,H),fill=int(255*dark*(1-x/W)**0.8+40))
    Image.composite(ov,ph,m).save(O+out,quality=90)
full_bleed('night_refinery.jpg','title.jpg',focus=0.6,bright=1.1,dark=0.75)
half_bleed('control_room2.jpg','emeka.jpg',frac=0.55,focus=0.55,bright=0.9)
half_bleed('thevenard.jpg','station.jpg',frac=0.52,focus=0.5,bright=0.95)
full_bleed('windfall_nigeria.jpg','ask.jpg',focus=0.5,bright=0.85,dark=0.85)
full_bleed('night_refinery.jpg','thanks.jpg',focus=0.3,bright=1.1,dark=0.7)
# screenshot crops
def crop(src,box,out): Image.open(S+src).convert('RGB').crop(box).save(O+out)
# demo screenshots: new responsive UI, 1366 x 700 window (docs/deck_assets/screens/fit_1366x700_*.png)
F='/workspace/septwin-sim/docs/deck_assets/screens/'
def cropf(src,box,out): Image.open(F+src).convert('RGB').crop(box).save(O+out)
cropf('fit_1366x700_why_it_flagged_0134.png',(0,0,1350,640),'why.png')       # 01:34:55, ADV-102 raised
cropf('fit_1366x700_what_if_results.png',(0,0,1350,470),'whatif.png')        # what-if result at 01:34:55
cropf('fit_1366x700_separator.png',(0,0,1366,700),'separator.png')           # 01:45:00, ADV-102 with related
cropf('fit_1366x700_overview_0120.png',(0,0,1350,700),'overview0120.png')    # quiet board at 01:20:00
cropf('fit_1366x700_trends.png',(0,0,1366,700),'trends.png')
cropf('fit_1366x700_diagnostics.png',(0,0,1366,700),'diagnostics.png')
print('ok')
