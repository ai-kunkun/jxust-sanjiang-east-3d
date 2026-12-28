"""Measured-in-image corrections to the public V08 derivative.

All profiles and planted heights are estimates, permanent from every angle.
The source files and the stored V08 flight are unchanged.
"""
import numpy as np
from math import sin,cos,pi

def grass_height(x,z):
    # Shallow drainage crown bounded by the two existing garden walks.
    r2=((x-208.)/24.65)**2+((z-128.)/27.7)**2
    if r2>=1:return 0.
    return (1.31+.07*sin(x*.477)*cos(z*.394))*(1.-r2)**1.64

def meadow():
    # Keep a regularly sampled, connected upper surface for collision and shade.
    p=[];f=[];k=[]
    n=58
    for i in range(n+1):
        for j in range(n+1):
            x=183.+50.*j/n;z=100.+56.*i/n
            h=grass_height(x,z)
            p.append((x,-z,.087+h))
            if i*j:
                b=i*(n+1)+j
                a=b-(n+2)
                if max(p[q][2] for q in (a,a+1,b-1,b))>.09:
                    f.extend(((a,b-1,b),(a,b,a+1)));k.extend((0,0))
    # Retractable sprinkler heads, roughly seven metres apart.
    for x in range(187,233,7):
        for z in range(102,156,7):
            h=grass_height(x,z)
            if h<.055:continue
            a=len(p)
            for dy,r in ((.051,.024),(.205,.016),(.231,.027)):
                for j in range(6):
                    angle=j*pi/3
                    p.append((x+r*cos(angle),-z+r*sin(angle),h+dy))
            for j in range(6):
                for b in (a,a+6):
                    c=b+j;d=b+(j+1)%6
                    f.extend(((c,d,d+6),(c,d+6,c+6)));k.extend((1,1))
    return np.array(p),np.array(f),np.array(k),np.empty((0,3,4))

def blades():
    # A single 18-blade mesh, instanced in uneven patches on the lawn.
    rng=np.random.default_rng(1491861502)
    p=[];f=[];k=[];matrices=[]
    for i in range(18):
        a=i*2.39996323;h=rng.uniform(.046,.135)
        x,y=np.array((cos(a),sin(a)))*rng.uniform(.015,.22)
        dx,dy=.008*sin(a),-.008*cos(a)
        j=len(p)
        p.extend(((x-dx,y-dy,-.011),(x+dx,y+dy,-.011),
                  (x*1.15+dx*.64,y*1.15+dy*.64,h*.67),
                  (x*1.15-dx*.64,y*1.15-dy*.64,h*.67),(x*1.44,y*1.44,h)))
        f.extend(((j,j+1,j+2),(j,j+2,j+3),(j+3,j+2,j+4)))
        k.extend((0,0,0))
    for i in range(2740):
        x,z=rng.uniform(182,237),rng.uniform(99,159)
        h=grass_height(x,z)
        if h<.035:continue
        a=rng.uniform(-pi,pi);s=rng.uniform(.7,1.56)
        c=s*cos(a);b=s*sin(a)
        matrices.append([[c,-b,0,x],[b,c,0,-z],[0,0,s,.087+h]])
    return np.array(p),np.array(f),np.array(k),np.array(matrices)

