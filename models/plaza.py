"""Metal sculpture, reflecting basin and radial pavement matched to USER-01 / PLAN-01 22."""
from geometry import *
from landscape import exclusion

X,Z=-4.77,227.17
def monument():
    x,z=X,Z
    section('03 Axis/冶金广场 · 浅水与黑石台')
    post('graniteJet',x,z,.109,9.39,.212,96)
    post('blackWater',x,z,.321,9.164,.021,96)
    annulus('graniteJet',x,z,.371,9.4,9.135,96)
    annulus('cap',x,z,.369,9.428,9.395,96)
    sides('graniteJet',Point(x,z).buffer(9.399,quad_segs=24),.321,.37)
    site.setdefault('basins',[]).append([x,z,9.45])
    # Four sets of stepped black granite islands leave small channels of water.
    for j in range(4):
        a=j*pi/2
        t=lambda u,v:(x+u*cos(a)-v*sin(a),z+u*sin(a)+v*cos(a))
        for k in range(-2,3):
            for i in range(3):
                u=k*1.335
                v=4.376+i*1.39-.16*abs(k)
                hi=1.68-.35*i-.12*abs(k)
                if abs(k)==2 and i==0:continue
                block('graniteJet',*t(u,v),.337,1.276,1.33,hi-.337,a)
                block('granite',*t(u,v),hi,1.297,1.36,.045,a)
        for u in [-5.01,5.01]:
            for k in range(2):
                v=4.34+k*1.234
                block('graniteJet',*t(u,v),.335,1.244,1.29,.79-.26*k,a)
    for s in [-1,1]:
        for j in [-1,1]:
            block('graniteJet',x+s*2.91,z+j*2.91,.343,.78,.78,.48)
            block('carmine',x+s*2.913,z+j*2.913,.676,.297,.297,9.94)
    block('carmine',x,z,.32,2.83,2.83,4.47)
    block('red',x,z,4.79,2.89,2.89,.054)
    section('03 Axis/冶金广场 · 赤红框架与镂空纹')
    for rot in [0,pi/2,pi,3*pi/2]:
        def pt(u,y,v=2.96):return x+cos(rot)*u-sin(rot)*v,z+sin(rot)*u+cos(rot)*v,y
        def line(u,b,h,w,m='carmine',v=2.96,deep=.234):
            block(m,*pt(u,b,v),w,deep,h,rot,True)
        line(0,10.254,.393,6.12)
        line(0,8.793,.414,5.891)
        def extrude(p,depth,front,material):
            for outline in pieces(p):
                for tri in sh.constrained_delaunay_triangles(outline).geoms:
                    ps=list(tri.exterior.coords)[:3]
                    if not tri.exterior.is_ccw:ps.reverse()
                    face(material,[pt(u,h,front) for u,h in ps])
                    face(material,[pt(u,h,front-depth) for u,h in ps[::-1]])
                for ring in rings(outline):
                    for (u,h),(v,k) in pairs(ring):
                        face(material,[pt(u,h,front-depth),pt(u,h,front),pt(v,k,front),pt(v,k,front-depth)])
        strokes=[rect(-.186,4.658,.186,8.838)]
        for sign in [-1,1]:
            # Bent sheet contours, including the curled inner return.
            def bend(pts,w):
                strokes.append(LineString([(sign*u,y) for u,y in pts]).buffer(w/2,quad_segs=4,cap_style='flat',join_style='round'))
            bend([(1.624,8.256),(1.443,8.234),(1.251,8.161),(1.128,8.022),(1.068,7.863),(1.064,7.155),
                   (1.105,6.68),(1.19,6.221),(1.33,5.855),(1.536,5.5),(1.782,5.175),(1.94,4.962)],.402)
            bend([(.751,7.876),(.731,7.29),(.73,6.5),(.711,6.128),(.629,5.696),(.483,5.206),(.3,4.841)],.284)
            bend([(0,6.419),(.35,6.43),(.619,6.534),(.91,6.741),(1.04,7.058)],.304)
            bend([(.0,6.996),(.422,7.016),(.728,7.207),(.885,7.409)],.275)
            for j in [2.06,2.334,2.674]:
                line(j*sign,.48,9.82,.059,'graniteJet',2.992,.09)
            for j in range(16):
                l=.665+j*.585
                line(2.37*sign,l,.052,.694,'graniteJet',2.992,.082)
                o=2.181 if j%2 else 2.514
                line(sign*o,l+.228,.046,.255,'graniteJet',2.981,.082)
                line(sign*(o+.083),l,.255,.041,'graniteJet',2.975,.084)
        emblem=unary_union(strokes)
        extrude(emblem,.244,3.129,'carmine')
        # Monogram cut into the narrow central pedestal.
        small=sh.affinity.translate(sh.affinity.scale(emblem,.249,.249,origin=(0,0)),0,1.352)
        extrude(small,.023,1.449,'graniteJet')
        line(0,3.601,.071,.867,'graniteJet',1.439,.034)
    section('03 Axis/冶金广场 · 嵌石放射铺装')
    # Light inlaid bands meet at the crossing corners of the star.
    for rad,w,mat in [(10.9,.154,'pale'),(12.91,.361,'pale'),(13.32,.138,'cap'),(16.46,.21,'trim'),(17.2,.181,'pale'),(28.3,.336,'pale'),(32.69,.59,'pale')]:
        annulus(mat,x,z,.141,rad,rad-w,144)
    def polar(a,r):return x+r*cos(a),z+r*sin(a)
    for j in range(16):
        t=j*pi/8
        for s in [-1,1]:bar('trim',polar(t,16.39),polar(t+s*pi/6.2,32.58),.149,.286,0)
        bar('pale',polar(t,17.23),polar(t,27.99),.144,.141,0)
        if j%2:continue
        u,v=polar(t+pi/16,20.197)
        block('cap',u,v,.148,.63,.63,.023,t)
    # The planting bed is interrupted at the two walk-through axes.
    exclusion.append(Point(x,z).buffer(33.2))

