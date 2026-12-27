"""South entry, sculpture, library, arena and special roof forms."""
from geometry import *
from landscape import exclusion

def stone():
    section("03 Axis/南阳门 · 校名石")
    # A tapered block with a broken crest, broad relief face and bevels.
    r=random.Random(2611)
    x0,z0=0,400
    crest=[(-7.56,.44),(-7.27,1.27),(-6.61,2.21),(-5.9,2.53),(-4.3,2.32),
        (-3.1,2.43),(-2.4,2.62),(-1.56,2.57),(.05,2.74),(1.1,2.55),(2.3,2.68),(3.4,2.4),
        (5.4,2.75),(6.48,2.8),(7.13,2.49),(7.68,1.58),(7.74,.36)]
    loop=[(-7.36,.04)]+crest+[(7.46,.04)]
    loops=[]
    for scale,offset in [(.86,1.38),(.966,1.21),(1,.68),(.98,-.5),(.82,-1.23)]:
        row=[]
        for j,(x,y) in enumerate(loop):
            row.append((x0+x*scale*1.025,z0+offset+r.uniform(-.12,.12),1.365+(y-1.31)*scale*1.063+r.uniform(-.063,.065)))
        loops.append(row)
    for i in range(len(loop)):
        face('stone',[(x0,z0+1.495,1.46),loops[0][i],loops[0][i-1]])
        face('stone',[(x0,z0-1.305,1.46),loops[-1][i-1],loops[-1][i]])
        for j in range(4):
            a,b,c,d=loops[j][i-1],loops[j][i],loops[j+1][i],loops[j+1][i-1]
            face('stone',[a,b,c]);face('stone',[c,d,a])
    label('inscription','江西理工大学',x0,z0+1.525,1.544,1.424,2.288,depth=.062)
    block('mortar',0,400,.1,17,3.45,.18)
    obstacle(0,400,15.7,3.25,2.9)
    for x in [-26,26]:
        for i in range(-14,15):
            xx=x+i*1.25
            block('rail',xx,398.6,.14,.063,.08,1.28)
        for y in [.42,.93]:block('rail',x,398.6,y,35.2,.08,.045)
        for i in range(115):block('rail',x-17.1+i*.3,398.6,.26,.027,.026,1.13)
        obstacle(x,398.6,35.2,.2,.99)
    block('concrete',0,401.3,.11,80,6,.13)
    for z,w,h,mat in [(399,1.88,.37,'bush'),(402.15,1.63,.32,'hedge'),(403.4,.72,.155,'shrub')]:
        block(mat,0,z,.22,79,w,h)
    obstacle(0,401,79,5.8,.98)
    block('mortar',0,404.25,.1,80,.32,.22)
    for x in (-40,40):block('mortar',x,401,.12,.36,6.75,.22)
    for i in range(100):
        x=-39+r.random()*78
        oval('hedge' if i%3 else 'shrub',x,402+r.random(),.51,r.uniform(.55,1.28),.64,r.uniform(.26,.48),6,3)
    for i in (-1,1):
        for j in range(5):
            post('silver',i*(42+j*1.2),404,.09,.112,.82,8)
            obstacle(i*(42+j*1.2),404,.22,.22,.96)
    # Flag raising platform. Simple colours and hand-built stars.
    section("03 Axis/升旗台")
    for i in range(4):block('ivory',0,351,.17+i*.145,12-i*.7,7-i*.6,.155)
    obstacle(0,351,10.8,6,1)
    for sx in (-5.1,5.1):
        for sz in (-2.3,2.3):block('trim',sx,351+sz,.68,.27,.27,1.1)
        for h in (.99,1.55):block('trim',sx,351,h,.11,4.55,.11)
    for i,mat in zip([-1,0,1],['gold','red','blue']):
        x=i*1.98;h=17.45-abs(i)*1.98
        post('silver',x,351,.58,.098,h,10,.063)
        oval('gold',x,351,h+.62,.21,.21,.23,8)
        def flag(u,v):
            return x+u*.93,351+.18*sin(2.1*u+v*.39)-u*.26,h+.34-v-.27*sin(u*.8)
        for j in range(14):
            for k in range(3):
                face(mat,[flag((j+a)*.235,(k+b)*.68)for a,b in [(0,1),(1,1),(1,0),(0,0)]])
        if i==0:
            for u,v,size in [(.52,.52,.295),(.95,.165,.09),(1.14,.38,.09),(1.14,.71,.09),(.95,.91,.09)]:
                def star(t):
                    radius=size*(.397 if t%2 else 1);a=t*pi/5
                    X,Z,Y=flag(u+radius*sin(a),v-radius*cos(a))
                    return (X,Z+.037,Y)
                for j in range(10):face('gold',[star(j),star(j-1),(*flag(u,v)[:1],flag(u,v)[1]+.045,flag(u,v)[2])])
    # North gate and east approach
    section("03 Axis/北华门")
    for x in (44,68,92):
        block('sand',x,-612,.01,3.8,7.4,7.4)
        block('shade',x,-612,.05,4,7.5,1)
        obstacle(x,-612,4,7.6,8)
    block('slate',68,-612,7.32,60,9.7,.45,base=True)
    block('dark',68,-612,7.78,62,10.4,.21)
    block('cream',68,-612,6.4,46,6,1.36,base=True)
    label('ink','江西理工大学',68,-615.1,7.04,1,1.69,pi)
    label('ink','北华门',68,-608.92,7.04,1,1.65)
    block('stone',68,-633,.1,15,2,2.1)
    label('inscription','江西理工大学',68,-634.05,1.2,1.2,2.12,pi)
    obstacle(68,-633,15,2,2.2)
    for z in [-6,-383]:
        for k in [-1,1]:
            block('slate',526,z+k*11,.18,7,4,3.2)
            block('glass',526,z+k*11,1.1,7.15,4.2,1.6)
            block('cream',526,z+k*11,3.36,8.2,5.1,.37)
            obstacle(526,z+k*11,7,4,3.65)

