"""Sanjiang Library. USER-02 oblique, PLAN-01 front, CHANNEL-26 roof.
A metre-based shell. Fins, galleries, library lettering and plant are separate.
"""
from geometry import *
from landscape import exclusion
from pavilion import Wall

H0,LEDGE,CROWN=3.65,21.96,35.65
SIDES=(0,pi/2,pi,3*pi/2)
def title(t):
    """Create three individually raised, rounded seal-like characters 圖書館.
    Paths are hand drawn on a 100 x 100 grid, separate from the calligraphy font.
    """
    def seal(px,paths):
        def source(points):
            return LineString([(a,100-b)for a,b in points]).buffer(3.96,quad_segs=3,join_style='round')
        shape=unary_union([source(s)for s in paths]).simplify(.32)
        def pos(u,h,d):return *t.xy(px+(u-50)*.0312,d),15.21+(h-50)*.032
        for p in pieces(shape):
            for tri in sh.constrained_delaunay_triangles(p).geoms:
                a=list(tri.exterior.coords)[:3]
                if not tri.exterior.is_ccw:a.reverse()
                face('litSign',[pos(x,y,48.82) for x,y in a])
            for loop in rings(p):
                for a,b in pairs(loop):face('cap',[pos(*a,48.707),pos(*a,48.82),pos(*b,48.82),pos(*b,48.707)])
    def outline(x,y,w,h,r=4):
        return [(x+r,y),(x+w-r,y),(x+w,y+r),(x+w,y+h-r),(x+w-r,y+h),(x+r,y+h),(x,y+h-r),(x,y+r),(x+r,y)]
    seal(-4.225,[outline(7,5,86,90,7),outline(31,19,38,14,4),[(19,45),(81,45)],[(50,35),(50,56)],
        [(22,93),(22,64),(26,57),(74,57),(78,64),(78,93)],outline(38,69,24,14)])
    seal(0,[[(16,10),(85,10),(85,37),(16,37)],[(7,24),(94,24)],[(50,4),(50,62)],
        [(14,49),(86,49)],[(7,61),(93,61)],outline(16,72,68,22),[(17,83),(84,83)]])
    seal(4.225,[[(5,26),(22,6),(41,24)],[(23,22),(23,29)],outline(10,33,27,29,3),[(11,46),(36,46)],
        [(10,60),(10,95),(36,82)],[(26,72),(42,93)],[(50,29),(50,17),(55,12),(90,12),(94,17),(94,29)],
        [(71,4),(71,12)],[(58,92),(58,31),(85,31),(85,49),(58,49)],outline(58,64,32,27)])
def column(x,z,r,y0,y1):
    n=16 if r>=.89 else 12
    post('silver',x,z,y0,r,y1-y0,n)
    post('steel',x,z,y0,r+.053,.28,n)
    post('cap',x,z,y1-.26,r+.064,.26,n)
    # Shadow joints where the rolled aluminium cladding meets.
    for i in range(1,7):
        if i%2==0 or r>.95:
            post('steel',x,z,y0+(y1-y0)*i/7,r+.009,.033,n)
    for a in (0,pi/2,pi,pi*1.5):
        panel('steel',x-r*sin(a)*1.002,z+r*cos(a)*1.002,y0,.031,y1-y0,a)
    obstacle(x,z,2*r,2*r,y1,lo=y0-.03)