def beds(shrub):
    r=random.Random(12423)
    for j in [1]:
        start=j*pi/2-1.029
        for i in range(44):
            a=start+i*.0472;b=a+.0476
            def at(u,c):return X+cos(u)*c,Z+sin(u)*c
            pts=[at(u,c) for u,c in [(a,12.8),(b,12.8),(b,15.78),(a,15.78)]]
            solid('earth',Polygon(pts),.136,.211)
            for rad in [12.83,15.73]:
                bar('cream',at(a,rad),at(b,rad),.139,.17,.138)
            for d in [13.21,14.22,15.18]:
                shrub(*at(a+r.uniform(.0,.031),d+r.uniform(-.11,.11)),r.uniform(.47,.79),r.uniform(1.28,1.62),4,.178)
            if i%2==0:obstacle(*at(b,14.29),2.8,1.402,.71,b)
    section('09 Park/冶金广场 · 庭院灯')
    for k in range(6):
        t=k*pi/3+.146
        x,z=X+cos(t)*22.76,Z+sin(t)*22.76
        post('graniteJet',x,z,.132,.152,.42,8,.128)
        post('lamp',x,z,.539,.102,2.693,6,.085)
        post('ink',x,z,3.229,.098,.336,6,.177)
        post('lamp',x,z,3.563,.185,.343,6,.23)
        for j in range(4):
            a=t+j*pi/2
            post('ink',x+.101*cos(a),z+.101*sin(a),.4,.0193,2.923,4)
        for m in range(4):post('ink',x,z,3.54+m*.119,.195+m*.023,.041,6)
        obstacle(x,z,.245,.245,3.921)
        site.setdefault('lanterns',[]).append([x,z,3.72])
