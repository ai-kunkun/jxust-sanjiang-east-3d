"""Courtyard schools, measured in perspective from USER-01.
Plan control = public exterior footprint. Wall and roof layers are estimates.
"""
from geometry import *
from landscape import exclusion
from mobility import cycle

class Wall:
    """A facade datum. +u is screen right, +v is towards the viewer."""
    def __init__(self,x,z,a):
        self.x=x;self.z=z;self.a=a;self.c=cos(a);self.s=sin(a)
    def xy(self,u=0,v=0):return self.x+u*self.c-v*self.s,self.z+u*self.s+v*self.c
    def b(self,m,u,v,y,w,d,h,base=False):
        block(m,*self.xy(u,v),y,w,d,h,self.a,base)
    def p(self,m,u,v,y,w,h):
        panel(m,*self.xy(u,v),y,w,h,self.a)
    def wall(self,u,v,w,d,top,lo=0):obstacle(*self.xy(u,v),w,d,top,self.a,lo)
    def script(self,m,name,u,v,y,h,pitch,depth=0):
        label(m,name,*self.xy(u,v),y,h,pitch,self.a,depth)

def hip(x,z,w,d,y,rise,cut=5,detail=True):
    """Low, blue-grey, hipped tiles. Ridge and four hip caps interrupt the gutters."""
    cut=min(w*.475,d*.475,cut)
    block('reveal',x,z,y-.52,w-.65,d-.65,.29,base=True)
    block('trim',x,z,y-.358,w-.35,d-.35,.194,base=True)
    block('slate',x,z,y-.182,w+.15,d+.15,.18,base=True)
    block('ridge',x,z,y-.117,w+.179,d+.179,.079)
    def hoop(offset,h):
        return [(x+sx*(w/2-offset),z+sz*(d/2-offset),h) for sx,sz in [(-1,1),(1,1),(1,-1),(-1,-1)]]
    lo,hi=hoop(0,y),hoop(cut,y+rise)
    for j in range(4):
        a,b,c,e=lo[j-1],lo[j],hi[j],hi[j-1]
        face('tileBlue',[a,b,c,e])
        segment('ridge',b,c,.09,5)
        segment('trim',e,c,.082,5)
        # Individual ribs can silhouette on the ends. Shader fills in fine courses.
        if detail:
            n=max(2,round(math.dist(e,c)/.69))
            for i in range(1,n):
                pt=step(e,c,i/n)
                q=tuple(v-u for u,v in zip(b,c))
                horizontal=(abs(q[0])>0 and a[0]==b[0])
                start=(a[0],pt[1],y) if horizontal else (pt[0],a[1],y)
                segment('tile',start,pt,.035,3)
    face('tileBlue',hi)
    if w<27:
        bar('ridge',(x-w*.22,z),(x+w*.22,z),y+rise,.22,.125)

def inset(t,u,v,y,w,h,cols,rows,mat='verdigris'):
    """Deep window on a solid wall. Reveal, glazing, shadows, mullions and a drip sill."""
    t.p('recess',u,v,y,w,h)
    t.p(mat,u,v+.034,y+.061,w-.16,h-.14)
    t.b('cap',u,v+.078,y-.035,w+.14,.21,.095,True)
    t.b('mullion',u,v+.052,y+h-.14,w,.14,.142,True)
    for j in range(1,cols):t.b('mullion',u+w*(j/cols-.5),v+.094,y,.061,.093,h)
    for j in range(1,rows):t.b('steel',u,v+.1,y+h*j/rows,w,.11,.086)
    t.p('mullion',u,v+.141,y+h*.62,w,.048)