def slopes(terrace):
    # Radius-limited terrace corners clear the ring road. Same equation in navigation.js.
    plinth=centerRect(0,0,114,114).intersection(Point(0,0).buffer(72,quad_segs=36))
    solid('cement',plinth,.022,H0-.25)
    solid('ivory',plinth.buffer(.029,quad_segs=1),H0-.25,H0)
    site['libraryBank']=[57,70,72,78,H0,.132]
    obstacle(0,0,83.6,83.6,LEDGE)
    for rot in SIDES:
        t=Wall(0,0,rot)
        b=t.b
        def rim(j):
            q=j/14
            v=57+13*q
            r=72+6*q
            return v,H0+(.132-H0)*q,math.sqrt(r*r-v*v)
        for k in range(14):
            v,y,u=rim(k);v2,y2,u2=rim(k+1)
            for sign in (-1,1):
                def cell(p,q,r,l):face('lawn',[p,q,r,l][::sign])
                cell((*t.xy(21.6*sign,v2),y2),(*t.xy(sign*u2,v2),y2),(*t.xy(sign*u,v),y),(*t.xy(21.6*sign,v),y))
                a=atan2(u,v)
                a2=atan2(u2,v2)
                for j in range(6):
                    def corner(idx,theta,seg,height):
                        a=theta+(pi/4-theta)*seg/6
                        return *t.xy(sign*sin(a)*(72+idx*6/14),cos(a)*(72+idx*6/14)),height
                    cell(corner(k+1,a2,j,y2),corner(k+1,a2,j+1,y2),corner(k,a,j+1,y),corner(k,a,j,y))
        for sign in (-1,1):
            u=15*sign
            terrace(*t.xy(u,70),rot,11.9,13.05,H0)
            for q in (-1,1):
                u1=u+q*6.24
                for w in [-.303,.303]:
                    a,d=t.xy(u1+w,70),t.xy(u1+w,57)
                    face('cement',[(*a,.099),(*a,.46),(*d,H0+.38),(*d,.099)][::1 if w>0 else -1])
                segment('trim',(*t.xy(u1,70),.46),(*t.xy(u1,57),H0+.38),.419,4)
                obstacle(*t.xy(u1,63.5),.621,12.81,H0+.48,rot)
        # Dark stepped cascade at the main axis. Planted lawn on the other faces.
        if rot==0:
            b('graniteJet',0,63.1,.09,17.2,12.3,.54)
            for j in range(11):
                y=.62+j*.26
                b('greenGlass',0,68.4-j*1.052,.51,16.63,1.1,y-.42)
                b('pool',0,68.4-j*1.052,y+.09,16.63,1.033,.019)
            obstacle(*t.xy(0,63.15),17.6,12.3,H0,rot)
        else:
            face('lawn',[(*t.xy(u,v),y) for u,v,y in [(-8.91,70,.132),(8.91,70,.132),(8.91,57,H0),(-8.91,57,H0)]])
        b('path',0,72,.113,43.3,4.1,.027)
        for u in [-21,21]:b('mortar',u,73,.138,.36,6,.015)
    # Tree-lined paths are disconnected arcs so the four stairways stay open.
    for j in range(196):
        a=j*tau/196
        if min(abs(sin(a)),abs(cos(a)))<=.291:continue
        def arc(r,q):return r*cos(q),r*sin(q)
        end=a+tau/196
        for r1,r2,y,m in [(73.2,77.5,.091,'path'),(77.35,79.87,.102,'grass')]:
            def pt(r,theta):
                # Keep paths outside the grassy abutments and inside the paved ring.
                limit=70/max(abs(cos(theta)),abs(sin(theta)))
                s=min(78,limit)
                return *arc(s+(80-s)*(r-73)/7,theta),y
            face(m,[pt(r1,a),pt(r1,end),pt(r2,end),pt(r2,a)])
        bar('pale',arc(79.55,a),arc(79.55,end),.118,.198,.021)

