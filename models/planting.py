"""Planting pockets and revetments based on the south axis and west bridge views."""
from geometry import *
from landscape import campus, lake, bridges, exclusion

def garden():
    r=random.Random(230509)
    site['cover']=[]
    def shrub(x,z,h,width,kind=0,base=.01):
        # Rounded broadleaf, flowering shrub, reeds or mowing grass.
        site['cover'].append([round(x,2),round(z,2),round(h,2),round(width,2),kind,round(base,2)])
    def row(a,b,n,h,w,kind=0,base=.03,spread=.1):
        for i in range(n):
            x,z=step(a,b,(i+.5)/n)
            shrub(x+r.uniform(-spread,spread),z+r.uniform(-spread,spread),h*r.uniform(.75,1.2),r.uniform(.9,1.23)*w,kind,base)

    section('09 Park/南门庭院与轴线')
    for x in (-1,1):
        # A planted edge in front, lower so the lettering and railings remain visible.
        row((x*39,402.3),(x*.05,402.3),57,.57,1.21,0,.145,.25)
        row((x*39,403.4),(x*.05,403.4),70,.36,.97,3,.216,.21)
        row((x*39,399.6),(x*8.5,399.6),35,.86,1.5,0,.13,.26)
        row((x*39,397.1),(x*8.5,397.1),24,.7,1.7,1,.1,.16)
        for z in range(318,395,12):
            row((x*30.5,z),(x*44.6,z),16,.42,1.44,0 if z%24 else 1,.37,.37)
        # Planted strips either side of the approach to the teaching buildings.
        for z in (266,284):
            for j in (0,1):
                a=x*(32+j*15)-3
                block('mortar',a,z,.02,11.6,14,.13)
                block('lawn',a,z,.15,11.1,13.5,.08)
                row((a-5.4,z+5.9),(a+5.4,z+5.9),10,.64,1.8,j,.15)
                row((a-5.4,z-5.9),(a+5.4,z-5.9),10,.72,1.7,0,.15)
        for z in (83,114,179,202):
            row((x*29-3,z),(x*50-3,z),17,.79,1.8,1 if z==179 else 0)
        for z in (315,397):
            row((x*71,z),(x*170,z),41,.87,3.1,0)
        # Landscape lights with a dark post and frosted sections.
        for z in range(316,391,12):
            px=x*27.92
            post('granite',px,z,.084,.14,1.87,7,.1)
            post('lamp',px,z,1.96,.128,.66,7)
            post('granite',px,z,2.62,.15,.07,7)
            obstacle(px,z,.21,.21,2.7)
    for x,z,h,k,seed in site['trees']:
        if abs(x)>69 or z<84:continue
        # 3 stakes lashed around young trees, visible in PHOTO-01.
        ht=h*(.39 if k==2 else .41)
        d=min(.985,.181*h)
        for j in range(3):
            t=tau*j/3+seed
            segment('wood',(x+d*cos(t),z+d*sin(t),.113),(x,z,ht),.051,4,.033)
        post('bark',x,z,ht-.15,h*.024,.22,7)
        if k==2:
            for i in range(5):
                post('copper',x,z,.42+i*.38,h*.0186,.066,8)
    # Circular flower beds make the plinth sit into the plaza.
    for i in range(114):
        a=i*tau/114
        k=r.uniform(9.93,10.68)
        shrub(-2.85+k*cos(a),227+k*sin(a),r.uniform(.47,.74),r.uniform(1.2,1.78),1,.47)
    for i in range(24):
        a=tau*i/24
        shrub(68+7.2*cos(a),-364+7.2*sin(a),.88,2.68,i%2,.13)
    # Step planter in the central promenade. Keep both walking lanes clear.
    for z in (87.6,178.2):
        block('granite',-5,z,.125,9.8,4.1,.21)
        obstacle(-5,z,9.8,4.1,2.1)
        for a,b in [(1.44,.5),(-1.44,.61)]:
            row((-9.6,z+a),(-.4,z+a),12,b,1.2,1 if a<0 else 0,.32)
        for j in [-1,1]:
            x=-5+3.4*j
            post('bark',x,z,.31,.13,2.21)
            shrub(x,z,2.41,3.34,0,1.2)
            shrub(x-j*1.65,z,.97,2.54,1,.44)
        shrub(-5,z,1.68,2.62,0,.33)

    section('01 Land/自然缓坡与景石')
    shoreline=lake.exterior
    inner=lake.buffer(-1.11,quad_segs=2)
    # Model an actual sloping edge below the grass, rather than a vertical wall.
    for p in pieces(lake.buffer(.47,quad_segs=2).difference(inner)):
        for tri in sh.constrained_delaunay_triangles(p).geoms:
            pts=list(tri.exterior.coords)[:3]
            if tri.exterior.is_ccw:pts.reverse()
            face('marsh',[(x,z,.058 if not lake.contains(Point(x,z)) else -.85) for x,z in pts])
    avoid=unary_union([sh.affinity.rotate(centerRect(x,z,l+3,w+2),t,use_radians=True)
                    for _,x,z,t,l,w,h in bridges])
    sh.prepare(avoid)
    def bank(x,z,amt=1):
        if sh.contains_xy(avoid,x,z):return
        if r.random()<.17 or amt>1 and r.random()<.26:
            size=r.uniform(.36,1.36)
            oval(r.choice(['stone','mortar','fins']),x,z,-.034,size*1.3,size,size*r.uniform(.9,1.55),6,3)
        for j in range(amt):
            u=x+r.uniform(-.93,.93);v=z+r.uniform(-.93,.93)
            if sh.contains_xy(lake,u,v):
                shrub(u,v,r.uniform(.63,1.24),r.uniform(.73,1.47),2,-.51)
            else:
                shrub(u,v,r.uniform(.23,.94),r.uniform(.76,2.4),r.choice([0,2,3]))
    for i in range(1150):
        x,z=shoreline.interpolate(r.random(),normalized=True).coords[0]
        bank(x,z)
    for i in range(290):
        x,z=shoreline.interpolate(r.random(),normalized=True).coords[0]
        if z>0 or (-150<z<0 and x>65):bank(x,z,4)
    for x,z in [(-110,129),(-96,125),(-85,127),(-73,132),(-79,140),(-118,147),(-83,130),(-121,133)]:
        for j in range(5):
            bank(x+r.uniform(-2,2),z+r.uniform(-1,1),4)
    # Screened park clusters, separate from the rows of street trees.
    occupied=unary_union(exclusion)
    sh.prepare(occupied)
    for x,z,h,k,seed in site['trees'][::4]:
        if z>52 and abs(x)<71:continue
        u=x+r.uniform(-3,3);v=z+r.uniform(-3,3)
        if not sh.contains_xy(occupied,u,v):shrub(u,v,r.uniform(.56,1.52),r.uniform(1.,3.4),1 if seed%10<2 else 0)
