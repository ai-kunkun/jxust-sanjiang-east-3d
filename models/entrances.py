"""Details repeated at different scales across campus. Access paths are estimated."""
from geometry import *
from landscape import exclusion,lake

def apron(x,z,theta,w,d,lanes=2):
    """Paved court, planting strips and corner bollards, facing local +z."""
    def pt(u,v):return x+cos(theta)*u-sin(theta)*v,z+sin(theta)*u+cos(theta)*v
    outline=Polygon([pt(-w*.5,0),pt(-w*.5,d),pt(w*.5,d),pt(w*.5,0)]).difference(lake)
    exclusion.append(outline)
    lid('paving',outline,.055)
    for sign in (-1,1):
        u=sign*(w*.5-1.8)
        for j in (-1,1):
            bar('shade',pt(u+j*.39,.3),pt(u+j*.39,d-.36),.058,.12,0)
        if w>15:
            if d>7:
                block('sand',*pt(u-1.7*sign,2.8),.08,1.35,1.35,.56,theta)
                oval('hedge',*pt(u-1.7*sign,2.8),.96,1.79,1.79,1.26,9,4)
                obstacle(*pt(u-1.7*sign,2.8),1.42,1.42,1.6,theta)
            for j in range(lanes):
                xx,zz=pt(u-sign*j*2,d-1.16)
                post('silver',xx,zz,.08,.092,.91,8)
                post('dark',xx,zz,.78,.094,.082,8)
                obstacle(xx,zz,.16,.16,.98)
    for v in np.arange(4.2,d,5.4):
        bar('mortar',pt(-w*.5,v),pt(w*.5,v),.058,.245,0)

def vestibule(x,z,t,labeltext,wide=11,h=6):
    def at(u,v):return x+u*cos(t)-v*sin(t),z+u*sin(t)+v*cos(t)
    def b(m,u,v,y,w,d,h):block(m,*at(u,v),y,w,d,h,t,True)
    b('dark',0,.38,.06,wide,.92,4.5)
    for j in range(6):
        u=wide*((j+.5)/6-.5)
        b('pane' if j%2 else 'glass',u,.836,.23,wide/6-.073,.12,3.48)
        b('silver',u-wide/12,.924,.21,.074,.1,3.59)
        if j in (2,3):b('silver',(.21 if j==3 else -.21),1.,.83,.043,.06,1.23)
    for q in [-1,1]:
        b('cream',q*(wide*.5+.4),.66,.03,.91,1.69,h)
        obstacle(*at(q*(wide*.5+.4),.66),.94,1.68,h,t)
    b('fins',0,1.48,3.88,wide+2.64,3.12,.31)
    b('slate',0,1.52,4.17,wide+2.82,3.23,.09)
    b('mortar',0,.25,h-1.54,wide+1.84,1.1,1.62)
    b('cream',0,.33,h,wide+2.25,1.31,.17)
    label('ink',labeltext,*at(0,.85),h-.78,min(.883,wide/(1.4*len(labeltext))),angle=t,depth=.014)
    obstacle(*at(0,.5),wide,1.04,h,t)
    for j in range(2):b('concrete',0,1.49-j*.21,.06+j*.085,wide+1.44,2.77-j*.45,.087)

def residence(name,p):
    """Add a shaded entry to the long side, a roof stair core and a footpath."""
    long=[]
    for a,b in pairs(list(p.exterior.coords)[:-1]):
        if math.dist(a,b)>=70:long.append((a,b))
    if not long:return
    a,b=max(long,key=lambda ab:(math.dist(*ab)+(ab[1][1]+ab[0][1])*.1))
    t=atan2(b[1]-a[1],b[0]-a[0]);x,z=step(a,b,.65)
    if p.contains(Point(x-sin(t),z+cos(t))):t+=pi
    vestibule(x,z,t,name,wide=8.25,h=5.78)
    apron(x,z,t,11.8,7.2,0)
    number=int(''.join(v for v in name if v.isdecimal()))
    code=('zhengmao' if number>=10 else 'fenghua')+'-'+str(number)
    site['markers'].append(dict(id=code,name=name,description='宿舍楼 · 入口位置推估',
       p=[x-sin(t)*12.4,1.78,z+cos(t)*12.4],target=[x,4.73,z],at=[x,z],
       kind='residence',fov=62))
    exclusion.append(sh.affinity.rotate(centerRect(x-sin(t)*9,z+cos(t)*9,10,12),t,use_radians=True))
    b1=Point(x-sin(t)*6.32,z+cos(t)*6.32)
    path=LineString([(b1.x+cos(t)*d,b1.y+sin(t)*d)for d in [-29,34]])
    strip=path.buffer(1.32,quad_segs=4)
    lid('path',strip,.048)
    exclusion.append(strip)
    bx,bz=x+sin(t)*6,z-cos(t)*6
    block('cream',bx,bz,22.8,6.48,5.88,2.02,t)
    block('tile',bx,bz,24.78,7.2,6.34,.29,t)
    for j in (-1,0,1):
        block('slate',bx+j*1.67*cos(t)-2.98*sin(t),bz+j*1.67*sin(t)+2.98*cos(t),23.39,1.14,.1,.75,t)
    for a,b in long:
        ang=atan2(b[1]-a[1],b[0]-a[0])
        xx,zz=step(a,b,.5)
        if p.contains(Point(xx-sin(ang),zz+cos(ang))):ang+=pi
        # Small vents, horizontal reveals and rust-coloured stair screens.
        for side in (.086,.91):
            x1,z1=step(a,b,side)
            for j in range(9):
                r=(j-4)*.43
                block('copper',x1+r*cos(ang)-sin(ang)*.98,z1+r*sin(ang)+cos(ang)*.98,.29,.18,.44,21.2,ang)
        for side in (.21,.49,.78):
            x1,z1=step(a,b,side)
            for j in range(6):
                xx=x1-sin(ang)*.84;zz=z1+cos(ang)*.84
                block('fins',xx,zz,.83+j*3.52,1.31,.45,.59,ang)
                panel('shade',xx-sin(ang)*.24,zz+cos(ang)*.24,.934+j*3.52,1.15,.38,ang)