def galleries(court):
    # Lower curtain walls are recessed. The upper lintels turn the corners
    # independently and terminate at the sides of the projecting sign boxes.
    solid('pane',centerRect(0,0,83.6,83.6).difference(court),H0,LEDGE)
    sides('verdigris',court,H0,CROWN)
    void=centerRect(0,0,39,39)
    for k in range(1,5):
        y=H0+k*4.545
        size=(87.9,90.67,94.2,104.6)[k-1]
        band=centerRect(0,0,size,size).difference(court)
        solid('cement' if k<4 else 'cap',band,y-1.17,y,True)
        solid('trim',band,y-.138,y+.041)
        if k<4:solid('mullion',band,y-1.274,y-1.17,True)
    for rot in SIDES:
        t=Wall(0,0,rot)
        b=t.b
        for i in range(-20,21):
            u=i*2.075
            b('rail',u,41.858,H0,.103,.163,LEDGE-H0)
            for k in range(4):
                if i%5 not in (1,4) or i==20:continue
                y=H0+k*4.545+1.336
                t.p('atlantic',u+1.037,41.964,y,1.225,1.107)
                b('rail',u+1.037,42.069,y,1.27,.23,.09,True)
        for k in range(4):
            b('rail',0,41.94,H0+2.657+k*4.545,83.75,.162,.109)
        for k,v in enumerate((43.92,45.29,47.03)):
            y=H0+4.545*(k+1)
            for s in [-1,1]:
                u=s*(v+18.86)*.5;w=v-18.86
                b('greenGlass',u,v,y,w,.089,1.018)
                b('silver',u,v+.035,y+1.015,w,.13,.078)
                for q in range(16):b('steel',s*(18.94+(w-.11)*q/15),v+.063,y,.036,.077,1.086)
        for s in [-1,1]:
            column(*t.xy(s*12.96,45.64),.836,H0,12.47)
            column(*t.xy(s*7.18,45.64),.86,H0,12.47)
            column(*t.xy(s*31.5,47.64),.931,H0,LEDGE)
            b('cement',s*16.67,44,H0,4.78,3.81,8.86)
            t.wall(s*16.67,44,4.78,4.19,12.52,H0)
            b('seal',s*21.33,44.78,12.475,4.748,.19,9.21,True)
            b('seal',s*19.14,46.71,12.451,.56,4.201,9.312,True)
        column(*t.xy(47.82,47.82),1.093,H0,LEDGE)
        # Ground entrance and transom.
        b('pane',0,44.654,H0,14.69,.497,8.89)
        b('cap',0,44.98,H0+3.422,13.86,.513,.259,True)
        for k in range(-4,5):
            b('rail',k*1.653,44.987,H0,.124,.303,8.56)
            if k==4:continue
            b('glass',(k+.5)*1.653,44.94,H0+.07,1.51,.141,3.277)
            b('silver',(k+.81)*1.653,45.121,H0+.721,.052,.097,1.223)
        for h in [H0+.13,H0+1.64,9,11.85]:b('mullion',0,45.026,h,13.75,.142,.07)
        t.wall(0,44.18,14.81,2.37,12.4,H0)
    section('05 Library/红色悬盒与篆体馆名')
    for rot in SIDES:
        t=Wall(0,0,rot);b=t.b
        b('cap',0,46.63,12.312,38.35,4.125,9.491,True)
        for row in range(2):
            for i in range(-4,5):
                u=4.225*i
                b('seal',u,48.627,12.697+row*4.565,3.842,.173,4.143)
                for l in range(4):t.p('copper',u+(l-1.5)*.96,48.722,12.729+row*4.565,.023,4.12)
        b('silver',0,48.586,12.291,38.447,.21,.24,True)
        b('silver',0,48.565,16.944,38.402,.22,.257)
        for j in (-1,1):b('silver',j*19.063,48.577,12.54,.177,.212,9.29)
        title(t)

