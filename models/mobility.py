"""Illustrative parked campus bicycles, railings, coaches and junction details.
No actual license plates, people, marks or operational schedules are encoded.
"""
from geometry import *
from landscape import exclusion

def axis(x,z,a):
    def at(u,v,y):return (x+cos(a)*u-sin(a)*v,z+sin(a)*u+cos(a)*v,y)
    def box(m,u,v,y,w,d,h,t=0):block(m,*at(u,v,y),w,d,h,t+a,True)
    def pipe(m,u,v,r=.022,k=5):segment(m,at(*u),at(*v),r,k)
    return at,box,pipe

def cycle(x,z,ang,tone):
    at,box,pipe=axis(x,z,ang)
    for u in (-.565,.565):
        # Planar annulus with contrasting rim. The contact tyre has real thickness.
        for i in range(16):
            a=i*tau/16;b=a+tau/16
            def rim(rad,angle,d=0):return at(u+rad*cos(angle),d,.444+rad*sin(angle))
            q=[(a,-.022),(a,.022),(b,.022),(b,-.022)]
            face('dark',[rim(.34,t,d) for t,d in q])
            for sign in [-.022,.022]:
                face('rail',[rim(r,t,sign) for r,t in [(.34,a),(.34,b),(.287,b),(.287,a)]])
            if i%2==0:face('silver',[rim(.022,a),rim(.31,a),rim(.31,a+.043)])
    for u in [-.565,.565]:
        pipe('silver',(u,-.088,.444),(u,.088,.444),.046)
    for a,b in [((-.56,.444),(-.13,.867)),((-.56,.444),(-.04,.389)),
                ((-.04,.389),(-.14,1.014)),((-.04,.389),(.397,.896)),
                ((-.114,.703),(.38,.808)),((.565,.444),(.352,1.127))]:
        pipe(tone,(a[0],0,a[1]),(b[0],0,b[1]),.028,4)
    box('rail',-.131,0,1.,.243,.168,.062)
    pipe('dark',(.35,-.31,1.131),(.35,.31,1.131),.028)
    pipe('dark',(-.04,-.11,.39),(-.04,.11,.39),.068,7)
    pipe('fins',(-.58,.046,.44),(-.03,.046,.398),.049)
    pipe('steel',(-.13,0,.42),(-.246,.154,.099),.014)
    box('dark',.598,0,.834,.27,.354,.034)
    for sign in (-1,1):
        box('rail',.598,sign*.17,.85,.27,.022,.17)
        box('rail',.598+sign*.129,0,.856,.022,.32,.17)
    box(tone,-.554,0,.796,.377,.214,.03)

def station(x,z,ang,n):
    at,box,pipe=axis(x,z,ang)
    d=n*.84+1.26
    exclusion.append(sh.affinity.rotate(centerRect(x,z,3.54,d+1.5),ang,use_radians=True))
    box('concrete',0,0,.01,3.35,d,.087)
    box('paint',0,0,.098,2.55,d-.42,.006)
    box('asphalt',0,0,.104,2.44,d-.52,.002)
    for k in range(n+1):
        v=(k-n/2)*.84
        box('paint',0,v,.107,2.46,.038,0)
        if k==n or k==2 and n>3:continue
        tone=['gold','atlantic','tangerine'][k%3]
        xx,zz,_=at(rng.uniform(-.12,.11),v+.39,.1)
        cycle(xx,zz,ang+rng.uniform(-.116,.1),tone)
        obstacle(xx,zz,1.85,.6,1.21,ang)
    for p in (-1,1):
        v=(d/2-.34)*p
        pipe('silver',(-.89,v,.08),(-.89,v,.82),.055)
        pipe('silver',(.89,v,.08),(.89,v,.82),.055)
        pipe('silver',(-.89,v,.82),(.89,v,.82),.055)
    pipe('steel',(-1.3,d*.5,.05),(-1.3,d*.5,2.63),.042)
    box('atlantic',-1.3,d*.5,1.89,.083,.62,.79)
    # Simple parking glyph.
    for side in [-.05,.05]:
        for v,y,w,h in [(-.11,2.08,.066,.46),(.112,2.32,.066,.22),(0,2.49,.23,.061),(0,2.295,.23,.061)]:
            box('ivory',-1.3+side,v+d*.5,y,.016,w,h)

