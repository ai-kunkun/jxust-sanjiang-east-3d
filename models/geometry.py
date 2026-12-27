"""Site geometry utilities. Authoring space (x, z, height), metres.
The z axis points towards Nanyang Gate. All faces use outward normals.
"""
from __future__ import annotations
from pathlib import Path
from collections import defaultdict
from math import cos, sin, pi, hypot, sqrt, atan2, tau
from functools import lru_cache
import json, math, random
import shapely.affinity
import numpy as np
import shapely as sh
from shapely.geometry import box as rect, Polygon, LineString, Point
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen

ROOT = Path(__file__).resolve().parents[1]
source = json.loads((ROOT/'data/osm.json').read_text())
ways = {int(i):v for i,v in source['ways'].items()}
rng = random.Random(1958)
# Color swatches are sRGB. The same names are used by the WebGL shaders.
colors = {
 'limestone':'dec5a6','cement':'d1bfad','graniteJet':'252325','verdigris':'435455',
 'rib':'be9f80','ribShade':'887464','mullion':'413b34','cap':'b5a89b','seal':'ae3432','blackWater':'131e21',
 'bike':'05c2c1','carmine':'c21c39','ridge':'99999c','tileBlue':'465670','reveal':'72594a',
 'flagL':'eab238','flagC':'d51f15','flagR':'2567a0','flagStar':'ffd03d',
 'lantern':'afd7e5','litSign':'fafafa',
 'sand':'e5caa0','cream':'f1e3cd','trim':'fbf6ea','fins':'afac9f','shade':'8b7b6a',
 'slate':'394455','tile':'3c495c','dark':'24313b','steel':'819295','rail':'343b41',
 'copper':'9f5143','ruby':'bf332c','red':'bc2227','ink':'4f3b2b','inscription':'d32213',
 'brick':'b77b61','terracotta':'ce785a','recess':'504c47','mortar':'c6b8a2',
 'glass':'315468','pane':'244255','curtain':'40687b','greenGlass':'366771',
 'atlantic':'184661','ivory':'edeae2','tangerine':'f4782b','stone':'a7977e',
 'silver':'cfd6d4','granite':'3a383b','paving':'d8cfc3','pale':'eee1cc','stripe':'b5614c',
 'concrete':'a8a6a1','path':'c4b9a8','asphalt':'575963','paint':'fff9e2',
 'lawn':'78a441','green':'658457','grass':'71984c','marsh':'517a40','earth':'817e59',
 'hedge':'496b37','shrub':'6c943d','bush':'31583b','bark':'69533c','leaf':'689145',
 'track':'b75646','field':'569857','mow':'619f59','tennis':'517f93','court':'65978e',
 'river':'518782','water':'508a84','pool':'67b9c9','lamp':'ffdfa3','gold':'ecb550','blue':'2567a0',
 'wood':'99633f','context':'c9c3b8','contextWin':'849eab','hill':'87a9b6','skyHill':'9dbacc',
 'pink':'e39782','white':'fcfaf3','clay':'c08057','rose':'b7445d','mud':'705d43'
}
parts=defaultdict(lambda:defaultdict(list))
site=dict(origin=source['origin'],angle=source['angle'], buildings=[], water=[], roads=[], bridges=[],
          obstacles=[],trees=[],lights=[],steps=[],courts=[],plots=[],markers=[],paths=[])
group="Ground"
def section(name):
    global group
    group=name

def point(x,z,h=0.):return (x,z,h)
def poly(id):
    w=ways[id]
    return Polygon(w['p'],[ways[h]['p'] for h in w.get('holes',[])]).buffer(0)
def rings(p): return [list(p.exterior.coords)[:-1]]+[list(h.coords)[:-1] for h in p.interiors]
def pieces(g):
    if g.is_empty:return
    if g.geom_type=='Polygon':yield orient(g,sign=-1.)
    elif hasattr(g,'geoms'):
        for p in g.geoms:yield from pieces(p)
