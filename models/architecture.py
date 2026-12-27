"""Academic wings, housing, athletics and campus support buildings."""
from geometry import *
from landscape import exclusion, campus
from landmarks import library,arena
from entrances import residence,apron,vestibule,axis_wings
NAMES={1491861494:'思源阁',1491861501:'悯农堂',1491861521:'启航会议中心',
       1491861522:'执中楼',1491861530:'经世楼',1491861523:'国际交流中心',1491875289:'艺术中心'}
CUSTOM=(1491861516,1491861518,1491861510,1491861525)
def remember(ident,name,p,h,kind='academic',manual=False,code=None):
    exclusion.append(p.buffer(1.35))
    for k,part in enumerate(pieces(p)):
        site['buildings'].append(dict(id=code or ('w'+str(ident)+('-'+str(k) if k else '')),name=name,
               type=kind,height=h,rings=rings(part),src=ident,manual=manual))
def eaves(p,h,wide=1.48,material='tile',rise=1.82):
    low=p.buffer(wide,join_style=2).simplify(.035); high=p.buffer(-3.4,join_style=2)
    if high.is_empty:high=p.buffer(-1.45)
    solid('dark',low,h-.37,h,True)
    sides('steel',low,h-.19,h)
    if not high.is_empty:
        # A continuous gutter and sloping roof planes around interior courtyards too.
        for item in pieces(low.difference(high)):
            for tri in sh.constrained_delaunay_triangles(item).geoms:
                pts=list(tri.exterior.coords)[:3]
                if tri.exterior.is_ccw:pts.reverse()
                face(material,[(x,z,h+(rise if high.distance(Point(x,z))<.06 else 0)) for x,z in pts])
        lid(material,high,h+rise)
        sides('fins',high,h+rise-.035,h+rise+.056)
def facade(p,h,levels,kind='academic',tone='sand',hero=False,roof=True,lo=.055):
    dorm=kind=='residence'
    glass='pane' if dorm else 'glass'
    main=h-3.68 if not dorm else h-.65
    solid(glass,p,lo,h,lo>.1)
    if roof:eaves(p,h,1.65 if not dorm else .88,rise=1.64 if not dorm else 1.15)
    else:solid('concrete',p.buffer(.43,join_style=2),h-.37,h+.14)
    count=levels if dorm else max(1,levels-1)
    dh=(main-lo)/count
    for pp in pieces(p):
        for loop in rings(pp):
            for a,b in pairs(loop):
                x,z=a;dx=b[0]-x;dz=b[1]-z
                L=hypot(dx,dz)
                if L<.07:continue
                ux,uz=dx/L,dz/L;nx,nz=-uz,ux;t=atan2(dz,dx)
                def pos(u,v):return x+u*ux+v*nx,z+u*uz+v*nz
                def box(m,u,v,y,w,d,ht,bottom=False):
                    block(m,*pos(u,v),y,w,d,ht,t,bottom)
                def cover(m,u,v,y,w,ht):panel(m,*pos(u,v),y,w,ht,t)
                if L<3.15:
                    cover(tone,L/2,.024,lo,L,main-lo)
                    continue
                num=max(1,round(L/(3.66 if dorm else 4.5)))
                pitch=L/num
                blank=dorm and L<15.
                cover('recess',L/2,.024,lo,L,main-lo) if blank else None
                for k in range(count):
                    y=lo+dh*k
                    if not blank:
                        cover('brick' if dorm else 'recess',L/2,.045,y,L,dh*.235)
                        cover('steel',L/2,.065,y+dh*.763,L,.071)
                    else:
                        cover(tone,L/2,.051,y,L,dh*.65)
                    if dorm:
                        cover('fins',L/2,.26,y+.65,L,.36)
                        cover('mortar',L/2,.73,y+dh-.4,L,.42)
                        cover('recess',L/2,.731,y+dh-.51,L,.1)
                        if L>25:
                            bar(tone,pos(-.16,.27),pos(L+.16,.27),y,.91,.31)
                            cover('steel',L/2,.75,y+1.21,L,.077)
                    if not dorm and hero:cover('fins',L/2,.09,y+.18,L,.09)
                for j in range(num+1):
                    u=j*pitch
                    wid=pitch*(.235 if dorm else (.42 if hero else .335))
                    if j in (0,num):
                        wid*=.72;u+=wid*.5 if j==0 else -wid*.5
                    if blank:wid=pitch*.87
                    if not dorm or L>20:
                        box(tone,u,.29,lo,wid,.71 if hero else .61,main-lo)
                    else:cover(tone,u,.137,lo,wid,main-lo)
                    if j==num:continue
                    col=pitch*(j+.5)
                    if not blank:cover('steel' if not dorm else 'dark',col,.082,lo,.096 if not dorm else .24,main-lo)
                    if not dorm:
                        cover('tile',j*pitch,.058,main,pitch*.26,h-main-.16)
                        cover('steel',col,.062,main,.095,h-main-.16)
                    elif j%6==0 and L>25:
                        for ix in (-.36,-.18,0,.18,.36):
                            cover('copper',col+pitch*ix,.842,lo,.19,main-lo)
                box(tone,L/2,.38,main-.69,L+.72,.86,.78,True)
                if dorm:
                    box('mortar',L/2,.3,lo,L,.76,.38)
                else:
                    cover('dark',L/2,.074,main+.18,L,.53)
                    box('cream',L/2,.38,main-.16,L+1.15,1.13,.22,True)
                    if hero:
                        box('mortar',L/2,.25,lo,L,.89,.55)
                        box('cream',L/2,.37,main-1.18,L+.21,.77,.17)
                        cover('steel',L/2,.093,main+1.99,L,.12)