def gatehouse(t,name):
    # Stone frame 26.43 m wide. The glazing is behind two layers of worked limestone.
    b=t.b
    b('reveal',0,-5.09,.06,26.15,7.37,20.34)
    t.p('verdigris',0,-1.38,.215,22.69,16.05)
    for j in range(-11,12):
        b('mullion',j*.975,-1.26,.23,.061,.16,15.5)
        if j%5==0:b('steel',j*.975,-1.16,.23,.175,.24,15.8)
    for i in range(4):
        y=.22+i*3.89
        t.p('recess',0,-1.315,y,22,.71)
        for h in (0,.735,2.91,3.75):b('mullion',0,-1.15,y+h,22.9,.155,.079)
    for s in (-1,1):
        b('limestone',s*11.89,-.74,.09,2.65,1.56,20.49)
        b('cement',s*10.4,-.24,.12,.52,.68,15.94)
        b('cream',s*10.25,-.17,.12,.27,.61,15.81)
        b('limestone',s*8.33,-.65,.18,1.11,1.09,15.34)
        b('cap',s*11.9,-.45,.095,2.66,1.04,.5)
        b('reveal',s*11.9,.068,1.09,.88,.064,1.17)
        b('ink',s*11.9,.106,1.19,.72,.043,.96)
        b('mullion',s*12.94,.065,4.04,.43,.064,.43)
        b('cream',s*12.94,.1,4.15,.28,.057,.218)
    b('limestone',0,-.86,15.94,26.43,1.82,4.68,True)
    b('cap',0,-.52,20.61,26.49,1.27,.103)
    b('cement',0,-.14,15.55,21.21,.61,.78,True)
    b('cream',0,-.071,15.53,20.58,.44,.21,True)
    b('trim',0,.058,16.38,22.2,.13,.09)
    t.script('reveal',name,0,.122,18.4,1.032,1.344,.061)
    # Bronze glazed vestibule, side lights, sliding doors and a projecting lintel.
    b('granite',0,-.674,.113,12.6,1.71,7.19)
    b('pane',0,.273,.143,11.2,.28,6.55)
    for s in (-1,1):
        b('limestone',6.11*s,.67,.131,1.21,2.61,7.62)
        b('limestone',4.24*s,.94,.131,1.03,1.52,6.49)
        b('cap',s*6.11,.85,.143,1.25,2.41,.47)
        b('mullion',s*4.95,.518,.165,.084,.21,6.51)
    b('cream',0,.87,6.43,13.67,2.76,.97,True)
    b('cap',0,1.25,7.4,14.3,3.64,.24,True)
    b('trim',0,1.25,7.64,14.5,3.93,.14,True)
    b('limestone',0,1.17,5.16,9.68,1.43,1.34,True)
    t.script('ink',name,0,1.926,5.991,.393,.55)
    for k in range(-3,4):b('mullion',1.2*k,.675,.186,.113,.63,5.17)
    for k in range(-3,3):
        b('verdigris',(k+.5)*1.2,.763,.199,1.12,.22,4.89)
        if k not in (-3,2):b('silver',(k+.5)*1.2,.97,1.05,.04,.15,.92)
    for h in (.24,3.46,4.69):b('rail',0,.968,h,7.52,.083,.104)
    b('concrete',0,1.1,.099,14.4,2.58,.13)
    b('mortar',0,1.53,.098,14.73,2.47,.064)
    t.wall(0,-4.52,26.5,9.28,20.71)
    t.wall(0,.79,13.9,2.73,7.8)
    for s in [-1,1]:
        for j in range(4):
            u=s*(3.5+j*1.87)
            post('granite',*t.xy(u,4.22),.118,.123,.75)
            post('silver',*t.xy(u,4.22),.774,.125,.113)
            t.wall(u,4.22,.26,.26,.88)