def sculpture():
    section("03 Axis/冶金广场 · 主雕塑")
    x,z=-2.85,227
    post('hedge',x,z,.14,11.3,.37,72)
    post('granite',x,z,.5,9.1,.34,72)
    for i in range(5):
        block('granite',x,z,.77+i*.33,13.6-i*1.1,13.6-i*1.1,.35)
    block('red',x,z,2.33,3.4,3.4,3.4)
    obstacle(x,z,15.9,15.9,14.4)
    for sx in (-1,1):
        for sz in (-1,1):block('red',x+sx*3.53,z+sz*3.53,.68,.39,.39,13.18)
    for rot in [0,pi/2,pi,-pi/2]:
        def pt(u,y,v=3.56):return(x+cos(rot)*u-sin(rot)*v,z+sin(rot)*u+cos(rot)*v,y)
        def line(u,b,h,w,m='ruby',v=3.56,deep=.29):
            xx,zz,yy=pt(u,b,v);block(m,xx,zz,yy,w,deep,h,rot,True)
        line(0,13.46,.53,7.25,'red');line(0,11.64,.55,6.95,'red')
        line(0,5.81,5.32,.55,'red')
        line(0,10.2,.46,3.2,'red')
        for s in [-1,1]:
            def ribbon(points,thick):
                shape=LineString([(s*u,b) for u,b in points]).buffer(thick*.5,quad_segs=4,join_style='round',cap_style='flat')
                for polyline in pieces(shape):
                    for tri in sh.constrained_delaunay_triangles(polyline).geoms:
                        ps=list(tri.exterior.coords)[:3]
                        if not tri.exterior.is_ccw:ps.reverse()
                        face('red',[pt(a,h,3.74) for a,h in ps])
                        face('red',[pt(a,h,3.42) for a,h in ps[::-1]])
                    for loop in rings(polyline):
                        for (a,h),(j,k) in pairs(loop):
                            face('red',[pt(a,h,3.42),pt(a,h,3.74),pt(j,k,3.74),pt(j,k,3.42)])
            ribbon([(2.02,10.83),(1.67,10.85),(1.46,10.68),(1.28,10.1),(1.28,8.83),(1.54,7.81),(1.94,6.92),(2.43,6.42)],.55)
            ribbon([(.32,5.8),(.86,6.51),(1.08,7.08),(1.22,8.15),(1.27,9.54)],.48)
            ribbon([(0,8.58),(.6,8.62),(1.13,8.93),(1.27,9.54)],.48)
            for j in [2.39,2.78,3.22]:
                line(j*s,1.49,11.95,.083,'rail',3.68,.09)
            for j in range(19):
                line(2.8*s,1.58+j*.63,.073,.9,'rail',3.68,.1)
                line(s*(2.59 if j%2 else 3),1.81+j*.63,.058,.4,'rail',3.68,.09)
                line(s*(2.59 if j%2 else 3),1.58+j*.63,.28,.07,'rail',3.68,.09)
        line(0,4.55,.158,1.36,'ink',1.73,.06)
        for j in [-.43,0,.43]:line(j,3.35,1.2,.115,'ink',1.73,.06)
        line(0,3.92,.13,.91,'ink',1.73,.06)
    section("03 Axis/中华冶金文化长廊")
    # Lightly pitched bronze reliefs, abstract motifs instead of unverified wording.
    for i,z in enumerate([98.8,111.6,124.4,192.8]):
        block('granite',-5,z,.14,5.62,11.8,.14)
        block('copper',-5,z,.28,5.38,11.55,.026)
        for j in range(5):
            zz=z-4.7+j*2.33
            block('gold',-5,zz-1.02,.306,5.25,.033,.01)
            for k in [-1,1]:
                xx=-5+1.37*k
                block('ink',xx,zz,.306,2.41,1.97,.03)
                annulus('copper',xx,zz,.337,.88,.74,21)
                annulus('gold',xx,zz,.338,.645,.614,17)
                for g in range(5):
                    a=g*tau/5+i*.79
                    bar('copper',(xx+.57*cos(a),zz+.57*sin(a)),
                      (xx+.57*cos(a+2.51),zz+.57*sin(a+2.51)),.34,.073,.003)
        obstacle(-5,z,5.66,11.8,.35)
    for z in [122,180]:
        for x in [-21,11]:
            block('granite',x,z,.14,1.3,1.25,2.7)
            block('red',x,z,2.84,1.45,1.3,.26)
            obstacle(x,z,1.36,1.28,3.1)


