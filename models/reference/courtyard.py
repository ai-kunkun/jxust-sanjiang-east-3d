"""Estimated west elevation and distant context from the plaza view.

All changes are made in the derivative stream. Retain the source building
centres, the existing perimeter of Yuedao and the geometry of the red seal.
"""
import numpy as np
from photo_details import STONE,JOINT,BLACK,CAP,GLAZING,SILVER
from planting import Detail

CENTRE = 228.112

def refit(name, p):
    """Move connected frame, door, glass, lintel and signage together.

    Piecewise interpolation leaves the outside corners and rear wings in
    place. Input here is Three.js (east, height, south).
    """
    if not name.startswith(('阅道楼 |','阅道楼 ·')):
        return
    facade = np.clip((117.-p[:,0])/15.,0.,1.)
    offset = p[:,2]-CENTRE
    shift = np.interp(np.abs(offset),[0.,7.28,10.05,11.52,24.4,32.,42.],
                      [0.,2.61,4.,4.08,1.,.46,0.])
    p[:,2] += np.sign(offset)*shift*facade
    # The photograph shows the parapet of the portal at about 9/10 of
    # the side eaves. Use the same datum for the window and roof groups.
    y=p[:,1]
    p[:,1]=y+np.maximum(0,y-.38)*(.13+.075*facade*np.clip((24.-abs(offset))/9.,0.,1.))

def edges():
    """Sandstone returns, layered cornice, spandrels and deeply set windows."""
    g=Detail()
    def block(m,x,z,h,dx,dz,dy):
        i=len(g.p)
        g.p.extend((x+a*dx*.5,-CENTRE-z+b*dz*.5,h+c*dy) for c in (0,1)
                   for a,b in ((-1,-1),(1,-1),(1,1),(-1,1)))
        for a,b,c,d in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
            g.f.extend(((i+a,i+b,i+c),(i+a,i+c,i+d)))
            g.k.extend((m,m))
    # Secondary stone surround in front of the existing aluminium reveal.
    for side in (-1,1):
        block(0,95.05,side*13.59,.39,.58,2.72,22.43)
        block(0,94.414,side*12.27,.41,.34,.43,18.56)
        block(3,94.45,side*12.27,.38,.49,.54,.64)
        block(1,94.742,side*14.93,.49,.054,.081,22.06)
        block(0,95.91,side*15.47,.41,1.82,1.01,22.26)
        # Secondary stone frames along the darker glazed side links.
        for k in range(1,5):
            block(1,97.61,side*19.98,.14+5.38*k,.82,8.04,.59)
        for k in range(1,4):
            block(1,97.59,side*(15.71+k*2.13),.47,.58,.28,21.)
        # A continuous pale return hides the earlier repetitive stripes
        # along the outermost piers, except for the central three openings.
        for a in (-1,1):
            block(0,89.341,side*(33.13+a*4.63),.44,.81,6.91,19.38)
            block(0,88.863,side*(33.13+a*6.16),.47,.33,1.45,19.4)
            block(1,88.969,side*(33.13+a*5.38),.51,.122,.07,18.6)
            block(3,88.773,side*(33.13+a*6.16),.44,.68,1.59,.79)
        block(0,89.41,side*33.13,.41,.66,2.88,19.24)
        # Tall end piers. The base follows the existing right-angled wing.
        for h in (3.13,8.51,13.82):
            block(4,88.973,side*33.13,h,.108,1.86,2.25)
            block(2,88.885,side*33.13,h+.62,.10,1.83,.077)
            block(2,88.881,side*33.13,h,.102,.084,2.24)
            for a in (-1,1):
                block(1,88.968,side*33.13+a*.99,h,.156,.13,2.26)
        for a in (-1,1):
            block(0,89.068,side*(33.13+a*2.29),.5,.65,1.54,18.26)
            block(3,88.954,side*(33.13+a*2.29),.38,.91,1.77,.79)
        for x,h,w,t in [(89.06,18.75,1.05,.19),(88.99,18.94,1.31,1.04),(88.97,19.98,1.44,.23)]:
            block(0,x,side*32.69,h,w,17.49,t)
    block(0,95.54,0,21.595,1.51,30.28,1.72)
    block(3,95.53,0,23.318,1.79,30.53,.21)
    block(0,95.103,0,18.31,.572,24.73,.57)
    block(3,94.844,0,18.16,.628,25.07,.179)
    block(1,94.797,0,18.95,.123,24.81,.096)
    return g.output()

def rows():
    return [({'name':'教学区 | 阅道楼西面石材檐口与窗套','role':'main',
              'ids':[STONE,JOINT,BLACK,CAP,GLAZING,SILVER]},edges)]

def skyline(temp, rows):
    """Select lower-rise blocks in the schematic eastern background.

    The campus model beyond its own boundary is illustrative. Preserve the
    estimated street grid and substitute the low-rise module at selected lots.
    """
    by_id={r['id']:r for r in rows if r['name'].startswith('校外 | 住宅单元')}
    assert sorted(by_id)==list(range(194,201))
    placements={i:[] for i in by_id}
    low={(800,362):194,(956,362):194,(397,644):194,(626,724):194,
         (626,632):194,(730,288):194,(809,435):194,(886,362):194,
         (626,894):194,(793,288):194,(473,716):194,(626,810):194}
    for i in by_id:
        with np.load(temp/('mesh-%d.npz'%i)) as data:
            for m in data['poses']:
                k=(round(float(m[0,3])),round(float(-m[1,3])))
                target=low.get(k,i)
                n=m.copy()
                if target!=i:
                    n[2,2]=.86 if k[1]>500 else 1.05
                if k==(473,624):
                    # Single taller building visible just above the gym roof.
                    n[0,3]+=27.
                    n[2,2]*=1.12
                placements[target].append(n)
    # V08 stores vents separately, on the same transform as each shell.
    result={i:np.array(v) for i,v in placements.items()}
    for i in by_id:
        with np.load(temp/('mesh-%d.npz'%(i-56))) as vents, np.load(temp/('mesh-%d.npz'%i)) as shell:
            if not np.allclose(vents['poses'],shell['poses']):
                raise ValueError('Incompatible V08 roof alignment')
        result[i-56]=result[i]
    return result