def ends(t,width):
    # Flat end wall with a single vertical stair window below a recessed fifth floor.
    b=t.b
    for s in (-1,1):
        b('limestone',s*width*.304,-.165,.13,width*.388,.84,16.47)
        b('limestone',s*width*.181,.163,.112,.45,.46,15.93)
        b('cream',s*(width*.5-.55),-.044,.16,1.31,.98,16.26)
        b('limestone',s*1.694,-.152,.111,1.23,.84,16.27)
    b('limestone',0,-.241,.201,6.47,.629,16.25)
    for i in range(4):inset(t,0,.095,i*3.91+1.02,1.83,2.165,2,1)
    b('cement',0,-.061,.091,width+1.2,1.121,.44)
    b('cap',0,-.14,15.385,width+.94,1.2,.185,True)
    b('limestone',0,-.1,15.571,width+1.24,1.33,1.056,True)
    b('cream',0,-.1,16.61,width+1.31,1.42,.14,True)
    b('reveal',0,-1.14,16.75,width-.18,.72,3.5)
    for s in (-1,1):
        b('cement',s*(width/2-1.06),-.48,16.76,1.57,1.16,3.49)
        b('limestone',s*(width/2-4.11),-.951,16.8,4.55,.67,3.46)
    for i in range(-1,2):inset(t,i*2.24,-.715,17.035,1.827,2.46,2,1)
    for i in (-1,1):
        b('silver',3.9*i,-.64,17.42,.19,.56,2)
        b('ivory',3.9*i,-.42,17.66,.39,.45,1.58)
        b('lamp',3.9*i,-.16,17.77,.22,.11,1.35)

def elevation(t,length,inside=False):
    b=t.b
    n=round(length/4.68)
    pitch=length/n
    b('verdigris',0,-.56,.21,length,1.18,15.8)
    for l in range(4):
        y=.189+3.94*l
        t.p('reveal',0,.068,y,length,1.38)
        t.p('mullion',0,.083,y+1.39,length,.08)
        t.p('rail',0,.086,y+3.17,length,.096)
        b('cap',0,.169,y+.104,length,.39,.153)
    for j in range(n+1):
        u=(j-n/2)*pitch
        if j<n:
            t.p('steel',u+pitch*.5,.087,.21,.13,15.64)
        b('cement' if inside else 'limestone',u,.087,.11,1.11 if inside else 1.48,.87,16.22)
        if j%5==0:b('cream',u,.47,.11,.31,.19,16.31)
    b('limestone',0,.146,15.52,length+1.59,.96,1.12,True)
    b('trim',0,.221,16.59,length+1.69,1.11,.152,True)
    b('reveal',0,-1.39,16.77,length,1.895,3.53)
    for j in range(n):
        u=(j+.5-n/2)*pitch
        t.p('pane',u,-.423,17.31,pitch-1.15,2.51)
        t.p('steel',u,-.398,17.312,.1,2.51)
        if j%3==0:b('cap',u-pitch*.51,-.246,16.75,.55,.76,3.53)