def terrace(cx,cz,angle,width,run,top=3.5,base=.11,n=24):
    """Stairs start at (cx,cz) and ascend in the local -z direction."""
    site['steps'].append([cx,cz,angle,width,run,top,base])
    def pt(x,z):return(cx+cos(angle)*x-sin(angle)*z,cz+sin(angle)*x+cos(angle)*z)
    for j in range(n):
        low=base+(top-base)*j/n
        high=base+(top-base)*(j+1)/n
        xx,zz=pt(0,-run*(j+.5)/n)
        block('cream' if j%8 else 'paving',xx,zz,.05,width,run/n+.002,high-.05,angle)
        xx,zz=pt(0,-run*j/n-.038)
        block('trim',xx,zz,high,.0+width,.074,.009,angle)
    for k in [-1,1]:
        u=width*.5*k
        for j in range(n+1):
            if j%3 and j!=n:continue
            y=base+(top-base)*j/n
            post('steel',*pt(u,-run*j/n),y,.049,1.06,6)
        for level in (.36,1.04):
            segment('steel',(*pt(u,0),base+level),(*pt(u,-run),top+level),.064)
        xx,zz=pt(u,-run*.5)
        obstacle(xx,zz,.115,run-.24,top+1.1,angle)

def library():
    section("05 Library/基座与四侧入口")
    h0=3.65; upper=22.2; height=35.65
    court=Point(0,0).buffer(15.9,quad_segs=16)
    site['buildings'].append(dict(id='library',name='图书馆',type='landmark',height=height,
        rings=rings(centerRect(0,0,106,104)),src=1491861502,manual=True))
    exclusion.append(centerRect(0,0,126,126))
    # Raised podium, four sets of approach stairs and a circular interior court.
    block('mortar',0,0,0,114,114,h0)
    block('ivory',0,0,h0-.31,114.4,114.4,.31)
    site['steps'].append([0,57,0,114,114,h0,h0])
    obstacle(0,0,85,85,upper)
    for angle in [0,.5*pi,pi,1.5*pi]:
        c,s=cos(angle),sin(angle)
        def pos(u,v):return c*u-s*v,s*u+c*v
        def b(m,u,v,y,w,d,h,base=False):
            block(m,*pos(u,v),y,w,d,h,angle,base)
        def plane(m,u,v,y,w,h):panel(m,*pos(u,v),y,w,h,angle)
        for u in (-15,15):
            terrace(*pos(u,70),angle,11.9,13.05,h0)
            for q in [-1,1]:
                a=pos(u+q*6.2,70);l=pos(u+q*6.2,57)
                segment('cream',(*a,.4),(*l,h0+.35),.24,4)
        for u in (-38.9,38.9):
            b('hedge',u,57.9,.1,35,1.7,3.04)
            balcony(pos(u-17,56.8),pos(u+17,56.8),h0,1.11,spacing=2.5)
            obstacle(*pos(u,56.9),34,.3,h0+1.15,angle)
        b('granite',0,63.1,.09,17.2,12.3,.54)
        for j in range(11):
            y=.62+j*.26
            b('greenGlass',0,68.4-j*1.052,.64,16.3,1.1,y-.63+.055)
            b('pool',0,68.4-j*1.052,y+.046,16.3,1.03,.019)
        obstacle(*pos(0,63.15),17.6,12.3,h0,angle)
    section("05 Library/阅览层与通高柱")
    solid('pane',centerRect(0,0,84,84).difference(court),h0,upper)
    sides('curtain',court,h0,height)
    for k in range(5):
        y=h0+(k+1)*4.56
        band=centerRect(0,0,91,91).difference(court)
        if y<upper+.1:solid('ivory',band,y-.88,y,True)
        annulus('cream',0,0,y,18.3,15.9)
    for rot in [0,pi/2,pi,3*pi/2]:
        c,s=cos(rot),sin(rot)
        def pos(u,v):return c*u-s*v,s*u+c*v
        def b(m,u,v,y,w,d,h,base=False):block(m,*pos(u,v),y,w,d,h,rot,base)
        for t in range(-20,21):
            b('steel',t*2,42.05,h0,.117,.136,upper-h0)
        for t in range(4):
            for u in [-31,31]:
                b('trim',u,45.38,h0+3.41+t*4.56,26,.65,1.18,True)
                b('greenGlass',u,45.52,h0+.36+t*4.56,26,.16,.77)
                b('steel',u,45.52,h0+1.13+t*4.56,26,.17,.09)
                for j in range(-6,7):b('steel',u+j*2,45.63,h0+t*4.56,.06,.06,1.16)
        for u in [-47.6,-31.8,-18.85,18.85,31.8,47.6]:
            b('ivory',u,47.6,h0,1.42,1.42,upper-h0)
            b('fins',u-.29,48.34,h0,.09,.11,upper-h0)
            obstacle(*pos(u,47.6),1.45,1.45,upper,rot)
        for u in (-17,17):
            b('trim',u,43.5,h0,1.37,2.65,9.1)
            b('fins',u*.59,45.94,h0,1.54,2.26,9.1)
            b('recess',u*2.19,42.35,15.13,6.7,.35,6.38)
            obstacle(*pos(u*.59,45.94),1.54,2.26,12.7,rot)
        b('trim',0,46.45,12.36,39.1,5.5,.42,True)
        b('copper',0,47.98,12.8,38.4,.4,8.85)
        for col in range(-4,5):
            for row in range(2):
                b('ruby',col*4.24,48.22,12.98+row*4.39,4.08,.4,4.13)
        for col in range(10):
            b('silver',(col-4.5)*4.24,48.42,12.65,.28,.48,9.35)
        for level in [12.62,17.19,21.59]:b('ivory',0,48.42,level,38.55,.45,.34)
        label('trim','图书馆',*pos(0,48.7),15.12,3.15,4.22,rot,.07)
        b('dark',0,44.73,h0,14,.6,6.07)
        b('ivory',0,45,9.13,14.82,1,.55,True)
        for du in (-6.72,-3.35,0,3.35,6.72):
            b('silver',du,45.21,h0,.16,.23,5.55)
        for du in (-5,-1.68,1.68,5):b('curtain',du,45.07,h0,3.22,.18,5.31)
        b('silver',0,45.17,h0+3.65,14,.16,.11)
        obstacle(*pos(0,44.3),14,1.56,10,rot)
    section("05 Library/玻璃冠带与竖向格栅")
    roof=centerRect(0,0,106.7,104.4)
    solid('curtain',roof.difference(court),upper,height,True,'concrete')
    for rot in (0,pi/2,pi,pi*1.5):
        c,s=cos(rot),sin(rot);width=106.7 if abs(c)>.5 else 104.4
        v=52.2 if abs(c)>.5 else 53.35
        def pos(u,v):return c*u-s*v,s*u+c*v
        for i in range(81):
            u=width*(i/80-.5)
            tip=.26*sin(i*1.47)
            for j in (-1,1):
                shift=.24*j
                a,b=pos(u+shift,v+.58);l,t=pos(u+tip+shift,v+.55)
                segment('fins' if j<0 else 'silver',(a,b,upper),(l,t,height),.058,4)
            if i%2==0:block('atlantic',*pos(u,v+.11),upper,.12,.23,height-upper,rot)
        for j in range(7):
            block('steel',*pos(0,v+.13),upper+2.21*j,width,.18,.086,rot)
        for y in (upper-.24,height-.18):
            block('fins',*pos(0,v+.15),y,width+1.35,.99,.29,rot,True)
        for u in (-31,31):
            block('ivory',*pos(u,33),height,18,5,1.23,rot)
            for k in range(-4,5):block('steel',*pos(u+k*1.95,33),height+1.23,1.53,4.4,.14,rot)
    annulus('trim',0,0,height+.18,18.2,15.94,96)
    block('dark',0,0,height-.04,33,33,.15)
    block('greenGlass',0,0,height+.12,32,32,.16)
    for k in range(-8,9):
        for a in (0,pi/2):
            block('silver',2*k*cos(a),2*k*sin(a),height+.28,.11,32,.12,a)

