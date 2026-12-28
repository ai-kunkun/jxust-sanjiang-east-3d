"""Small architectural and botanical additions observed in three East Garden photos.

Geometry uses Blender metres (x, -z, h). The west edge of the square has an
irregular line of recently planted deciduous trees. Each row uses a different
branch axis and crown width. Heights are artistic estimates in the V08 datum.
"""
from math import sin, cos, pi
import numpy as np

BARK='21  树皮 · 樟树'
WASH='02  象牙白 · 石材收边'
TIMBER='43 | 白蜡木'
IRON='44 | 铝合金 · 枪色'
LEAVES=['93 | 花境 0','93 | 花境 1','93 | 花境 2']
GARDEN='93 | 嵌带 · 深灰烧面'
TOP='93 | 黑金砂 · 水磨面'
NORTH=228.112

class Detail:
    def __init__(self):
        self.p=[]; self.f=[]; self.k=[]

    def strip(self,a,b,c,d,k):
        i=len(self.p)
        self.p.extend([a,b,c,d])
        self.f.extend(((i,i+1,i+2),(i,i+2,i+3)))
        self.k.extend((k,k))

    def rod(self,a,b,r,s,mat,n=5):
        """A tapered internode oriented by its endpoint tangent."""
        d=b-a
        d=d/max(.0001,np.linalg.norm(d))
        x=np.cross(d,np.array([0.,0.,1.]) if abs(d[2])<.83 else np.array([0.,1.,0.]))
        x=x/np.linalg.norm(x)
        y=np.cross(d,x)
        i=len(self.p)
        for j in range(n):
            offset=x*cos(j*2*pi/n)+y*sin(j*2*pi/n)
            self.p.extend((a+r*offset,b+s*offset))
        for j in range(n):
            l=i+j*2
            m=i+((j+1)%n)*2
            self.f.extend(((l,m,m+1),(l,m+1,l+1)))
            self.k.extend((mat,mat))

    def output(self,poses=()):
        return np.array(self.p),np.array(self.f),np.array(self.k),np.array(poses).reshape(-1,3,4)

def pose(x,z,h,s,w,angle):
    return [[w*cos(angle),-w*sin(angle),0,x],[w*sin(angle),w*cos(angle),0,-z],[0,0,s,h]]

def planting(variant,rows):
    """Real bifurcations with leaf clusters only at the ends of twigs."""
    rng=np.random.default_rng(11021+variant)
    rand=rng.uniform
    g=Detail()
    def vec(a,r,h):
        return np.array([cos(a)*r,sin(a)*r,h])

    trunk=np.array([vec(.59*i+variant,.009*i**1.35,h)
                    for i,h in enumerate((-.07,1.32,2.79,4.14,5.49,6.69,7.88,8.84,9.55,9.99))])
    radii=[.158,.134,.118,.099,.081,.064,.05,.034,.019,.006]
    for i in range(9):
        g.rod(trunk[i],trunk[i+1],radii[i],radii[i+1],1 if i==0 else 0,9)
    # The light-coloured basal lime wash and the dark three-pole braces
    # are particularly visible around the lawn and the central square.
    for j in range(3):
        a=j*2*pi/3+.5
        g.rod(vec(a,.935,-.038),vec(a,.125,2.33),.048,.038,2,6)
        g.rod(vec(a,.703,.66),vec(a+2*pi/3,.703,.66),.024,.024,3,5)
    for h in (2.16,2.31):
        g.rod(vec(.7,.021,h),vec(.7,.021,h+.06),.18,.18,3,10)

    def spray(p,a,span,count):
        for n in range(count):
            phase=a+n*2.399963+rand(-.5,.5)
            start=p+vec(phase,rand(.015,.093),rand(-.08,.064))
            length=span*rand(.62,1.46)
            tip=start+vec(phase,length,rand(-.17,.07)*span/.18)
            mid=start+(tip-start)*.53
            dw=vec(phase+pi*.5,.347*length,.005)
            g.strip(start,mid-dw,tip,mid+dw,int(rng.choice((4,5,6))))

    for i in range(18):
        j=2+int(i*.34)
        if j>7:j=7
        a=2.39996323*i+rand(-.31,.31)
        start=trunk[j]+(trunk[j+1]-trunk[j])*rand(.06,.91)
        width=(.58+.49*sin(j*.442))*rand(1.57,2.97)
        gain=rand(1.84,3.31)*(1.-.096*(j-2))
        cur=start
        for n in range(4):
            a+=rand(-.28,.28)
            end=cur+vec(a,width*rand(.16,.303),gain*rand(.16,.35))
            g.rod(cur,end,.049-.009*n,.038-.009*n,0)
            if n>0:
                for k in (-1,1):
                    b=a+k*rand(.33,1.32)
                    x=cur+(end-cur)*rand(.24,.99)
                    for u in range(2):
                        y=x+vec(b,rand(.18,.51),rand(.24,.62))
                        g.rod(x,y,.015-.006*u,.010-.006*u,0,4)
                        for v in (-1,1):
                            q=y+vec(b+v*rand(.43,1.4),rand(.13,.38),rand(.12,.41))
                            g.rod(y,q,.007,.0026,0,3)
                            if rng.random()<(.49,.31,.71)[variant]:
                                spray(q,b,.177,int(rng.integers(4,10)))
                        x=y
            cur=end
        spray(cur,a,.159,6)
    # Use the actual maximum height to keep the tested crown envelopes.
    h=max(pt[2] for pt in g.p)
    t=[pose(x,z,ground,height/h,width,(x*31.2+z*76.2)%(pi*2))
       for x,z,ground,height,width in rows]
    return g.output(t)