def axis_wings(a,c,zz,depth,top):
    """Side wall recesses and secondary ribs at the ends of the two main teaching wings."""
    for xx,rot in [(a,pi/2),(c,-pi/2)]:
        xx+=sin(rot)*.04
        def pt(u,v):return xx-sin(rot)*v,zz+sin(rot)*u
        for u in [-.34,-.24,-.10,.10,.24,.34]:
            for k in range(5):
                block('pane',*pt(u*depth,.781),k*4.36+1.17,1.6,.13,2.83,rot)
                block('steel',*pt(u*depth,.886),k*4.36+2.96,1.64,.09,.115,rot)
                if abs(u)==.34:block('sand',*pt(u*depth,.966),k*4.36+.15,2.21,.21,1.1,rot)
        for u in [-.44,-.296,0,.296,.44]:
            block('cream',*pt(u*depth,.82),.11,.59,.78,top-3.7,rot)
        for k in range(1,5):
            block('mortar',*pt(0,.773),k*4.36,depth,.32,.14,rot)
        block('trim',*pt(0,.88),top-3.71,depth+.42,.71,.32,rot,True)
        for n in range(-3,4):
            block('steel',*pt(n*2.7,.757),top-3.35,.097,.32,3.21,rot)

def gardens():
    section('09 Park/门前广场与支路')
    # Paved approaches to Lianxi, Sanshi and the main administrative building.
    for x,z,a,w,d in [(-99,357,-pi/2,43,38),(95.5,355,pi/2,42,34),
         (-266,358,-pi/2,32,30),(-194,343,pi,26,31),(-194,373,0,23,31),
         (319,-40,0,36,24),(-357,-9,.52,20,20),(-53,-396,0,29,22),
         (-54,-465,pi,25,20),(-218,-449,0,63,35),(496,-408,0,28,19),
         (234,391,0,49,19),(286,359,-pi/2,23,28),(234,326,pi,40,17),
         (181,359,pi/2,22,10),(-600,296,0,29,14)]:
        apron(x,z,a,w,d,3)
    for x,z,w,d in [(11,-190,19,13),(126,115,52,16),(-192,17,37,19),(302,207,109,6),
                (-405,255,27,18),(394,-35,9,39),(383,303,5,167),(448,407,142,7),
                (318,365,5,89),(68,-521,11,145)]:
        p=centerRect(x,z,w,d).difference(lake)
        lid('path',p,.038);exclusion.append(p)
    for path,w in [
      ([(-215,-391),(-220,-359),(-177,-341),(-109,-344)],3.6),
      ([(-174,-322),(-171,-265),(-174,-231)],3.2),
      ([(-206,382),(-227,358),(-233,307)],4.2),
      ([(271,93),(304,114),(329,110),(351,107),(381,83)],3),
      ([(-42,-94),(-20,-123),(-23,-152),(-20,-207),(-11,-255),(-25,-302),(-17,-354)],3.2),
      ([(164,-20),(169,-114),(153,-169),(158,-195)],4.2),
      ([(61,179),(82,165),(81,138),(67,114),(71,82)],3.55),
      ([(-153,-88),(-187,-35),(-178,-7)],4.8),
      ([(-280,-27),(-309,-21),(-336,2),(-344,17)],3.1),
      ([(-554,292),(-577,310),(-612,307),(-662,292)],4),
      ([(-508,345),(-524,337),(-533,304),(-557,269),(-560,242)],3.8),
      ([(381,85),(379,122),(374,213),(379,269)],3.1),
      ([(386,54),(421,56),(453,57),(471,57),(496,62)],4.78),
      ([(269,-41),(270,-208),(266,-250)],3.47)]:
        p=LineString(path).buffer(w*.5,quad_segs=3).difference(lake)
        lid('path',p,.046)
        exclusion.append(p)
        site['roads'].append(['walk'+str(len(site['roads'])),w,path,'footway'])
    # Forecourt and classroom entrance drives.
    for x in (-79,76):
        lid('paving',centerRect(x,226,17,35),.079)
        exclusion.append(centerRect(x,226,17,35))
    for x in (-39,40):
        for z in [261,291]:
            lid('path',centerRect(x,z,36,2.5),.064)
    for j in [-1,1]:
        for x in [j*86,j*92]:
            for z in [332,378]:
                post('trim',x,z,.06,.35,3.24,8,.22)
                oval('lamp',x,z,3.55,.75,.75,.72,8)
                obstacle(x,z,.65,.65,3.89)
    # North entrance walk. Low planters define pedestrian space on both sides.
    for j in [-1,1]:
        rowX=68+j*14.6
        block('concrete',rowX,-632,.061,2.75,22,.42)
        block('shrub',rowX,-632,.46,2.53,21.5,.78)
        obstacle(rowX,-632,2.8,22,1.25)
    lid('paving',centerRect(68,-626,49,45),.069)
    exclusion.append(centerRect(68,-626,49,51))