def arena():
    section('07 Sport/体育馆 · 白色折板与橙色檐口')
    cx,cz=233.65,359
    def shape(w,d,r=6):
        return centerRect(cx,cz,w-2*r,d-2*r).buffer(r,quad_segs=7)
    base=shape(105,65)
    body=shape(91,49)
    site['buildings'].append(dict(id='gym',name='体育馆',height=32.5,type='sport',rings=rings(base),manual=True,src=1491861509))
    solid('glass',body,0,11.05)
    solid('ivory',base,4.9,5.76,True)
    obstacle(cx,cz,91,49,11)
    site['steps'].append([cx,cz+32.5,0,105,65,5.76,5.76])
    for a,x,z in [(0,cx,401.5),(pi,cx,316.5),(-pi/2,cx+62.5,cz),(pi/2,cx-62.5,cz)]:
        terrace(x,z,a,21,10.06,5.76,n=32)
    lip=shape(99.5,58.6,6.2)
    lid('ivory',lip,32.6)
    lid('tangerine',lip,10.86,True)
    rim=orient(lip,sign=-1.).exterior
    for a,b in pairs(list(rim.coords)[:-1]):
        x,z=a;l,t=b;dx,dz=l-x,t-z;L=hypot(dx,dz)
        nx,nz=-dz/L,dx/L
        n=max(1,round(L/1.78))
        def xyz(k,q,y):
            u,v=step(a,b,k)
            h=max(0,min(1,(46-abs(u-cx))/14))*max(0,min(1,(28-abs(v-cz))/7)) if abs(nx)>.7 else max(0,min(1,(46-abs(u-cx))/14))
            if abs(nx)>.7:h=max(0,min(1,(27-abs(v-cz))/10))
            h=h*h*(3-2*h)
            return (u+q*nx,v+q*nz,y if y else 10.97+h*5.68)
        for i in range(n):
            t0,t1=i/n,(i+1)/n
            for u,v,q,l in [(t0,(t0+t1)/2,.14,.57),((t0+t1)/2,t1,.57,.14)]:
                face('ivory' if q<l else 'silver',[xyz(u,q,0),xyz(v,l,0),xyz(v,l,32.6),xyz(u,q,32.6)])
                face('tangerine',[xyz(u,q,10.88),xyz(v,l,10.88),xyz(v,l,0),xyz(u,q,0)])
            segment('ivory',xyz(t0,-4.43,0.1),xyz(t0,-4.43,10.86),.081,5)
    for j in range(-5,6):
        block('steel',cx+j*7.6,cz,32.61,3.4,38,.11)
        block('greenGlass',cx+j*7.6,cz,32.73,3.02,37.6,.12)
    label('dark','体育馆',cx,385.24,8.32,1.69,2.31,depth=.085)
    for rot in [0,pi]:
        for sg in (-1,1):
            start=cx+sg*11;end=cx+sg*44
            balcony((start,cz+cos(rot)*32.3),(end,cz+cos(rot)*32.3),5.76)
            obstacle((start+end)/2,cz+cos(rot)*32.3,33,.28,7)