def restore_lawn(trees,beds):
    # Preserve the open lawn in the south-east quadrant. Young trees in this
    # part of the campus are smaller than the generic trees used in the park.
    def clearing(x,z):
        a,b=234.-x,146.-z
        s=.837*a+.55*b
        k=abs(.55*a-.837*b)
        edge=max(0.,min(1.,(.345*s+9.-k)/5.))
        alpha=min(max(0.,min((s+3.)/6.,(166-s)/25.)),1.)*edge
        return s,alpha
    def understory(x,z):
        # A corridor of low planting on the sightline between the east
        # entrance steps and the open lawn. Keep mature trees on either side.
        if x<87 or x>181 or z<14:return 0.
        along=.835*(234.-x)+.55*(146.-z)
        lateral=.835*(146.-z)-.55*(234.-x)
        a=abs(lateral-.132*along)
        return max(0.,min(1.,(.074*along+1.02-a)/2.07))
    for t in trees:
        x,z,h,kind,seed,w,base,form=t
        s,weight=clearing(x,z)
        if (x,z) in {(93.02,88.07),(98.02,98.68)}:
            h*=.63;w*=.72
        elif weight>0 and z>30:
            target=(.89+.023*s)*(.81+.39*(seed%31)/31.)
            f=1.-weight*max(0.,1.-target/h)
            h*=f;w*=f
        # Existing palm rows to the east of the red seal stand above the
        # smaller deciduous trees when viewed across the plaza.
        if kind==2 and 30<x<53 and 250<z<294:
            h=round(10.19+(seed%17)*.093,2)
            w=h*.491
        if (x,z)==(69.62,137.51):
            h=9.31
            w=5.11
        factor=understory(x,z)
        if factor>0 and kind!=2:
            prune=1.-factor*max(0.,1.-(1.12+.29*(seed%13)/12.)/h)
            h*=prune;w*=prune
        # Keep the lawn centre free, with young trees on its perimeter.
        if grass_height(x,z)>.024:
            if weight>.41 and s<53:
                along=.43*s+6.+(.837*(146-z)-.55*(234-x))
                x-=.55*along
                z+=.837*along
                x=max(183.6,x)
                t[0]=round(x,2);t[1]=round(z,2)
            t[6]=round(base+grass_height(x,z),3)
        t[2]=round(h,2);t[5]=round(w,2)
        # Two relocated saplings join the third at the left edge of the lawn.
        row={(157.59,130.93):(155.90,128.,8.92,8),
             (169.87,124.43):(156.8,124.75,9.39,9),
             (158.14,121.33):(158.14,121.33,9.65,10)}.get((x,z))
        if row:
            x,z,height,code=row
            t[:]=[x,z,height,2,seed,round(height*.47,2),base,code]
    for bed in beds:
        x,z,h,w,k,base=bed
        s,amount=clearing(x,z)
        if s<86. and amount>0:
            bed[2]=round(h*(1.-amount*.77),2)
            bed[3]=round(w*(1.-amount*.57),2)
        bed[2]=round(bed[2]*(1.-.66*understory(x,z)),2)
        h=grass_height(x,z)
        if h>0:
            bed[2]=round(min(.14,bed[2]),2)
            bed[3]=round(min(.44,bed[3]),2)
            bed[5]=round(base+h,3)

def remove_hung_canopy(p,f,k,material_ids):
    # Only the west door of Yuedao, in the local axes of this source mesh.
    v=p[f]
    xmin=v[:,:,0].min(axis=1)
    canopy=(xmin< -46.72)&(v[:,:,0].max(axis=1)<-46.42)&(abs(v[:,:,1]).max(axis=1)<9.25)
    canopy&=(v[:,:,2].min(axis=1)>4.0)&(v[:,:,2].max(axis=1)<7.6)
    metals=[j for j,key in enumerate(material_ids) if key.startswith(('44 ','37 ','79 '))]
    keep=~(canopy&np.isin(k,metals))
    return f[keep],k[keep]

STONE='82 | 干挂砂岩 · 雨迹与墙脚'
JOINT='84 | 建筑阴缝'
BLACK='44 | 铝合金 · 枪色'
CAP='05  浅灰花岗石'
GLAZING='幕墙 | 可透视 · 17B  天青玻璃'
SILVER='37  亮银拉丝'
LIGHT='47 | 灰白灯槽'

