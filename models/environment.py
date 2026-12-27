"""Procedural sky illumination and terrain data maps, drawn without external imagery."""
from geometry import *
from PIL import Image,ImageDraw,ImageFilter

def cloud_noise():
    gen=np.random.default_rng(4186)
    noise=np.zeros((512,512),np.float32)
    for freq,gain in [(4,.45),(8,.24),(16,.14),(32,.083),(64,.048),(128,.024),(256,.015),(512,.009)]:
        src=gen.random((freq,freq),dtype=np.float32)
        # Tileable bicubic noise
        noise+=np.asarray(Image.fromarray(np.tile(src,(3,3))).resize((1536,1536),Image.Resampling.BICUBIC),np.float32)[512:1024,512:1024]*gain
    return np.clip(noise,0,1)
def daylight():
    noise=cloud_noise()
    W,H=2048,1024
    px=np.arange(W)[None,:]*(2*pi/W)
    tilt=pi/2-np.arange(H)[:,None]*pi/H
    e=np.sin(tilt);f=np.cos(tilt)
    vx=np.cos(px)*f;vz=np.sin(px)*f
    sky=np.zeros((H,W,4),np.float32)
    def sample(x,y):return noise[(y.astype(int))%512,(x.astype(int))%512]
    sx=vx*91/np.maximum(.021,e+.04);sz=vz*91/np.maximum(.021,e+.04)
    n=sample(sx,sz)*.82+.18*sample(sx*3+190,sz*3+28)
    density=np.clip((n-.53)*7,0,1)**1.1*np.clip((e+.001)*6,0,1)
    glow=np.clip(n*3-.9,.15,1)*.77
    for j,(zen,hz) in enumerate([(.025,.61),(.29,.82),(.81,.99)]):
        val=zen+(hz-zen)*np.exp(-e.clip(0)*4.6)
        sky[:,:,j]=np.where(e>0,(1-density)*val+density*(1+glow),.37)
    sky[:,:,3]=1
    return np.flipud(sky)
def bake():
    n=2048
    def canvas():return Image.new('L',(n,n),0)
    def pt(x,z):return (int((x+1000)*n/1800),int((z+840)*n/1800))
    a=canvas();shadow=canvas();lamps=canvas();draw=ImageDraw.Draw(a);dark=ImageDraw.Draw(shadow)
    for b in site['buildings']:
        p=b['rings'][0]
        dr=[pt(*p0) for p0 in p]
        draw.polygon(dr,255)
        for hole in b['rings'][1:]:draw.polygon([pt(*q) for q in hole],0)
        for i in range(8):
            h=b['height']*i/7
            dark.polygon([pt(x+h*.59,z-h*.48)for x,z in p],206)
    for x,z,w,d,h,t,lo in site['obstacles']:
        if w*d<1:continue
        p=sh.affinity.rotate(centerRect(x,z,w,d),t,use_radians=True)
        draw.polygon([pt(*p)for p in p.exterior.coords],205)
    for x,z,h,kind,seed in site['trees']:
        r=h*(.3 if kind!=3 else .23)
        for tool,u,v,rad,l in [(draw,x,z,r,171),(dark,x+.42*h,z-.33*h,r*1.11,180)]:
            tool.ellipse([pt(u-rad,v-rad),pt(u+rad,v+rad)],l)
    dl=ImageDraw.Draw(lamps)
    for x,z,ang in site['lights']:
        dl.ellipse([pt(x-4,z-4),pt(x+4,z+4)],255)
    for x,z in [(0,401),(-4,227),(0,53),(68,-364),(0,351),(232,390),(-96,227),(90,227)]:
        dl.ellipse([pt(x-8,z-8),pt(x+8,z+8)],255)
    b1=a.filter(ImageFilter.GaussianBlur(1.2))
    b2=a.filter(ImageFilter.GaussianBlur(6.4))
    img=Image.merge('RGB',(Image.blend(b1,b2,.47),shadow.filter(ImageFilter.GaussianBlur(1.42)),lamps.filter(ImageFilter.GaussianBlur(5.3))))
    img.save(ROOT/'assets/ground.webp',quality=83,method=5)
    # Pack different noise frequencies into RGB, for use in WebGL materials.
    noise=cloud_noise()
    gen=np.random.default_rng(239)
    atlas=np.stack((noise,gen.random((512,512)),np.roll(noise.T,38,0)),axis=-1)
    Image.fromarray(np.uint8(255*atlas)).save(ROOT/'assets/noise.png',optimize=True)