def curtain(court):
    section('05 Library/深色玻璃与金属折翼')
    roof=centerRect(0,0,106.7,104.4)
    back=roof.buffer(-1.23,join_style=2)
    solid('curtain',back.difference(court),LEDGE,CROWN-.29,True,'slate')
    solid('cement',roof.difference(court),LEDGE-.198,LEDGE+.052,True)
    # Six courses of spandrels visible through pairs of variable-depth, gently
    # curved aluminium blades. Keep intermediate arrays small for WebGL.
    for rot in SIDES:
        t=Wall(0,0,rot);b=t.b
        width,v=(106.7,52.2) if rot in (0,pi) else (104.4,53.35)
        n=84 if width>105 else 82
        for j in range(7):
            y=LEDGE+(CROWN-LEDGE-.223)*j/6
            b('rail',0,v-1.132,y,width-2.01,.217,.105)
        for j in range(6):
            b('pane',0,v-1.169,LEDGE+1.83+j*2.22,width-2.06,.133,.381)
        b('lantern',0,v-1.095,28.272,width-2.15,.11,.197)
        for i in range(n+1):
            u=width*(i/n-.5)
            flip=1 if i%2 else -1
            if 0<i<n:
                t.p('rail',u,v-1.037,LEDGE,.128,CROWN-LEDGE-.27)
            def blade(q):
                y=LEDGE+.017+(CROWN-LEDGE+.048)*q
                f=sin(2*pi*q)
                d=.081+.604*f*f
                # Reversed neighbouring folds create scalloped side profiles.
                x=u+flip*.081*f if 0<i<n else u
                k=.76+.24*cos(q*4*pi)
                return [(*t.xy(x+s,v-l),y) for l,s in [(1.247,-.076),(d,-.087*k),(d,.087*k),(1.247,.076)]]
            lo=blade(0.)
            for j in range(12):
                hi=blade((j+1)/12)
                for k,mat in enumerate(('rib','rib','ribShade')):
                    face(mat,[lo[k],lo[k+1],hi[k+1],hi[k]])
                lo=hi
            face('rib',lo)
        b('steel',0,v-.928,CROWN-.301,width-1.8,.42,.319)
        b('cap',0,v-.446,LEDGE-.093,width+.18,.997,.181,True)
    section('05 Library/方形采光天井与屋面机房')
    lid('concrete',back.difference(court),CROWN-.257)
    for a in SIDES:
        t=Wall(0,0,a)
        t.b('trim',0,18.47,CROWN-.25,37.42,.731,.537)
        t.b('rail',0,18.144,CROWN-.316,36.63,.246,.3)
        t.b('steel',0,48.58,CROWN-.239,96.57,.139,.077)
        for i in range(-7,8):
            t.b('steel',i*2.36,18.21,21.96,.119,.195,13.61)
        for i in range(4):t.b('steel',0,18.24,22.12+i*3.89,36.32,.141,.091)
    # The aerial view shows an uninterrupted square of blue glazing over the well.
    block('greenGlass',0,0,CROWN-1.31,36.22,36.22,.183)
    for j in range(-9,10):
        for ang in [0,pi/2]:
            block('steel',j*1.846*cos(ang),j*1.846*sin(ang),CROWN-1.127,.093,36.25,.128,ang)
    for rot in [0,pi]:
        t=Wall(0,0,rot)
        t.b('ivory',-24.31,33.56,CROWN-.25,12.44,7.69,1.313)
        t.b('cap',-24.31,33.56,CROWN+1.052,12.86,8.1,.18)
        for i in range(7):
            u=3.93*i-10.57
            t.b('cement',u,32.65,CROWN-.25,3.93,6.23,.61)
            t.b('ivory',u,32.65,CROWN+.36,3.389,5.32,1.12)
            for sign in (-1,1):
                post('rail',*t.xy(u,32.65+1.21*sign),CROWN+1.48,1.094,.095,12)
                post('steel',*t.xy(u,32.65+1.21*sign),CROWN+1.57,.37,.108,8)
                t.b('shade',u,32.65+sign*2.68,CROWN+.53,2.96,.11,.64)
        t.wall(1,32.65,27.48,6.26,CROWN+1.68,CROWN-.31)
        t.wall(-24.31,33.56,12.86,8.1,CROWN+1.25,CROWN-.31)
        for s in (-1,1):
            t.b('cap',s*41.7,12,CROWN-.229,6.5,6.51,.77)
            t.b('steel',s*41.7,12,CROWN+.54,6.12,6.06,.072)
def reading_hall(terrace):
    section("05 Library/草坡基座、叠水与踏步")
    court=centerRect(0,0,36.14,36.14)
    site['buildings'].append(dict(id='library',name='图书馆',type='landmark',height=CROWN,
        rings=rings(centerRect(0,0,106.7,104.4)),src=1491861502,manual=True))
    exclusion.append(Point(0,0).buffer(78.4))
    slopes(terrace)
    section("05 Library/圆柱、外廊与首层入口")
    galleries(court)
    curtain(court)