def portal(x,z,t,w,height,name='',tone='cream',open_bottom=False):
    def pos(u,v):return x+u*cos(t)-v*sin(t),z+u*sin(t)+v*cos(t)
    def box(m,u,v,y,width,dep,h,base=False):block(m,*pos(u,v),y,width,dep,h,t,base)
    for s in (-1,1):
        u=(w*.5-1.15)*s
        box(tone,u,0,.04,2.3,4.24,height,True)
        obstacle(*pos(u,0),2.31,4.24,height,t)
        u=(w*.32)*s
        box('sand',u,.11,.04,.81,1.72,height*.5)
        obstacle(*pos(u,.11),.83,1.75,height*.5,t)
    box(tone,0,0,height-2.84,w,4.28,2.9,True)
    box('mortar',0,0,height,w+.26,4.61,.18)
    bottom=height*.414
    box('curtain',0,0,bottom,w-4.6,2.17,height-bottom-2.3,True)
    box('cream',0,.21,bottom-.64,w*.69,2.52,.77,True)
    for j in range(-6,7):box('steel',j*(w-4.6)/12,1.19,bottom,.095,.14,height-bottom-2.63)
    for j in range(1,4):box('steel',0,1.23,bottom+j*(height-bottom-2.64)/4,w-4.64,.1,.096)
    if name:label('ink',name,*pos(0,2.23),height-1.33,min(1.39,w/12),angle=t)
    if not open_bottom:
        box('pane',0,-.89,.05,w*.55,.82,bottom)
        for j in [-2,-1,0,1,2]:box('silver',w*.104*j,-.42,.11,.14,.17,bottom)
        obstacle(*pos(0,-.8),w*.55,1,bottom,t)