# Each tuple gives east, south, ground, crown height, branch spread factor.
# The main crossing in front of the square is intentionally kept clear.
ROWS=[
    [(-19.5,192.4,.09,13.73,1.04),(-38.54,212.57,.095,13.71,1.03),
     (27.8,200.,.08,7.55,.78),(31.3,251.3,.07,7.1,.71),
     (69.5,135.21,.12,9.33,1.02),(163.,112.9,.06,5.72,.53),(174,84.5,.06,4.69,.43)],
    [(-23.64,196.15,.09,13.21,1.12),(-40.17,239.92,.12,12.91,1.01),
     (22.8,195.1,.07,7.93,.76),(39.3,241,.08,7.4,.65),
     (62.8,125.63,.11,6.33,.8),(166.1,95.47,.07,4.77,.43),(176.5,79.7,.07,6.57,.44)],
    [(-28.76,201.87,.08,13.95,1.28),(-43.8,213.5,.08,13.24,1.11),
     (-31.72,251.31,.08,10.78,.76),(39.3,213.,.09,7.39,.81),
     (69.74,111.2,.12,7.31,.63),(165.,98.,.06,4.72,.47),(169.35,110.28,.075,6.21,.54)]
]


def palm_braces(trees):
    g=Detail()
    for j in range(3):
        a=j*2*pi/3+.27
        def local(a,r,h):return np.array([r*cos(a),r*sin(a),h])
        g.rod(local(a,1.07,-.05),local(a,.117,2.43),.044,.033,0,6)
        g.rod(local(a,.88,.49),local(a+2*pi/3,.88,.49),.021,.021,0,5)
    g.rod(local(0,0,-.04),local(0,0,.13),.321,.274,1,13)
    g.rod(local(0,0,.13),local(0,0,1.16),.274,.208,1,13)
    g.rod(local(0,0,1.13),local(0,0,1.22),.221,.211,0,13)
    t=[]
    for x,z,h,kind,seed,w,base,form in trees:
        if kind!=2 or h<5.5:continue
        t.append(pose(x,z,base,1.,min(1.17,max(.71,.115*h)),seed*.01))
    return g.output(t)

def paving(p,f,k,ids):
    # Preserve the stone disk, water basin and red seal. Keep the narrow
    # joints. Cover the dark ornamental stripes with inset stone.
    v=p[f,:]
    is_ring=(k==0)&(v[:,:,2].min(1)>.45)&(v[:,:,2].max(1)<.464)
    f=f[~is_ring]; k=k[~is_ring]
    return f,k

def linework():
    g=Detail()
    n=136
    def polar(a,r,h):return (r*cos(a),-NORTH+r*sin(a),h)
    def circle(r1,r2,h,col):
        for i in range(n):
            a,b=i*2*pi/n,(i+1)*2*pi/n
            g.strip(polar(a,r1,h),polar(a,r2,h),polar(b,r2,h),polar(b,r1,h),col)
    def chord(a,b,w,h,col):
        a=np.array(a);b=np.array(b);delta=b-a
        right=np.array([delta[1],-delta[0],0.])
        right*=w*.5/max(.00001,np.linalg.norm(right))
        g.strip(a+right,b+right,b-right,a-right,col)
    circle(11.28,11.55,.466,0)
    circle(11.55,14.62,.46,3)
    circle(14.62,14.81,.467,0)
    circle(17.62,17.83,.466,0)
    circle(24.18,24.27,.46,1)
    circle(28.42,28.68,.466,0)
    circle(35.24,35.58,.466,0)
    # Fine coursing and pale segmented arcs cut across the square.
    for i in range(32):
        a=i*pi/16.
        chord(polar(a,14.78,.464),polar(a,35.5,.464),.036,.464,1)
    for i in range(16):
        a=i*pi/8.
        chord(polar(a,17.7,.469),polar(a+pi/8,35.34,.469),.22,.469,0)
        chord(polar(a,17.7,.47),polar(a-pi/8,35.34,.47),.22,.47,0)
        if i%4==0:
            for side in (-1,1):
                off=np.array([-sin(a),cos(a),0])*4.33*side
                chord(np.array(polar(a,14.21,.472))+off,np.array(polar(a,35.04,.472))+off,.153,.472,0)
    # Dark floating blocks step up from the reflecting basin.
    for j in range(32):
        a=j*pi/16+.027
        for row in range(1 if j%2 else 2):
            if ((j+5*row)%7 in (0,2)):continue
            r=9.32-row*1.48
            b=.724+(.328 if row else 0)+.16*((j*7+row)%4)
            w=.76+r*.019
            def xyz(u,v,t):return ((r+u)*cos(a)-v*sin(a),-NORTH+(r+u)*sin(a)+v*cos(a),t)
            bottom=[xyz(u,v,.635) for u,v in [(-.65,-w*.5),(.65,-w*.5),(.65,w*.5),(-.65,w*.5)]]
            top=[(x,y,b) for x,y,_ in bottom]
            for i in range(4):g.strip(bottom[i-1],bottom[i],top[i],top[i-1],2)
            g.strip(*top,2)
    return g.output()

def rows(trees):
    sets=[({'name':'广场 | 白色石材嵌带与浅池汀步','role':'main','ids':[WASH,GARDEN,TOP,'40  花岗岩 · 暖褐']},linework),
          ({'name':'养护 | 蒲葵三角支架与涂白','role':'street','ids':[IRON,WASH]},lambda:palm_braces(trees))]
    for j,group in enumerate(ROWS):
        sets.append(({'name':'东园 | 落叶乔木与支架 %02d'%(j+1),'role':'main','ids':[BARK,WASH,TIMBER,IRON,*LEAVES]},
                     lambda j=j,group=group:planting(j,group)))
    return sets