def court_school(ident,name,remember):
    east=ident==1491861516
    a,c=(81.19,188.02) if east else (-191.86,-84.15)
    wings=((182.5,211.93),(250.6,274.85)) if east else ((179.06,208.96),(247.08,271.8))
    centre=(a+c)/2
    gap0,gap1=wings[0][1],wings[1][0]
    for i,(north,south) in enumerate(wings):
        level=20.55
        zc=(north+south)/2
        width=south-north
        side='南' if i else '北'
        section('06 Schools/'+name+' · '+side+'翼石材与窗带')
        p=rect(a,north,c,south)
        remember(ident,name,p,24.6,code=f'w{ident}-{i}')
        solid('reveal',p.buffer(-1.1,join_style=2),.05,level-.12)
        for x,ang in [(a,pi/2),(c,-pi/2)]:ends(Wall(x,zc,ang),width)
        for z,ang in [(north,pi),(south,0)]:
            elevation(Wall(centre,z,ang),c-a-.82,(z==south)==(i==0))
        section('06 Schools/'+name+' · '+side+'翼青瓦屋脊')
        hip(centre,zc,c-a+1.54,width+1.74,level,2.31,6.64,False)
        for k in [-1,1]:
            hip(centre+k*((c-a)/2-9.1),zc,20.49,width+2.37,level+.07,2.78,7.65)
            roofx=centre+k*23
            block('reveal',roofx,zc,19.84,19.1,width-5.4,2.89)
            hip(roofx,zc,21.73,width-3.23,22.73,1.85,5.92,False)
            for r in range(-3,4):
                for j in [-1,1]:
                    panel('pane',roofx+r*2.54,zc+j*(width*.5-2.689),20.36,2.16,1.74,0 if j>0 else pi)
        hip(centre,zc,24,width+2,level+.065,2.88,7.36)
        # Stair-head vents behind the roof crest.
        for j in [-1,0,1]:
            x=centre+j*3.71
            block('cap',x,zc,22.3,.86,1.58,1.41)
            post('steel',x,zc,23.71,.062,1.49,5)
            block('silver',x+.165,zc,23.92,.16,.14,.88)
    # A continuous enclosure around the garden. The gates have glazed, closed doors.
    section('06 Schools/'+name+' · 东西门厅')
    for sign in (-1,1):
        center_z=(232.38 if east else 226.64) if sign==-1 else (230.46 if east else 228.12)
        cx=(a+16.51 if east else a+16.96) if sign<0 else c-17
        ang=-sign*pi/2
        link=rect(cx-3.43,gap0-.06,cx+3.43,gap1+.06)
        remember(ident,name,link,20.67,'lobby',code=f'w{ident}-link{sign}')
        solid('reveal',link,.079,19.73,False,'tile')
        for j in [-1,1]:
            at=Wall(cx+j*3.49,(gap0+gap1)/2,-j*pi*.5)
            n=15;pitch=(gap1-gap0)/n
            for i in range(n):
                u=(i-(n-1)/2)*pitch
                if abs(u)<11 and sign==j:continue
                at.b('shade',u-pitch*.5,.164,.2,.31,.44,19.71)
                for k in range(5):
                    at.p('verdigris',u,.07,.742+k*3.77,2,2.549)
                    at.p('steel',u,.11,.75+k*3.77,.065,2.52)
                    at.p('rail',u,.121,2.54+k*3.77,2,.082)
            at.b('cap',0,.178,19.57,gap1-gap0,.75,.34,True)
        face_x=(89.43 if east else -183.66) if sign<0 else (178.15 if east else -94.7)
        t=Wall(face_x,center_z,ang)
        gatehouse(t,name)
        for j in (-1,1):
            t.b('shade',j*13.28,-4.52,.1,.49,8.48,20.41)
            t.b('cream',j*13.66,-5.17,19.69,.23,6.23,.47,True)
            for col in (14.65,16.53,18.41):
                if not gap0+.61<t.xy(col*j,-5)[1]<gap1-.61:continue
                for row in range(5):inset(t,j*col,-4.91,1.07+row*3.72,1.57,2.62,2,1)
        hip(cx,(gap0+gap1)/2,10.01,gap1-gap0+.53,19.95,.92,3.91,False)
        t.b('tile',0,-4.09,20.42,26.22,7.44,.058)
        section('06 Schools/'+name+' · 前庭与内院')
        apron=centerRect(face_x+sign*9,center_z,18,31)
        lid('paving',apron,.119)
        exclusion.append(apron)
        for j in [-1,1]:
            t.b('cement',j*10,10,.127,.42,13.98,.006)
            for k in (5.7,14):t.b('mortar',0,k,.131,25,.38,.007)
        # Racks shown in the east forecourt, offset from the axial sightline.
        if east and sign<0:
            section('09 Park/阅道楼 · 青色自行车')
            for j in [-1,1]:
                for idx in range(9):
                    xx,zz=t.xy(j*11.77,6.31+idx*.994)
                    cycle(xx,zz,pi*.53+j*.134,'bike')
                    obstacle(xx,zz,.667,1.94,1.18)
            for n in range(-5,6):
                x,z=t.xy(1.62*n,15.25)
                oval('concrete',x,z,.329,.485,.485,.485,8,4)
                obstacle(x,z,.48,.48,.59)
    section('06 Schools/'+name+' · 内庭')
    zc=(gap0+gap1)/2
    g=centerRect(centre,zc,61.46,14.51)
    lid('paving',g,.097)
    exclusion.append(g)
    for z in [zc-6.9,zc-.3,zc+6.9]:block('cap',centre,z,.132,61.41,.33,0)
    for s in (-1,1):
        for j in [-1,1]:
            block('paving',centre+j*23,zc+13*s,.032,4,12,.039)
            block('lawn',centre+j*10.5,zc+13*s,.033,19,11,.044)