def coach(x,z,a):
    """Rounded white commuter coach inspired by the campus services photograph."""
    at,box,pipe=axis(x,z,a)
    def skin(mat,w,d,y,h,r):
        rect0=centerRect(x,z,w-2*r,d-2*r).buffer(r,quad_segs=4)
        solid(mat,sh.affinity.rotate(rect0,a,use_radians=True),y,y+h,True)
    skin('rail',2.23,10.39,.313,1.1,.23)
    skin('ivory',2.46,10.73,.495,.97,.28)
    skin('dark',2.49,10.75,1.42,1.867,.37)
    skin('ivory',2.41,10.71,3.278,.24,.43)
    box('silver',0,-.53,3.516,1.91,4.05,.189)
    for j in range(-6,7):box('steel',0,-.53+j*.28,3.704,1.56,.073,.014)
    for sign in (-1,1):
        # Front and rear glazing.
        box('pane',0,sign*5.38,1.64 if sign>0 else 1.97,1.95,.045,1.58 if sign>0 else 1.24)
        box('silver',0,sign*5.401,.743,1.58,.05,.116)
        box('shrub',0,sign*5.448,.645,.465,.043,.167)
        for sx in (-1,1):
            box('steel',sx*.847,sign*5.329,.995,.44,.123,.237)
            box('lamp' if sign==1 else 'ruby',sx*.838,sign*5.397,1.07,.37,.079,.119)
        # Side windows separated by dark vertical seals.
        for i in range(6):
            zz=-4.17+i*1.633
            box('pane',sign*1.248,zz,1.66,.041,1.566,1.47)
            box('fins',sign*1.259,zz,2.823,.048,1.59,.042)
        for zz in (-3.1,3.61):
            pipe('dark',(sign*1.14,zz,.621),(sign*1.314,zz,.621),.529,16)
            for m,d,r in [('rail',1.313,.505),('silver',1.338,.301),('fins',1.359,.184)]:
                ring=[at(sign*d,zz+r*sin(i*tau/15),.621+r*cos(i*tau/15))for i in range(15)]
                face(m,ring[::sign])
        box('steel',sign*1.234,-.12,.72,.04,4.98,.016)
        box('atlantic',sign*1.23,-.15,1.268,.051,9.84,.054)
        for j in range(4):box('fins',sign*1.24,-1.99+1.22*j,.55,.032,.022,.61)
        pipe('dark',(sign*1.18,4.77,3.08),(sign*1.48,5.49,2.98),.057)
        box('ivory',sign*1.46,5.48,2.462,.214,.24,.577)
        box('glass',sign*1.46,5.351,2.514,.17,.02,.456)
    for u in [-.395,.395]:
        pipe('rail',(u+.31,5.42,1.532),(u-.56,5.42,1.784),.023)
    box('dark',1.247,4.345,.485,.1,1.154,2.716)
    for k in (-1,1):box('glass',1.3,4.345+k*.274,.764,.036,.482,2.18)
    exclusion.append(sh.affinity.rotate(centerRect(x,z,3.45,12.3),a,use_radians=True))
    obstacle(x,z,2.54,10.88,3.7,a)

def mobility():
    section('09 Park/自行车停放点')
    for p in [(-71,207,.21,4),(65,244,-.11,5),(-41.43,74.69,pi/2,5),(35.22,75.32,pi/2,4),
            (268,404,pi/2,6),(456,-96,-pi/2,4),(338,-21,pi/2,5),(-430,184,1.99,4)]:
        station(*p)
    section('09 Park/校园摆渡客车 · 示意')
    coach(-175,-.11,pi/2)
    coach(287,-10.28,-pi/2)
    for x,z in ((296,-11.39),(-186,2.556)):
        post('steel',x,z,.11,.052,3.36)
        block('dark',x,z,1.03,.89,.14,2.46)
        for sign in [-1,1]:
            block('white',x,z+sign*.08,1.18,.76,.034,1.74)
            block('atlantic',x,z+sign*.09,2.74,.78,.035,.32)
            for j in range(7):block('steel',x,z+sign*.105,1.37+j*.15,.51,.015,.017)
        obstacle(x,z,.9,.27,3.52)