def school(ident,name,p):
    # Open east-west sightline through two wings and the glazed skywalks.
    a,b,c,d=p.bounds;W=c-a;D=d-b;cx=(c+a)*.5;cz=(b+d)*.5
    hero=ident in (1491861516,1491861518)
    h=25.35 if hero else 21.1
    depth=D*.282
    north=rect(a,b,c,b+depth)
    south=rect(a,d-depth,c,d)
    for i,g in enumerate((north,south)):
        facade(g,h,6 if hero else 5,'academic','sand' if hero else 'cream',hero)
        if hero:
            # Raised stair cores, projecting central glazing and set-back roof planes.
            zFace=b if i==0 else d
            side=1 if i else -1
            axis_wings(a,c,(b+depth*.5 if i==0 else d-depth*.5),depth,h)
            block('sand',cx,zFace+side*.93,.1,11.3,2.25,h-3.6)
            for m in range(4):
                for n in range(3):
                    panel('glass',cx+(n-1)*2.89,zFace+side*2.08,m*4.36+1.33,2.06,2.66,0 if side==1 else pi)
            for j in [-1,1]:
                offset=W*.27*j
                zz0=b+depth*.5 if i==0 else d-depth*.5
                roof=centerRect(cx+offset,zz0,W*.325,depth-.9)
                block('pane',cx+offset,zz0,h-1.06,W*.325,depth-.9,3.59)
                for j0 in range(-6,7):
                    for sz in (-1,1):
                        block('steel',cx+offset+j0*2.56,zz0+sz*(depth/2-.39),h+.32,.12,.17,2.27)
                eaves(roof,h+2.52,2.31,rise=1.72)
            for j in range(4):
                block('sand',cx,zFace+side*1.02,4.43*(j+1),W,1.22,.39)
                block('shade',cx,zFace+side*1.01,4.43*(j+1)-.11,W,1.18,.11)
        remember(ident,name,g,h+(4.25 if hero else 1.64),code=f'w{ident}-{i}')
        for x in (a+6,c-6):
            zz=b+depth*.52 if i==0 else d-depth*.52
            wing=centerRect(x,zz,13.2,depth*.76)
            block('sand',x,zz,1,13.2,depth*.76,h-4.14)
            block('pane',x,zz,h-3.14,13.2,depth*.76,4.18)
            eaves(wing,h+.88,1.65,rise=1.4)
            for side in [-1,1]:
                for j in range(-2,3):
                    panel('slate',x+j*2.57,zz+side*(depth*.383),h-3.04,.58,3.9,0 if side>0 else pi)
    for sign in (-1,1):
        x=cx+sign*W*.355
        rot=-sign*pi/2
        connector=centerRect(x,cz,9,D-2*depth+.55)
        solid('curtain',connector,6.97,16.3,True,'tile')
        for y in [6.95,10.97,15.78]:solid('cream',connector.buffer(.16,join_style=2),y,y+.58,True)
        for j in range(-7,8):
            block('dark',x+sign*4.61,cz+j*(D*.42/15),7,.17,.18,9.6)
        remember(ident,name,connector,16.37,'gallery',manual=True,code=f'w{ident}-link{sign}')
        portal(x+sign*6,cz,rot,27.4 if hero else 23.6,16.5,name,open_bottom=True)
        for j in [-1,1]:
            xx=x-sign*3
            block('mortar',xx,cz+j*10,.04,1.1,1.1,7)
            obstacle(xx,cz+j*10,1.1,1.1,7)
    g=rect(a-9,cz-11,c+9,cz+11)
    lid('paving',g,.081)
    exclusion.append(g)
    for k in range(-3,4):block('shade',cx,cz+2*k,.112,W+2,.16,0)
    for sign in (-1,1):block('lawn',cx,cz+sign*14,.074,W*.61,6.8,0)
    for sign in (-1,1):
        for dx in (-24,24):
            post('hedge',cx+dx,cz+sign*12.4,.06,2,.73,12)

def art_center(i,name,p):
    """The north-west hall mass is an estimate. It is distinguished in the map."""
    x,z=p.centroid.coords[0]
    shell=centerRect(x,z,89,49).buffer(4,quad_segs=4)
    remember(i,name,shell,23,'estimated')
    solid('glass',shell,0,11)
    for j in range(23):
        block('sand',x+(j-11)*4.1,z+28.57,0,.65,.89,10.9)
    for k in range(4):
        R=50-k*1.9;z0=z-28;z1=z+30
        for j in range(21):
            a=-R+2*R*j/21;b=-R+2*R*(j+1)/21
            def top(q):return 15.6+4.9*(1-(q/R)**2)+k*.94
            face('copper'if k%2 else 'sand',[(x+a,z1,10.74),(x+b,z1,10.74),(x+b,z1,top(b)),(x+a,z1,top(a))])
            face('tile',[(x+a,z1,top(a)),(x+b,z1,top(b)),(x+b,z0,top(b)),(x+a,z0,top(a))])
        z-=.94
    block('copper',x,z,10.9,91,49,6.6)
    label('cream','艺术中心',x,z+33.94,14,1.83,2.59)
