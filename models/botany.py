"""Shared close vegetation meshes. Dimensions are fractions of the plant's height.
Blender instances and WebGL consume the same generated fans, petioles and branching.
"""
import gzip,struct
from geometry import *

colors.update({
 'leaf0':'38552b','leaf1':'648033','leaf2':'859c4b','leaf3':'b3b65b',
 'crown0':'344222','crown1':'526b2d','crown2':'788c38','crown3':'a1ad52',
 'straw':'947143','fibre':'684f35','oldFrond':'6c632c','sheath':'856443','twig':'51402e',
 'palmBark':'74624b','fineBark':'5d493b','limewash':'e3dfcc','oldBark':'63503a'
})
def fan_palm(r):
    # Rough tapered trunk. A close ring of attached petiole bases at the crown.
    bend=r.uniform(-.022,.015)
    def trunk(h):return bend*h*h,sin(h*4)*.008,h
    for j in range(10):
        a=.081*j;b=a+.082
        segment('palmBark' if j>1 else 'limewash',trunk(a),trunk(b),.0172-.005*a,7,.0172-.005*b)
    for j in range(28):
        h=.134+j*.0217
        segment('fibre' if j%3 else 'sheath',trunk(h),trunk(h+.0024),.0178-.0049*h,7,.0173-.0047*h)
    for j in range(68):
        a=j*2.399963;h=.657+.13*j/68
        dx,dz,_=trunk(h)
        rad=.016+.016*(j/68)**1.3
        def pt(u,v,y):return dx+u*cos(a)-v*sin(a),dz+u*sin(a)+v*cos(a),h+y
        face('sheath' if j%2 else 'fibre',[pt(rad-.004,-.008,0),pt(rad+.009,0,.016),pt(rad,.008,.003),pt(rad-.004,0,-.016)])
    # Folded fan blades share a shoulder then split into separate drooping tips.
    # No camera-facing sprites are used for this species.
    stem=trunk(.789)
    for j in range(40):
        a=j*2.399963+r.uniform(-.31,.31)
        dx,dz=cos(a),sin(a)
        # Low, dried, downturned skirt followed by a loose, asymmetrical green crown.
        k=j/39
        old=j<8
        pitch=-1.05+2.53*k+r.uniform(-.176,.166)
        length=r.uniform(.072,.106) if not old else r.uniform(.045,.075)
        size=r.uniform(.101,.144) if not old else r.uniform(.111,.163)
        if j>33:size*=.89
        rise=.044+.048*max(0.,-sin(pitch))+.033*(1.-k)
        px=length*cos(pitch);py=length*sin(pitch)+.029
        def local(u,v,y):
            return stem[0]+dx*u-dz*v,stem[1]+dz*u+dx*v,stem[2]+y+k*.036
        shoulder=local(px,0,py)
        segment('straw' if j%4 else 'leaf1',stem,shoulder,.0039,4,.0022)
        half=r.uniform(.71,1.18)
        def pt(f,h,pleat=0,l=1):
            angle=f*half
            spread=sin(angle)*size*h*.873
            along=size*h*l*(.48+.52*cos(angle))
            sag=rise*(.54+.56*abs(f))*(h**2.53)*(.51+.49*cos(pitch))
            y=py+along*sin(pitch)-sag+pleat*cos(pitch)
            u=px+along*cos(pitch)-pleat*sin(pitch)+.015*h*h
            return local(u,spread,y)
        n=11 if old else 17
        for i in range(n):
            u,v=i*2/n-1,(i+1)*2/n-1
            m=(u+v)*.5
            f=r.uniform(.853,1.19)
            d=r.uniform(.396,.758)
            shade=(r.choice(['oldFrond','straw','fibre']) if old else
                 'crown'+str(min(3,max(0,int(k*2.75+r.uniform(-.77,1.18))))))
            a0=pt(u,d);a1=pt(v,d);ridge=pt(m,d*.975,.0041)
            tip=pt(m+r.uniform(-.016,.016),1,r.uniform(-.012,.006),f)
            face(shade,[shoulder,a0,ridge])
            face(shade,[shoulder,ridge,a1])
            face(shade,[a0,tip,ridge])
            face(shade,[ridge,tip,a1])
    # Last few upright emerging spears.
    for i in range(6):
        t=i*2.17
        end=(stem[0]+cos(t)*.041,stem[1]+sin(t)*.041,.955+r.uniform(-.035,.052))
        segment('crown2' if i%2 else 'crown3',stem,end,.0056,3,.00077)

