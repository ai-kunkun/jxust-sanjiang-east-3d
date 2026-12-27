"""Lakeshores, transport network, landscape planting and playfields."""
from geometry import *

lake=poly(1491875290)
campus=poly(637743987)
site['boundary']=rings(campus)[0]
site['water']=[rings(p) for p in pieces(lake)]
exclusion=[]
def roadWidth(i,w):
    if i in (1491818557,1491818559,1491818549,1491818551,1491818552,1491818553):return 12
    if i in (1491818568,1491818569):return 10.6
    return dict(residential=8,service=5,footway=3.6,path=2.6)[w['highway']]

# x,z, direction in radians, span, width, rise. The western arch is modelled
# separately from the low vehicular spans. Heights are interpolated in JS.
bridges=[
 ('金环北桥',25,-363.25,.021,21,13.5,.42),
 ('金色东桥',107.1,-6.75,-.022,28,15,.62),
 ('金缘西桥',-65,141,pi/2,20,14,.4),
 ('金缘东桥',55.5,140,pi/2,23,14,.5),
 ('西岸拱桥',-94.3,115.2,.036,26,4.6,3.42),
 ('文山步桥',-140.85,141.4,pi/2,18,4,1.24),
 ('文山西步桥',-233.4,166.6,0,17,4,.66),
 ('东岸步桥',91.2,106.2,-.57,23,4.2,.23),
 ('文化长廊桥',-5.3,151.4,pi/2,26,40,.16),
 ('梅园桥',12.8,-522.8,-.76,19,3.5,.94),
 ('湖心栈道',-264.47,245.84,1.29,39.2,3.6,.1)]
def bridge(name,x,z,a,span,w,rise):
    section('04 Bridges/'+name)
    site['bridges'].append([name,x,z,a,span,w,rise])
    count=32 if rise>=1 else 18
    def pt(u,v):return x+cos(a)*u-sin(a)*v,z+sin(a)*u+cos(a)*v
    def deck(u):return .108+rise*max(0.,cos(pi*u/span))**1.48
    def soffit(u):
        if rise>2:return min(deck(u)-.31,-.55+3.55*sqrt(max(0,1-(u/4.6)**2))) if abs(u)<4.6 else -1.2
        return deck(u)-.48 if abs(u)<span*.39 else -1.
    for i in range(count):
        lo,hi=[span*(t/count-.5)for t in (i,i+1)]
        y0,y1=deck(lo),deck(hi)
        def top(m,v,b,dy=0):
            face(m,[(*pt(lo,b),y0+dy),(*pt(hi,b),y1+dy),(*pt(hi,v),y1+dy),(*pt(lo,v),y0+dy)])
        top('asphalt' if 8<w<30 else 'paving',-w/2,w/2)
        if 8<w<30:
            top('paint',-.065,.065,.016)
            for sign in (-1,1):
                top('concrete',min((w/2-1.5)*sign,w/2*sign),max((w/2-1.5)*sign,w/2*sign),.03)
        if w>30:
            for off in (-13,13):top('stripe',off-.6,off+.6,.015)
        for sign in (-1,1):
            v=w*.5*sign
            cycle=[(*pt(lo,v),soffit(lo)),(*pt(hi,v),soffit(hi)),(*pt(hi,v),y1),(*pt(lo,v),y0)]
            face('ivory' if rise>1.1 else 'mortar',cycle[::sign])
            if rise>2 and abs(lo)<5:segment('fins',cycle[0],cycle[1],.115,6)
            off=v-.12*sign
            if i%2==0 or w>7:
                t,k=pt(lo,off)
                block('rail',t,k,y0,.098,.098,1.09)
            for level in (.19,.76,1.08):
                segment('rail',(*pt(lo,off),y0+level),(*pt(hi,off),y1+level),.042,4)
            if w<6 and i%2==0:
                for d in (0,.2):
                    t,k=pt(lo+d,off)
                    block('rail',t,k,deck(lo+d)+.19,.026,.026,.57)
    for side in [-1,1]:
        xx,zz=pt(span*.5,side*(w/2-.12))
        block('rail',xx,zz,.1,.13,.13,1.1)
        for end in (-1,1):
            xx,zz=pt(end*(span/2+.2),side*(w/2-.12))
            block('concrete',xx,zz,.06,.46,.46,1.08)
            block('trim',xx,zz,1.14,.56,.56,.12)
    return sh.affinity.rotate(centerRect(x,z,span-.025,w+.12),a,use_radians=True)

