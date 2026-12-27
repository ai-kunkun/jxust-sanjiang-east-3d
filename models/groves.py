"""Planting close to identifiable buildings. Positions interpolated from the plaza, east lawn and lake views."""
from geometry import *
from landscape import lake

def reserved(x,z):
    """Open east lawn and the two intentionally planted edges of the main square."""
    if -80<x<80 and 180<z<298:return True
    if 49<x<268 and 20<z<174:return True
    if 56<x<197 and -33<z<65:return True
    return False

def groves():
    r=random.Random(20261222)
    def tree(x,z,h,k,truss=True,pit=0):
        if lake.distance(Point(x,z))<.81:return
        if any((x-u)**2+(z-v)**2<3.96 for u,v,*_ in site['trees']):return
        if any(abs(x-u)<1.51 and abs(z-v)<1.51 for u,v,*_ in site['lights']):return
        seed=r.randrange(100000)
        site['trees'].append([round(x,3),round(z,3),round(h,3),k,seed])
        if pit:
            block('cement',x,z,.078,pit,pit,.18)
            block('earth',x,z,.258,pit-.27,pit-.27,.014)
        # Thin white limewash and a three-pole nursery support, based on USER-01.
        if k in (4,5,2,0,1):
            rad=h*(.0196 if k==2 else .014 if k<4 else .0122)
            ht=min(1.27,h*(.159 if k==2 else .207))
            post('ivory',x,z,.096,rad,ht,7,rad*.847)
        if not truss:return
        hh=h*(.346 if k==2 else .36)
        d=min(1.02,.156*h)
        for i in range(3):
            a=tau*i/3+seed
            segment('wood',(x+d*cos(a),z+d*sin(a),.11),(x+.078*cos(a),z+.078*sin(a),hh+.17),.037,4,.025)
        post('granite',x,z,hh-.02,.126,.117,6)
    section('09 Park/双列棕榈树池与小乔木支架')
    for x in [23.4,-32.8]:
        for j in range(7):
            tree(x+r.uniform(-.33,.33),251.4+j*7.413,r.uniform(7.62,9.49),2,True,2.24)
        for j in range(7):
            if (x<0 and j<=2) or (x>0 and j==0):continue
            tree(x+r.uniform(-.3,.3),205.47-j*6.65,r.uniform(7.77,9.7),2,True,1.98)
    for x in [-53.51,47.67]:
        for j in range(6):
            tree(x,261+6.14*j,r.uniform(7.37,9.02),2,True,2.14)
        for j in range(5):tree(x,219-j*7.12,r.uniform(4.54,7.22),4)
    # High-angle view: foreground and gate-side rows have winter-thinned branches.
    for x,z,h in [(-31.8,199.95,6.41),(-37.65,201.53,6.34),(-39.86,205.42,6.89),
            (-43.6,210.12,6.17),(-44.8,215.22,6.21),(-42.5,219.94,6.49),(-39.3,225.47,5.32),
            (-38.62,232.9,4.96),(-33.6,241.41,5.41),(-26.44,249.37,5.69),(-22.4,253.6,6.47),
            (35.16,211.29,5.96),(40.85,216.96,6.36),(43.34,220.98,6.13),(27.39,210.14,6.47)]:
        tree(x,z,h,4)
    for x in [-72.28,-55.94,65.7,74.12]:
        for z in [187,195,204,210.5,250,259,267,278,288]:
            tree(x+r.uniform(-.39,.39),z+r.uniform(-.58,.58),r.uniform(5.75,8.65),r.choice([0,4,4,5]))
    for x in [-46,-38,31,39]:
        for z in [184,197.14,205.84,260,269,278,289]:
            tree(x+r.uniform(-.4,.4),z,r.uniform(4.3,6.44),r.choice([4,5]))
    # East lawn. Rows follow the pavement on either side of the paths.
    section('09 Park/图书馆东草坡与喷灌')
    # Back-project the three palm bases on USER-02. Their crowns frame the
    # library against the sunset on USER-03 without masking the red panels.
    for x,z,h in [(20.83,73.71,16.51),(26,88,17.56),(25.3,97.5,17.25),(24,109,7.07)]:
        tree(x,z,h,2,True,1.98)
    for x,z,h,k in [(63,130.6,8.52,5),(66.3,129,8.27,5),(71.29,126.1,6.31,4),
                     (50.3,117.85,5.08,2),(58.8,114.18,4.85,2),(66.37,111.06,8.86,5),
                     (76.03,100.39,7.91,5),(79.78,100.04,4.48,5),(91.42,91.73,4.36,4)]:
        tree(x,z,h,k,False)
    for x,z,h,k in [(71,70,6,4),(74,64,8.16,5),(86,58,5.97,5),(89,46,6.02,4),(94.1,34.1,6.52,5),
         (92,22,4.62,4),(95,13,4.52,5),(78,27,5.81,5),(77,39,5.21,4),(76,-24,7.21,4),
         (81,-40,7.52,5),(102,-28,7.03,0),(128,22,7.46,5),(130,17,8.16,4),(138,12,6.81,5),
         (106,77,5.84,4),(109,82,7.38,5),(119,123,5.62,5),(112,127,7.68,4),(119,139,9.43,0),
         (133,153,9.19,0),(120,153,8.59,5),(135,163,6.43,4),(175,151,6.45,0)]:
        tree(x,z,h,k)
    for z in [5.66,-17.7]:
        for x in range(151,269,12):
            tree(x,z,r.uniform(5.6,9.45),r.choice([0,2,5]))
    for x in range(99,270,11):
        tree(x,164+r.uniform(-1.8,1.6),r.uniform(6.3,9.66),r.choice([0,1,3,4,5]))
    for x in [254,261]:
        for j in range(14):
            tree(x,17+j*10,r.uniform(6.72,10.41),r.choice([0,1,3,4,5]))
    for u in range(11):
        for v in range(10):
            x=146.6+u*8.357;z=58.35+v*9.35
            ht=.101+r.uniform(-.028,.023)
            post('rail',x,z,.007,.022,ht,6,.017)
            post('graniteJet',x,z,.006+ht,.029,.022,6)
    for x,z in [(117,81),(99.68,62),(99.9,57.5),(127,90.1),(122,93.45),(115.32,85),(100.7,16.01),(103.6,19.98)]:
        if lake.distance(Point(x,z))<.8:continue
        oval('stone',x,z,.188,r.uniform(.88,2.21),r.uniform(.78,1.61),r.uniform(.95,1.66),7,3)