def deciduous(r,thin):
    """Forking saplings. Crown spread is less than one third the tree height."""
    def vec(a,l,dh):return (l*cos(a),l*sin(a),dh)
    def add(a,b):return tuple(x+y for x,y in zip(a,b))
    lean=r.uniform(-.023,.033)
    def trunk(h):return lean*h*h,sin(h*8)*.0036,h
    for j in range(8):
        k=.094*j
        segment('fineBark' if j>=2 else 'limewash',trunk(k),trunk(k+.095),.0115-.011*k,6,.0115-.011*(k+.094))
    def spray(p,a,size):
        for i in range(8 if thin else 16):
            phi=a+i*2.39996
            d=r.uniform(.004,.034)*size
            org=add(p,vec(phi,d,r.uniform(-.016,.024)))
            h=r.uniform(-.008,.012)
            length=r.uniform(.011,.025)*size
            e=add(org,vec(phi,length,h))
            w=r.uniform(.005,.0105)*size
            m=step(org,e,.46)
            side=vec(phi+pi/2,w,r.uniform(-.003,.003))
            u,v=add(m,side),add(m,tuple(-x for x in side))
            shade=r.choice(['leaf0','leaf1','leaf1','leaf2','leaf2','leaf3'])
            face(shade,[org,u,e,v])
    for j in range(12 if thin else 14):
        a=j*2.39996+r.uniform(-.512,.512)
        base=.258+.038*j
        d=r.uniform(.142,.212) if thin else r.uniform(.151,.238)
        dx=d*(1.03-.49*(j/14)**2)
        ht=min(r.uniform(.227,.377),1.-base)
        origin=trunk(base)
        middle=add(origin,vec(a,dx*.62,ht*.42))
        tip=add(middle,vec(a+r.uniform(-.31,.32),dx*.39,.58*ht))
        segment('oldBark',origin,middle,.0053,4,.0031)
        segment('twig',middle,tip,.0032,4,.0012)
        for k in range(5):
            theta=a+(1 if k%2 else -1)*r.uniform(.71,1.65)
            start=step(middle,tip,k/6)
            end=add(start,vec(theta,r.uniform(.044,.095),r.uniform(.06,.123)))
            segment('twig',start,end,.00197,3,.00087)
            for t in range(3):
                w=theta+2.39996*t
                foot=step(start,end,.54+t*.21)
                finish=add(foot,vec(w,r.uniform(.019,.053),r.uniform(.041,.092)))
                segment('twig',foot,finish,.00099,3,.00032)
                if not thin or r.random()>.294:spray(finish,w,1.09 if thin else 1.84)
        spray(tip,a,1.32 if thin else 1.67)
    for i in range(5):
        t=2.4*i
        start=trunk(.69+r.uniform(-.045,.06))
        tip=add(start,vec(t,.064,r.uniform(.16,.258)))
        segment('twig',start,tip,.00203,4,.00063)
        for j in range(5):
            p=step(start,tip,.28+.16*j)
            end=add(p,vec(t+1.92*j,.041,.048))
            segment('twig',p,end,.001,3,.00036)
            spray(end,t,1.53)

def species():
    variants={}
    for k in (2,4,5):
        for i in range(2):
            name=f'Botany/{k}.{i}'
            section(name)
            rng=random.Random(730+k*32+i)
            if k==2:fan_palm(rng)
            else:deciduous(rng,k==4)
            variants[k,i]=parts.pop(name)
    return variants

def export_plants(variants):
    """Quantized local positions, 8-bit sRGB and shading class. Same topology in Blender."""
    data=bytearray(b'JXL1')
    for (k,i),batches in variants.items():
        pts={};indices=[]
        for m,polygons in batches.items():
            category=1 if m.startswith('leaf') else 2 if m.startswith('crown') else 0
            tint=tuple(bytes.fromhex(colors[m]))+(category,)
            for polygon in polygons:
                row=[]
                for x,z,y in polygon:
                    v=(round(x*20000),round(y*20000),round(z*20000),*tint)
                    row.append(pts.setdefault(v,len(pts)))
                for j in range(2,len(row)):indices.extend([row[0],row[j-1],row[j]])
        assert len(pts)<65535
        data.extend(struct.pack('<BBHI',k,i,len(pts),len(indices)))
        for v in pts:data.extend(struct.pack('<hhhBBBB',*v))
        data.extend(np.asarray(indices,dtype='<u2').tobytes())
    (ROOT/'assets/plants.bin').write_bytes(gzip.compress(data,compresslevel=8,mtime=0))