def landscape():
    section('01 Land/地形与水岸')
    ground=rect(-4800,-4800,4800,4800)
    lid('green',ground.difference(lake.buffer(.3)),0)
    lid('grass',campus.difference(lake.buffer(.30)),.008)
    lid('earth',lake.buffer(.32).difference(lake),.015)
    sides('earth',lake,-1.35,.017)
    lid('water',lake,-.68)
    # The river beyond Linjiang Avenue is scenic context.
    stream=json.loads((ROOT/'data/river.json').read_text())
    river=unary_union([LineString(t['p']) for t in stream.values()]).intersection(rect(-2320,-2100,2170,1660))
    bank=river.buffer(89,quad_segs=5).simplify(1.4)
    lid('earth',bank.buffer(7).difference(bank),.017)
    lid('river',bank,.02)
    for ident in [1492119684,1492227852]:lid('river',poly(ident),.02)
    exclusion.append(bank.buffer(4))
    exclusion.extend([lake.buffer(2.1)])
    missing=unary_union([bridge(*args) for args in bridges])
    section('02 Circulation/车行道与步道')
    routes=[]
    for i,w in ways.items():
        if 'highway' not in w or w.get('area'):continue
        path=w['p']
        if w.get('context'):
            grid=LineString(path).intersection(rect(-1810,-1370,1810,1460)).simplify(.83)
            width={'primary':10.1,'secondary':8.4,'tertiary':6.4}[w['highway']]
            for line in (grid.geoms if grid.geom_type=='MultiLineString' else [grid]):
                if line.is_empty or line.length<2:continue
                routes.append((i,'residential',list(line.coords),width))
            continue
        if i==1491875291:path=path[:4]+[[-107,114.8]]+path[5:]
        if i==1492523279:path=[[-234,270],[-256,265.5],[-259.12,264.8],[-270.1,227],[-293,226]]
        routes.append((i,w['highway'],path,roadWidth(i,w)))
    for i,p,w in [
        ('s-link1',[[54,417],[55,456],[55,477]],12.4),
        ('s-link2',[[-53,427],[-52,452],[-53,475]],12.4),
        ('s-link3',[[-359,422],[-359,457]],9.2),
        ('s-link4',[[-461,423],[-461,455]],7.2),
        ('e-link',[[533,-6],[573,-6]],12.2),
        ('n-link1',[[58,-619],[58,-690]],8),
        ('n-link2',[[78,-619],[78,-693]],8),
        ('south-axis',[[-3,213],[-3,76]],20),
        ('east-yard',[[186,-295],[174,-133],[170,-17]],4),
        ('labs',[[271,54],[388,54]],4),
        ('athletics',[[263,240],[395,245]],5),
        ('arts',[[-225,-450],[-211,-346],[-190,-279],[-153,-263]],7),
        ('canteen',[[-344,-20],[-260,-55]],6),
        ('garden',[[0,-91],[13,-151],[7,-200]],4),
        ('pond',[[0,-153],[57,-151],[136,-160]],3.4),
        ('lab-avenue',[[-165,291],[-161,333]],5),
        ('commons',[[-286,-11],[-360,-47],[-404,-115]],6),
        ('fitness',[[340,101],[346,124]],4),
        ('plaza',[[-86,228.7],[83,228.7]],9.6)]:
        routes.append((i,'residential' if w>=7 and i!='south-axis' else 'footway',p,w))
    roads,walks=[],[]
    for i,kind,path,w in routes:
        line=LineString(path)
        shape=line.buffer(w/2,quad_segs=3,join_style='round')
        site['roads'].append([i,w,path,kind])
        if i in ('south-axis','plaza'):continue
        (walks if kind in ('path','footway') else roads).append(shape)
        if w>=8:
            for a,b in zip(path,path[1:]):
                length=math.dist(a,b)
                if length<12:continue
                for j in range(int(length/10)):
                    start=step(a,b,(j*10+3)/length)
                    end=step(a,b,(j*10+7)/length)
                    if not missing.intersects(Point(start)):bar('paint',start,end,.074,.135,0)
        if w>=7 and isinstance(i,int) and not ways[i].get('context'):
            for n in range(17,int(line.length),34):
                x,z=line.interpolate(n).coords[0];a,b=line.interpolate(n+.5).coords[0]
                k=1 if (n//34)%2 else -1
                L=hypot(a-x,b-z) or .1
                u,v=x-k*(w/2+1.25)*(b-z)/L,z+k*(w/2+1.25)*(a-x)/L
                if not lake.intersects(Point(u,v)) and abs(u)>32 and campus.contains(Point(u,v)):
                    site['lights'].append([u,v,atan2(z-v,x-u)])
    motor=unary_union(roads)
    walks=unary_union(walks)
    curb=motor.buffer(2.6,quad_segs=2).simplify(.17)
    exclusion.extend([curb,walks])
    lid('asphalt',motor.difference(missing),.061)
    lid('concrete',curb.difference(motor.union(missing)).difference(lake),.059)
    lid('path',walks.difference(missing).difference(lake),.043)
    for sign in [-1,1]:
        for k in range(-5,6):
            block('paint',sign*54+k*.78,429,.084,.38,4.3,0)
            block('paint',sign*43,305+k*.91,.084,5,.44,0)
            block('paint',sign*71,228+k*.84,.084,4.3,.42,0)
    # Library ring, university park and the principal roundabout
    for x,z,r in [(0,0,79.3),(68,-364,13),(10,-150,27)]:
        p=Point(x,z).buffer(r,quad_segs=32)
        lid('paving',p,.068)
        annulus('mortar',x,z,.078,r-2,r-2.65,112)
        exclusion.append(p)
        site['plots'].append([x,z,r])
    section('01 Land/冶金大道与主广场')
    south=rect(-47.5,310,47.5,450)
    avenue=rect(-26,235,21,299)
    square=Point(-4.77,227.17).buffer(33.2,quad_segs=24).union(rect(-83,223.9,84,233.5))
    hall=rect(-24,77,14,220)
    plazas=unary_union([south,avenue,square,hall]).difference(missing)
    lid('paving',plazas,.092)
    exclusion.append(plazas)
    for x in [-46,-26,-6,6,26,46]:
        block('stripe',x,426,.103,1.04,47,0)
    for z in [405,447]:
        block('stripe',0,z,.106,94,.49,0)
    for x in [-36,-21,21,36]:
        block('pale',x,351,.104,2,81,0)
    for x in [-22,-7,2,17]:
        block('mortar',x,272,.11,.6,51,0)
    for x in [-17.8,7.8]:
        for z in [106,181]:block('stripe',x,z,.126,1.08,55,0)
    for z in [82,94,111,125,134,169,182,195]:
        block('mortar',-5,z,.132,38,.52,0)
    for x in [-13.5,13.5]:
        for z in [331.5,370.5]:
            block('lawn',x,z,.106,25,36,.086)
    block('stripe',0,351,.12,1.6,78,0)
    block('stripe',0,351,.13,52,1.55,0)
    for x in (-37.3,37.3):
        for z in [318,330,342,354,366,378,390]:
            block('mortar',x,z,.1,15.6,2.1,.22)
            block('hedge',x,z,.32,15,1.8,.31)
            for xi in [-6.2,-4.25,-2,0,2,4.25,6.2]:
                oval('hedge' if xi%2==0 else 'shrub',x+xi,z,.55,2.58,1.63,.58,6,3)
    for x in [-39,30]:
        for z in [92,112,175,192,253,281]:
            block('lawn',x,z,.009,16,11,0)
    # Pool insert on the library approach, stairs on both sides.
    for x,z in [(68,-364),(10,-150)]:
        annulus('granite',x,z,.134,9.5,8.9)
    for i in (1491818549,1491818551,1491818557,1491818559,1491818569,1491818568,1491818561):
        path=ways[i]['p'];w=roadWidth(i,ways[i])
        for a,b in zip(path,path[1:]):
            if math.dist(a,b)<14:continue
            t=atan2(b[1]-a[1],b[0]-a[0])
            for s in (-1,1):
                x,z=-sin(t)*(w/2-.27)*s,cos(t)*(w/2-.27)*s
                bar('paint',(a[0]+x,a[1]+z),(b[0]+x,b[1]+z),.079,.096,0)


def stadium():
    section("07 Sport/标准田径场")
    x,z=445.8,307.4
    straight=84.4
    spine=LineString([(x,z-straight/2),(x,z+straight/2)])
    def ovalPath(r):return spine.buffer(r,quad_segs=24)
    exclusion.append(ovalPath(50))
    field=ovalPath(36.5)
    lid('track',ovalPath(46.36),.13)
    lid('field',field,.148)
    site['courts'].append(['track',rings(ovalPath(46.36))[0]])
    for i in range(9):
        r=36.5+i*1.22
        lid('paint',ovalPath(r+.066).difference(ovalPath(r-.066)),.163)
        if i<8:
            t=-.209*i
            bar('paint',(x+r*cos(t),z-42.2+r*sin(t)),(x+(r+1.22)*cos(t),z-42.2+(r+1.22)*sin(t)),.166,.14,0)
    block('paint',x-41.4,z+42,.17,9.69,.18,0)
    for i in range(-4,5,2):block('mow',x,z+i*10.5,.159,67.9,10.5,0)
    block('paint',x,z,.177,68.3,.17,0)
    annulus('paint',x,z,.178,9.29,9.12,56)
    post('white',x,z,.166,.22,.02)
    for s in (-1,1):
        block('paint',x+s*34,z,.178,.17,105,0)
        block('paint',x,z+s*52.5,.18,68.08,.17,0)
        for d,w in [(16.5,40.3),(5.5,18.32)]:
            block('paint',x,z+s*(52.5-d),.18,w,.17,0)
            for k in (-1,1):block('paint',x+k*w/2,z+s*(52.5-d/2),.18,.17,d,0)
        post('paint',x,z+s*41.5,.183,.22,.02,8)
        for i in range(18):
            a,b=[(1.024-t*2.048/18)for t in (i,i+1)]
            bar('paint',(x+9.15*sin(a),z+s*(41.5-9.15*cos(a))),(x+9.15*sin(b),z+s*(41.5-9.15*cos(b))),.197,.15,0)
        for k in (-1,1):
            post('white',x+k*3.66,z+s*52.5,.17,.082,2.44)
            obstacle(x+k*3.66,z+s*52.5,.17,.17,2.61)
            segment('white',(x+k*3.66,z+s*52.5,2.6),(x+k*3.66,z+s*54,.18),.028,5)
        block('white',x,z+s*52.5,2.53,7.44,.15,.14)
        for i in range(23):
            segment('fins',(x+(i-11)*.328,z+s*52.5,2.55),(x+(i-11)*.328,z+s*54,.18),.014,3)
    # Seating and roof on the west side of the track
    for i in range(12):
        xx=x-49-i*.77
        block('concrete',xx,z,0,.8,75,(i+1)*.39)
        for j in range(5):block('blue' if j%2 else 'glass',xx,z+(j-2)*14.8,(i+1)*.39,.55,13.4,.31)
    site['steps'].append([x-48.6,z,pi*-.5,75,9.4,4.83,.12])
    for dz in [-35,-18,0,18,35]:
        post('ivory',x-59,z+dz,0,.19,10.6)
        obstacle(x-59,z+dz,.4,.4,10.8)
        segment('silver',(x-59,z+dz,7),(x-51,z+dz,10.8),.14)
    block('ivory',x-55,z,10.6,12,76,.26,base=True)
    obstacle(x-55,z,12,76,10.86,lo=10.6)
    for dx in [-56,56]:
        for dz in [-72,-40 if dx<0 else 0,72]:
            post('steel',x+dx,z+dz,.01,.27,23,7,.16)
            block('ivory',x+dx,z+dz,23,.44,5,2)
            for i in range(-2,3):block('lamp',x+dx-math.copysign(.26,dx),z+dz+i*.95,23.1,.23,.8,1.59)
            obstacle(x+dx,z+dz,.6,.6,24)
    for k,w in ways.items():
        if w.get('sport')!='basketball':continue
        p=poly(k)
        cx,cz=p.centroid.coords[0]
        t=.492 if cx<0 else .012
        court(cx,cz,t,'basketball',k)
    for j in range(4):
        for k in range(2):court(276+j*27,227+k*36,0,'tennis' if k==0 else 'volleyball',k*4+j)

def court(x,z,a,sport,num):
    section('07 Sport/球场 '+sport)
    def loc(u,v):return x+cos(a)*u-sin(a)*v,z+sin(a)*u+cos(a)*v
    def plane(m,u,v,w,d,y=.16):block(m,*loc(u,v),y,w,d,0,a)
    w,d=(15,28) if sport=='basketball' else (11,23.8) if sport=='tennis' else (9,18)
    p=sh.affinity.rotate(centerRect(x,z,w+2,d+1.3),a,use_radians=True)
    exclusion.append(p)
    site['courts'].append([sport,rings(p)[0]])
    plane('court'if num%3 else 'tennis',0,0,w+2,d+1.3,.129)
    plane('paint',0,0,w,.089)
    for sign in (-1,1):
        plane('paint',sign*w/2,0,.077,d)
        plane('paint',0,sign*d/2,w,.077)
    if sport=='basketball':
        annulus('paint',x,z,.162,1.86,1.77,28)
        for s in (-1,1):
            plane('terracotta',0,s*11.1,4.9,5.8,.14)
            plane('paint',0,s*8.2,4.94,.085)
            px,pz=loc(0,s*8.2)
            annulus('paint',px,pz,.162,1.83,1.75,24)
            for k in (-1,1):plane('paint',k*2.45,s*11.1,.069,5.84)
            for j in range(22):
                v0,v1=[k*pi/22 for k in (j,j+1)]
                bar('paint',loc(6.64*cos(v0),s*(12.4-6.64*sin(v0))),loc(6.64*cos(v1),s*(12.4-6.64*sin(v1))),.164,.083,0)
            px,pz=loc(0,s*14.34)
            post('blue',px,pz,.15,.105,3.42,6)
            obstacle(px,pz,.24,.24,3.8)
            bar('blue',(px,pz),loc(0,s*12.92),3.4,.12,.16)
            block('ivory',*loc(0,s*12.91),3,1.72,.096,1.04,a)
            annulus('tangerine',*loc(0,s*12.56),3.19,.273,.223,15)
    else:
        plane('paint',0,0,.065,d*.6)
        for s in (-1,1):
            plane('paint',0,s*d*.26,w,.066)
            post('dark',*loc(s*(w/2+.18),0),.11,.064,1.35,5)
        block('trim',x,z,1.39,w+.4,.068,.064,a)
        for i in range(5):block('rail',x,z,.37+i*.2,w+.4,.016,.024,a)
        obstacle(x,z,w+.36,.11,1.52,a)
def furniture():
    section('09 Park/路灯')
    for sx in [-1,1]:
        for z in (317,341,365,389,419):
            site['lights'].append([sx*45,z,pi if sx==1 else 0])
    for x,z,a in site['lights']:
        # Radius and cap are simplified for distant lampposts.
        post('steel',x,z,.02,.105,6.9,5,.066)
        block('dark',x,z,.03,.32,.32,.48)
        lx=x+cos(a)*1.12;lz=z+sin(a)*1.12
        segment('steel',(x,z,6.7),(lx,lz,7.07),.057,4)
        block('silver',lx,lz,7,.91,.37,.13,a)
        block('lamp',lx,lz,6.9,.73,.32,.1,a,True)
    section('09 Park/东湖 · 傍水灯柱')
    for u,v,y,h,w in [(94.33,106.52,.284,8.91,.61),(74.3,105.5,.108,4.52,.298),
                      (87.8,95.4,.108,4.04,.274),(98.55,88.86,.122,4.48,.27),
                      (108.17,92.46,.122,4.55,.28),(31.29,97.3,.122,4.68,.266)]:
        post('rail',u,v,y,.195,.49,10,.151)
        post('dark',u,v,y+.466,.105,h-.43-w*1.63,9,.078)
        post('rail',u,v,y+h-w*1.796,w*.348,w*.367,10,w*.608)
        post('lamp',u,v,y+h-w*1.446,w*.648,w*1.406,16,w)
        post('dark',u,v,y+h-w*.043,w*1.02,.085,16,w*.91)
        site.setdefault('lanterns',[]).append([u,v,y+h-w*.734])
        obstacle(u,v,.34,.34,h+y)
    section('09 Park/座椅与花坛')
    for x,z,ang in [(x,z,pi/2) for x in (-29,21) for z in (92,110,180,198,263,290)]+[(x,z,0) for z in (311,391) for x in (-32,32)]+[(78.51*cos(a),78.51*sin(a),a+pi/2) for a in [i*tau/22 for i in range(22)] if min(abs(cos(a)),abs(sin(a)))>.32]:
        for d in [-.24,-.08,.08,.24]:
            block('wood',x-sin(ang)*d,z+cos(ang)*d,.48,2.4,.134,.084,ang)
        for k in (-.91,.91):block('rail',x+k*cos(ang),z+k*sin(ang),.057,.135,.57,.43,ang)
        obstacle(x,z,2.4,.63,.63,ang)
    # A modern abstract metallic figure marks the northern roundabout.
    section('09 Park/冶金女神 · 示意')
    post('granite',68,-364,.14,6.4,.75,32)
    post('mortar',68,-364,.89,3.6,2.1,24,3.1)
    for j in range(19):
        a=j*tau/19
        m='silver' if j%3 else 'fins'
        def p(t,h):return 68+cos(a+t)*h,-364+sin(a+t)*h
        segment(m,(*p(0,2.83),2.89),(*p(1.9,.72),7.48),.47,5,.25)
        segment(m,(*p(1.9,.72),7.48),(*p(3.5,1.13),9.5),.24,4,.34)
    oval('silver',68,-364,10.97,1.5,1.57,2.19,12)
    for i in (-1,1):
        segment('silver',(68+i*.85,-364,9.62),(68+i*2.55,-364,11),.36,6,.28)
        segment('silver',(68+i*2.55,-364,11),(68+i*2.08,-364.3,13.63),.28,6,.15)
    obstacle(68,-364,8,8,14)
def plant():
    """Rows along paths, screened clusters and a separate near-axis planting plan."""
    r=random.Random(1958)
    other=unary_union(exclusion).buffer(.71,quad_segs=2)
    sh.prepare(other);sh.prepare(campus)
    table=defaultdict(list)
    from groves import reserved
    def add(x,z,h,kind=0,force=False):
        if reserved(x,z):return
        if not force and (not sh.contains_xy(campus,x,z) or sh.contains_xy(other,x,z)):return
        if -84<x<-27 and 60<z<139 and h>4.6:return
        if 101<x<123 and -119<z<-81:return
        if 52<x<95 and -89<z<-28:
            if h>7.4:return
            h*=.74
        if -145<x<-77 and 119<z<173:return
        if 191<x<265 and 379<z<452:return
        if 277<x<330 and 201<z<223:return
        if 372<x<437 and 54<z<65:return
        if 52<x<86 and -663<z<-593:return
        if -267<x<-228 and 314<z<381:return
        if -264<x<-173 and 316<z<350:return
        if not force and abs(x+2)<46 and z>53:return
        if 54<z<273 and abs(x)<72 and h>9:h*=.81
        i,j=int(x//6),int(z//6)
        radius=2.46 if kind!=2 else 1.63
        for ii in range(i-1,i+2):
            for jj in range(j-1,j+2):
                if any((u-x)**2+(v-z)**2<(radius+d)**2 for u,v,d in table[ii,jj]):return
        table[i,j].append([x,z,radius])
        site['trees'].append([round(x,2),round(z,2),round(h,2),kind,r.randrange(100000)])
    for sign in [-1,1]:
        for z in range(317,395,12):
            add(sign*32,z,5.8+r.random()*1.71,2,True)
            add(sign*43.2,z,5.2+r.random()*1.5,0,True)
        for z in range(97,296,11):
            if sign>0 and z in (97,108):continue
            if not (128<z<163 or 198<z<253):
                add(sign*29-3,z,r.uniform(7.2,9),2,True)
                add(sign*42-3,z,r.uniform(5.4,8.5),0,True)
        for x in (12.8,19.5,26.2,33.4):add(x*sign,395.6,r.uniform(3.02,3.62),0,True)
        for z in range(318,395,9):add(65*sign,z,r.uniform(6.9,9.6),0)
    for i,w,p,kind in site['roads']:
        line=LineString(p)
        if kind=='path' or (i in ways and ways[i].get('context')):continue
        for d in np.arange(4,line.length-.5,10.5 if w>=6 else 16):
            x,z=line.interpolate(d).coords[0]
            u,v=line.interpolate(d+.5).coords[0]
            ang=atan2(v-z,u-x)
            for side in [-1,1]:
                ofs=side*(w/2+(4.57 if w>=5 else 2.9)+r.random()*.5)
                add(x-sin(ang)*ofs,z+cos(ang)*ofs,r.uniform(5.9,10.16),r.choices([0,1,2,3],[64,21,3,12])[0])
    for i in range(3300):
        x,z=r.uniform(-816,539),r.uniform(-750,424)
        if x>255 and 95<z<406 or x>350 and z< -393:continue
        if (x-225)**2+(z-359)**2<65**2 or (x-68)**2+(z+612)**2<37**2:continue
        if z>57 and abs(x)<69:continue
        add(x,z,r.uniform(4.8,12.5),r.choices([0,1,2,3],[60,18,1,21])[0])
    for i in range(470):
        x,z=lake.exterior.interpolate(r.random(),normalized=True).coords[0]
        add(x+r.uniform(-11,11),z+r.uniform(-11,11),r.uniform(5.6,9.9),r.choice([0,1,3]))
    for i in range(0,116):
        t=tau*i/116
        x,z=97.9*cos(t)-2.9,97.9*sin(t)-4
        if abs(x)>27 and abs(z)>14:add(x,z,r.uniform(5.5,8.25),0)
    site['trees']=[p for p in site['trees'] if not any(math.hypot(p[0]-u,p[1]-v)<1.9 for u,v,_ in site['lights'])]

    # Keep the low bank facing the SE pond open, as in PHOTO-03.
    # Apply pruning at the end to avoid changing the seed sequence elsewhere.
    site['trees']=[p for p in site['trees'] if not (68<p[0]<118 and 66<p[1]<130)]
    for p in site['trees']:
        if 38<p[0]<69 and 62<p[1]<137:
            p[2]=round(p[2]*.64,2)

def ranges():
    """Context ridgelines. They are atmospheric scenery, not a DEM."""
    section('10 Context/赣南丘陵 · 示意')
    for k,(rad,h,m) in enumerate([(2070,35,'hill'),(2360,57,'skyHill'),(2720,76,'skyHill')]):
        def position(i,j):
            t=(i%384)*tau/384
            a=t+k*1.5
            height=h*(.85+.24*cos(5*a)+.27*sin(8*a)+.1*sin(26*t+1.3)+.065*sin(58*t))
            height+=2.6*sin(t*124+1.44*k)+1.22*cos(t*179+1.97*k)
            r=rad+110*cos(9*a)+42*sin(17*a)+j*270
            return r*cos(t),r*sin(t),height if j==0 else -.8 if j<0 else -.6
        for j in (-1,0):
            for i in range(384):
                face(m,[position(i,j),position(i+1,j),position(i+1,j+1)])
                face(m,[position(i,j),position(i+1,j+1),position(i,j+1)])