def portal():
    """Nested stone frames, doors, columns and coping facing the square."""
    p=[];f=[];k=[]
    # local s: along the facade. x east positive. Elevation in metres.
    def block(m,x,s,b,d,w,h):
        offset=len(p)
        p.extend((x+i*d*.5,-228.112-s+j*w*.5,b+a*h) for a in (0,1)
                  for i,j in ((-1,-1),(1,-1),(1,1),(-1,1)))
        for v0,v1,v2,v3 in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
            f.extend(((offset+v0,offset+v1,offset+v2),(offset+v0,offset+v2,offset+v3)))
            k.extend((m,m))
    for a in (-1,1):
        # Main sandstone piers and return walls, darker back reveal.
        s=a*5.69
        block(0,92.21,s,.32,1.73,1.23,5.82)
        block(3,92.18,s,.31,1.87,1.35,.49)
        block(3,92.19,s,5.61,1.91,1.35,.25)
        block(0,92.08,s,5.86,2.14,1.53,.31)
        for j in range(1,6):
            block(1,91.339,s,.79+.77*j,.014,1.232,.021)
        block(1,94.37,a*5.94,.49,2.54,.76,5.57)
        block(0,94.15,a*3.99,.38,1.17,.98,4.39)
        block(3,94.12,a*3.99,.36,1.22,1.1,.2)
        block(1,94.5,a*3.45,.39,.83,.111,3.79)
        block(2,91.32,s,1.51,.091,.45,.77)
        block(5,91.259,s,2.31,.038,.51,.062)
        # Slender stone divisions framing narrow side glazing.
        block(0,95.48,a*7.61,.38,.84,.74,14.95)
        block(0,95.43,a*8.92,.38,1.01,.64,14.95)
        block(5,95.41,a*7.18,.36,.094,.067,15.1)
    block(0,93.33,0,6.06,4.61,12.51,1.19)
    block(1,93.42,0,7.24,5.28,12.97,.15)
    block(3,93.4,0,7.394,5.53,13.38,.157)
    block(0,92.15,0,5.84,1.96,11.63,.34)
    block(6,91.82,0,5.789,.089,10.58,.05)
    block(0,94.1,0,4.18,1.11,8.73,1.28)
    block(3,94.03,0,5.46,1.41,9.07,.138)
    block(4,94.85,0,.46,.08,6.83,3.68)
    for j in range(-3,4):
        block(2,94.764,j*1.13,.44,.102,.074,3.726)
        if -3<j<3:
            for a in [-1,1]:
                block(5,94.636,j*1.13+a*.118,1.11,.052,.042,.91)
    block(2,94.75,0,3.21,.119,6.91,.12)
    block(2,94.74,0,.43,.129,6.86,.106)
    # Spandrel strips across the upper curtain wall and fine mullions.
    for j in range(-5,6):
        block(2,95.92,j*1.227,7.53,.143,.049,7.79)
    for j in (8.42,11.33,14.36):
        block(2,95.94,0,j,.15,14.32,.47)
        block(5,95.935,0,j+.475,.16,14.32,.026)
    return np.array(p),np.array(f),np.array(k),np.empty((0,3,4))

def path_lamp():
    """A hand-fitted additional garden lamp on the east shore.

    The base lies on the existing path. Top centre is the 964,212 pixel ray
    of the 1460x642 photograph. Heights, radii and profile are estimates.
    Return Blender XYZ to follow the same transform as the sourced meshes.
    """
    n=16
    shapes=[
        (0,[(.045,.308),(.178,.308),(.223,.265),(.782,.236),(.845,.19),
            (.864,.192),(.915,.162),(7.808,.115),(7.855,.204),(7.94,.25),
            (7.976,.358),(8.077,.368)]),
        (1,[(8.06,.348),(8.136,.383),(8.907,.592),(8.951,.592)]),
        (0,[(8.949,.601),(8.999,.602),(9.042,.49),(9.076,.147),(9.084,.09)])]
    points=[];faces=[];kind=[]
    for mat,rings in shapes:
        count=len(faces);start=len(points)
        for row,(alt,r) in enumerate(rings):
            for j in range(n):
                angle=(j+.5)*2*pi/n
                points.append([100.22+r*cos(angle),-115.78+r*sin(angle),alt])
                if row:
                    a=start+n*(row-1)+j
                    b=start+n*(row-1)+(j+1)%n
                    faces.extend([(a,b,b+n),(a,b+n,a+n)])
        end=start+(len(rings)-1)*n
        for j in range(1,n-1):
            faces.extend([(start,start+j+1,start+j),(end,end+j,end+j+1)])
        kind.extend([mat]*(len(faces)-count))
    return np.array(points),np.array(faces),np.array(kind),np.empty((0,3,4))

def additional():
    return [({'name':'东园 | 东草坪缓坡与喷头','role':'main','ids':['07  冷季草坪 · 阴阳色差',BLACK]},meadow),
            ({'name':'草地 | 自然杂草 东坡','role':'near','ids':['07  冷季草坪 · 阴阳色差']},blades),
            ({'name':'东岸路灯 | 夕照实拍补绘','role':'street','ids':[BLACK,'28  乳白灯罩']},path_lamp),
            ({'name':'阅道楼 | 石门廊与内门','role':'main','ids':[STONE,JOINT,BLACK,CAP,GLAZING,SILVER,LIGHT]},portal)]