def centerRect(x,z,w,d):return rect(x-w/2,z-d/2,x+w/2,z+d/2)
def pairs(p):return zip(p,p[1:]+p[:1])
def step(a,b,k):return tuple(x+(y-x)*k for x,y in zip(a,b))
def face(m,pts):
    if len(pts)>=3:parts[group][m].append(tuple(pts))
def lid(m,p,h,flip=False):
    for piece in pieces(p):
        if piece.area<.00001:continue
        if len(piece.exterior.coords)<=5 and not piece.interiors and piece.convex_hull.area-piece.area<.00001:
            verts=list(piece.exterior.coords)[:-1]
            face(m,[(x,z,h) for x,z in (verts[::-1] if flip else verts)])
            continue
        for tri in sh.constrained_delaunay_triangles(piece).geoms:
            if tri.area<1e-7:continue
            v=list(tri.exterior.coords)[:3]
            if bool(tri.exterior.is_ccw)!=flip:v.reverse()
            face(m,[(x,z,h) for x,z in v])
def sides(m,p,lo,hi):
    for piece in pieces(p):
        for loop in rings(piece):
            for a,b in pairs(loop):
                face(m,[(*a,lo),(*b,lo),(*b,hi),(*a,hi)])
def solid(m,p,lo,hi,bottom=False,top=None):
    sides(m,p,lo,hi)
    lid(top or m,p,hi)
    if bottom: lid(m,p,lo,True)
def block(m,x,z,y,w,d,h,angle=0,base=False):
    a,b=cos(angle)*w*.5,sin(angle)*w*.5
    c,e=-sin(angle)*d*.5,cos(angle)*d*.5
    p=[(x-a+c,z-b+e),(x+a+c,z+b+e),(x+a-c,z+b-e),(x-a-c,z-b-e)]
    if h>0:
        for v,u in pairs(p):face(m,[(*v,y),(*u,y),(*u,y+h),(*v,y+h)])
        if base:face(m,[(*v,y)for v in p[::-1]])
    face(m,[(*v,y+h)for v in p])
def bar(m,a,b,y,d,h,base=False):
    x,z=a; dx,dz=b[0]-x,b[1]-z
    block(m,x+dx/2,z+dz/2,y,hypot(dx,dz),d,h,atan2(dz,dx),base)
def segment(m,a,b,r,sides=6,r2=None,cap=False):
    # Oriented cylinder between arbitrary 3D points
    ax,az,ay=a; dx,dz,dy=b[0]-ax,b[1]-az,b[2]-ay
    dl=sqrt(dx*dx+dz*dz+dy*dy)
    if dl<1e-6:return
    dx,dz,dy=dx/dl,dz/dl,dy/dl
    k=hypot(dx,dz)
    if k<1e-6:u=(1.,0.,0.)
    else:u=(-dz/k,dx/k,0.)
    ux,uz,uy=u
    v=(dy*uz-dz*uy,dx*uy-dy*ux,dz*ux-dx*uz)
    p=[];q=[]
    for j in range(sides):
        t=tau*j/sides
        vec=tuple(cos(t)*n+sin(t)*l for n,l in zip(u,v))
        p.append(tuple(x+r*y for x,y in zip(a,vec)))
        q.append(tuple(x+(r2 if r2!=None else r)*y for x,y in zip(b,vec)))
    for i in range(sides):face(m,[p[i-1],p[i],q[i],q[i-1]])
    if cap:face(m,q);face(m,p[::-1])
def post(m,x,z,y,r,h,n=8,rt=None):
    segment(m,(x,z,y),(x,z,y+h),r,n,rt,True)