def low_garden(shrub):
    r=random.Random(261011)
    # Shaped hedge strips above the sloping grass apron.
    for rot in [0,pi/2,pi,3*pi/2]:
        def pos(u,v):return u*cos(rot)-v*sin(rot),u*sin(rot)+v*cos(rot)
        for s in [-1,1]:
            for j in range(17):
                shrub(*pos(s*(21.77+j*1.39),56.78+r.uniform(-.14,.12)),.79,1.83,0,3.58)
            for j in range(12):
                v=57.27+j*1.115
                shrub(*pos(s*22.07,v),r.uniform(.45,.72),1.28,4,3.65-3.52*(v-57)/13-.05)
            for j in range(13):
                v=58.81+r.random()*7.11
                shrub(*pos(s*r.uniform(23.9,35.86),v),r.uniform(.23,.62),1.51,j%2,3.65-3.52*(v-57)/13-.09)
        if rot:
            for i in range(-6,7):shrub(*pos(i*1.32,56.7),.82,1.82,0,3.6)
    for x in (32.3,41.6,-38,-46):
        for z in [251.8,256.1,260.33,264.6,268.94,273.23,277.4,281.77,286]:
            shrub(x,z,1.28,1.54,0,.035)
            post('bark',x,z,.032,.056,.44)
    for i in range(275):
        x=r.uniform(90,254);z=r.uniform(27,154)
        if x<154 and (lake.distance(Point(x,z))<.57 or z>85):continue
        shrub(x,z,r.uniform(.048,.109),r.uniform(.093,.22),3,.009)