def academic():
    library();arena()
    for i,w in ways.items():
        if 'building' not in w or i in [1491861502,1491861509]:continue
        p=poly(i).simplify(.1)
        name=NAMES.get(i,w.get('name','楼栋'))
        dorm=w['building']=='dormitory'
        section(('08 Housing/' if dorm else '06 Schools/')+name+f' · {i%10000}')
        if i in CUSTOM:school(i,name,p);continue
        if i==1491875289:art_center(i,name,p);continue
        if i==1491861506:
            x,z=p.centroid.coords[0];p=sh.affinity.scale(Point(x,z).buffer(21,quad_segs=8),1.53,1)
            facade(p,12.4,3,'lab','ivory',False,False)
            oval('silver',x,z,12.42,67,44,6.6,32,5)
            remember(i,name,p,15.65,'hall')
            vestibule(x,z+20.8,0,name,17,7.9)
            continue
        lab=1491861503<=i<=1491861508
        main=i in (1491861520,1491861515,1491861522)
        floors=6 if dorm else 3 if (w.get('height')=='10' or i in [1491861494,1491861501,1491861514]) else 4 if main or lab else 5
        h=21.9 if dorm else 18.05 if main else 15.4 if lab else 14.6 if floors==3 else 21.4
        kind='residence' if dorm else 'lab' if lab else 'academic'
        facade(p,h,floors,kind,'cream' if dorm or lab else 'sand',main,not lab)
        remember(i,name,p,h+(0 if lab else 1.64),kind)
        x,z=p.centroid.coords[0]
        if dorm:
            residence(name,p)
        if i==1491861493:
            vestibule(495,-407.6,0,name)
        if i==1491861521:
            portal(x,p.bounds[1],pi,17.2,12.75,name)
        if i in (1491861512,1491861513):
            vestibule(x,p.bounds[3] if i==1491861512 else p.bounds[1],0 if i==1491861512 else pi,name)
        if i==1491861530:
            vestibule(-184,-86.2,.498,name,13.6)
        if i==1491861529:
            vestibule(-141,-179,.498,name,13.6)
        if i in (1491861527,1491861528):
            for j,(a,b) in enumerate(pairs(rings(orient(p,sign=-1.))[0])):
                if math.dist(a,b)>47:
                    x1,z1=step(a,b,.5)
                    t=atan2(b[1]-a[1],b[0]-a[0])
                    portal(x1,z1,t,16,15.61,name)
                    apron(x1,z1,t,20.4,12.6,0)
                    break
        if main:
            sign=-1 if x>0 else 1
            portal((p.bounds[2] if sign==1 else p.bounds[0])+.5*sign,z,-sign*pi/2,13.4,13.52,name)
        if i==1491861501:
            portal(-357,-9,.52,15.3,10.8,name)
        if i==1491861523:
            portal(x,p.bounds[1],pi,16.2,14.4,name)
        if i in (1491861494,1491861521,1491861524):
            portal(x,p.bounds[3],0,14.3,10.8,name)
        if i==1491861514:
            pool=centerRect(307,188,45,28)
            solid('ivory',pool.buffer(1),.067,.39)
            lid('pool',pool,.415)
            for j in range(-4,5):block('blue',307,188+3.08*j,.452,44,.12,0)
            obstacle(307,188,45,28,.45)
            exclusion.append(pool.buffer(2))
    # Linking bridges at the two western buildings are approximate.
    section('06 Schools/两侧连廊')
    for x,z in [(-143,-149),(-167,-108)]:
        block('pane',x,z,5,19,8.65,5,.498,True)
        block('sand',x,z,10,20,9.3,.41,.498)
        obstacle(x,z,20,9.3,10.41,.498,lo=5)
    # Approximate residential context, distinct from academic buildings.
    section('10 Context/江理新苑与远景')
    for col in range(4):
        for row in range(4):
            x,z=387+col*48,-454-row*64
            if z< -655+abs(col)*12:continue
            h=42+(row*2+col)%3*8
            block('context',x,z,0,37.6,17,h)
            block('slate',x,z,h,38,18,1)
            for k in range(2,int(h),3):
                for j in (-1,1):block('contextWin',x,z+j*8.51,k,35.5,.2,1.61)
            for j in range(-2,3):block('cream',x+j*7.4,z,0,1.7,17.85,h+.2)
            obstacle(x,z,38,18,h+1)
    for i in range(130):
        angle=i*2.39996;r=rng.uniform(915,1540)
        x,z=r*cos(angle),r*sin(angle)
        if z< -520 or (abs(x)<420 and z>0):continue
        h=rng.uniform(14,76);w=rng.uniform(24,81);d=rng.uniform(25,48)
        block('context',x,z,0,w,d,h)
        block('concrete',x,z,h,w+.55,d+.55,1.8)
        for k in range(4,int(h)-1,4):
            block('contextWin',x,z,k,w+.1,d+.1,1.9)