def oval(m,x,z,y,w,d,h,n=16,k=5):
    layers=[]
    for i in range(k+1):
        a=pi*(i/k-.5)
        layers.append([(x+w*.5*cos(a)*cos(-j*tau/n),z+d*.5*cos(a)*sin(-j*tau/n),y+h*.5*sin(a)) for j in range(n)])
    for i in range(k):
        for j in range(n):
            p=[layers[i][j-1],layers[i][j],layers[i+1][j],layers[i+1][j-1]]
            face(m,p[1:] if i==0 else p[:3] if i==k-1 else p)
def panel(m,x,z,y,width,height,ang=0):
    dx=cos(ang)*width/2;dz=sin(ang)*width/2
    face(m,[(x-dx,z-dz,y),(x+dx,z+dz,y),(x+dx,z+dz,y+height),(x-dx,z-dz,y+height)])
def annulus(m,x,z,y,R,r,n=72):
    for j in range(n):
        a=tau*j/n;b=tau*(j+1)/n
        face(m,[(x+cos(t)*l,z+sin(t)*l,y) for t,l in [(a,r),(b,r),(b,R),(a,R)]])
def obstacle(x,z,w,d,h=2,angle=0,lo=0):
    site['obstacles'].append([x,z,w,d,h,angle,lo])

# Outline a subset of the OFL calligraphy font into true triangle geometry.
class Paths(BasePen):
    def __init__(self,glyphs):super().__init__(glyphs);self.lines=[]
    def _moveTo(self,p):self.lines.append([p])
    def _lineTo(self,p):self.lines[-1].append(p)
    def _qCurveToOne(self,c,b):
        a=self.lines[-1][-1]
        for t in (.25,.5,.75,1.):self._lineTo(step(step(a,c,t),step(c,b,t),t))
    def _curveToOne(self,c,d,b):
        a=self.lines[-1][-1]
        for t in (.2,.4,.6,.8,1.):self._lineTo(step(step(step(a,c,t),step(c,d,t),t),step(step(c,d,t),step(d,b,t),t),t))
    def _closePath(self):pass
font=TTFont(ROOT/'models/fonts/Inscription.ttf')
@lru_cache(None)
def glyph(char):
    gs=font.getGlyphSet()
    pen=Paths(gs)
    gs[font.getBestCmap()[ord(char)]].draw(pen)
    shape=Polygon()
    for ring in pen.lines:
        if len(ring)>2:shape=shape.symmetric_difference(Polygon(ring).buffer(0))
    shape=shape.simplify(5.0,preserve_topology=True)
    bounds=shape.bounds;scale=1/max(bounds[2]-bounds[0],bounds[3]-bounds[1])
    return sh.affinity.scale(sh.affinity.translate(shape,-(bounds[2]+bounds[0])/2,-(bounds[3]+bounds[1])/2),scale,scale,origin=(0,0))
def label(m,text,x,z,y,size,pitch=None,angle=0,depth=0):
    u,v=cos(angle),sin(angle)
    def xyz(a,b,w):return (x+u*a-v*w,z+v*a+u*w,y+b)
    for i,ch in enumerate(text):
        if ch==' ':continue
        o=(i-(len(text)-1)*.5)*(pitch or 1.22*size)
        for p in pieces(glyph(ch)):
            for tri in sh.constrained_delaunay_triangles(p).geoms:
                pts=list(tri.exterior.coords)[:3]
                if not tri.exterior.is_ccw:pts.reverse()
                face(m,[xyz(o+a*size,b*size,depth) for a,b in pts])
            if depth:
                for ring in rings(p):
                    for (a,b),(c,d) in pairs(ring):
                        face(m,[xyz(o+a*size,b*size,0),xyz(o+a*size,b*size,depth),
                                xyz(o+c*size,d*size,depth),xyz(o+c*size,d*size,0)])
def balcony(a,b,y,h=1.1,m='rail',spacing=2):
    n=max(1,round(math.dist(a,b)/spacing))
    for i in range(n+1):
        x,z=step(a,b,i/n);block(m,x,z,y,.08,.08,h)
    for dy in (.26,h):bar(m,a,b,y+dy,.068,.064,True)
