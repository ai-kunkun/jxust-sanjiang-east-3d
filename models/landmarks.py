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
    for i,mat in zip([-1,0,1],['flagL','flagC','flagR']):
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
                for j in range(10):face('flagStar',[star(j),star(j-1),(*flag(u,v)[:1],flag(u,v)[1]+.045,flag(u,v)[2])])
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
    from plaza import monument
    monument()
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
    from reading import reading_hall
    reading_hall(terrace)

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
