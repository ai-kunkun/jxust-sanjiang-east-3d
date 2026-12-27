"""Low-detail context around East Garden. These are illustrative, unlabeled masses."""
from geometry import *
from landscape import campus,exclusion

def hinterland():
    r=random.Random(13581)
    section('10 Context/周边街区 · 示意')
    streets=[LineString(p).buffer(w*.5+3.9,quad_segs=2) for i,w,p,k in site['roads']
             if i in ways and ways[i].get('context')]
    water=[poly(i) for i in (1492119684,1492227852)]
    river=json.loads((ROOT/'data/river.json').read_text())
    water+=[LineString(v['p']).buffer(108) for v in river.values()]
    reserve=unary_union([campus.buffer(22),rect(342,-719,555,-398),rect(-86,398,86,768),rect(526,-48,707,40)]+water+streets)
    sh.prepare(reserve)
    # Unnamed high-rise behind the arena in USER-01. Its depth and scale are
    # correlated in a single view so it is kept in the context collection.
    tower_x,tower_z=362.7,500.3
    structs=[centerRect(tower_x,tower_z,31,28)]
    x,z=tower_x,tower_z
    block('contextWin',x,z,.01,22,16.1,85.71)
    block('concrete',x,z,.01,6.91,6.23,92.31)
    obstacle(x,z,27,19,96.5)
    for j in range(25):
        h=j*3.94
        block('concrete',x,z,h,26.91,19.32,.48)
        if j<22:
            block('brick',x,z,h+.49,24.48,17.73,1.03)
            block('mortar',x,z,h+1.52,24.72,17.95,.16)
        if j<24:
            for k in range(-2,3):
                for side in (-1,1):block('cement',x+k*6.36,z+side*9.06,h,.73,.86,3.95)
            for k in (-1,1):
                for side in (-1,1):block('ivory',x+12.72*side,z+k*3.14,h,.72,.72,3.95)
    def stand(x,z,w,d,h):
        if hypot(x,z)>1580:return
        contour=centerRect(x,z,w+6,d+6)
        if reserve.intersects(contour):return
        if any(contour.intersects(p) for p in structs):return
        structs.append(contour)
        # Small tonal differences, low roofs along the river.
        block(r.choice(['context','concrete','mortar','ivory']),x,z,.025,w,d,h)
        block(r.choice(['slate','fins','concrete']),x,z,h,w+.36,d+.36,.74)
        block('fins',x+.17*w,z,h+.74,w*.21,d*.64,1.67)
        if abs(x)<1145 and abs(z)<1010:obstacle(x,z,w,d,h+2.44)
        for k in range(3,int(h-1),4):
            block('contextWin',x,z,k,w+.079,d+.072,1.87)
        for sign in [-1,1]:
            block('context',x+sign*w*.39,z,.08,w*.079,d+.24,h-.08)
        p=contour.buffer(5,quad_segs=1)
        lid('concrete',p,.016)
    for cx,cz,n,m in [
      (690,96,3,3),(874,370,4,2),(651,655,4,3),(640,-380,4,2),(672,-165,3,2),
      (916,-543,5,4),(-670,-340,4,4),(-847,-49,3,3),(-967,182,3,3),(-1148,69,3,3),
      (-967,587,3,3),(-675,575,2,3),(-240,673,3,3),(282,597,4,2),(332,921,5,3),
      (-668,921,3,4),(33,1124,5,3),(-139,-846,3,2),(-352,-961,4,3),
      (123,-948,5,2),(561,-1026,6,3),(1047,-904,3,2),(-1138,-957,3,3),
      (-1229,550,3,5),(1208,117,4,4),(821,939,4,3)]:
        height=r.uniform(16,63)
        if cz< -710 or (cx< -456 and cx> -860 and cz<340):height=r.uniform(9,23)
        for i in range(n):
            for j in range(m):
                x=cx+(i-.5*(n-1))*78+r.uniform(-4,4)
                z=cz+(j-.5*(m-1))*59+r.uniform(-5,5)
                stand(x,z,r.uniform(31,53),r.uniform(16.5,26),r.uniform(.83,1.19)*height)
        lane=LineString([(cx-42*n,cz-34*m),(cx-42*n,cz+34*m),(cx+42*n,cz+34*m)])
        side=lane.buffer(3.32,quad_segs=1).difference(reserve)
        lid('asphalt',side,.043)
    buildings=unary_union(structs)
    sh.prepare(buildings)
    # Broad irregular woodland patches on the opposite bank and in the distance.
    for j in range(242):
        a=j*2.4
        distance=r.uniform(743,1740)
        x,z=cos(a)*distance,sin(a)*distance
        for i in range(5):
            xx=x+r.uniform(-44,44);zz=z+r.uniform(-37,37)
            rad=r.uniform(6,23)
            circle=centerRect(xx,zz,rad*2,rad*2)
            if reserve.intersects(circle) or buildings.intersects(circle):continue
            oval(r.choice(['bush','marsh','hedge']),xx,zz,.22,2*rad,rad*r.uniform(1.1,2),r.uniform(10,25),6,3)

    # Rows along the main road help the gate read as an urban entrance.
    for z in [445,486]:
        for k in range(-38,43):
            x=11.1*k
            if abs(x)<62 or -380<x<-340 or abs(x+185)<21 or abs(x-134)<14:continue
            if z==445 and (x< -305 or x< -14 and x> -268):continue
            if z==486 and x< -145:continue
            if any(abs(cx-x)<2.8 and abs(cz-z)<2.8 for cx,cz,*_ in site['trees']):continue
            site['trees'].append([round(x,2),z,r.uniform(4.4,6.6),0,r.randrange(100000)])
