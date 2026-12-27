"""Filter an OpenStreetMap XML extract into the local site grid.
Usage: python scripts/survey.py map.osm (optional, a snapshot is included).
"""
import xml.etree.ElementTree as ET
import json, math, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = (114.75879656, 25.79623374)
ROT = 28.73
c, s = math.cos(math.radians(ROT)), math.sin(math.radians(ROT))
def point(n):
    e = (float(n.get('lon')) - ORIGIN[0])*100270.0
    n = (float(n.get('lat')) - ORIGIN[1])*110777.0
    return [round(c*e+s*n,2), round(s*e-c*n,2)]

def tags(el):
    return {t.get('k'): t.get('v') for t in el.findall('tag') if t.get('k') in
            ('name','building','height','leisure','sport','water','bridge','highway','area')}

def extract(path,context=None):
    doc=ET.parse(path)
    nodes={n.get('id'):point(n) for n in doc.findall('node')}
    ways={}
    ranges=[(637743986,637743987),(1491818549,1491818570),(1491818588,1491818598),
            (1491861484,1491861555),(1491875288,1491875305),(1492523278,1492523286),
            (1592851636,1592851645)]
    surroundings = {637743973,637743974,637743977,637743979,637743980,770004519,
       780818074,802126323,802126325,979760318,981945640,981946603,1460263418,1460263419,
       1460263420,1460263421,1460263425,1463897116,1463897117,1463897118,1463897119,
       1491799020,1491818543,1491818544,1492119684,1492227852,1584978301,1585444213,1585444214}
    for w in doc.findall('way'):
        ident=int(w.get('id'))
        if ident not in surroundings and not any(a<=ident<=b for a,b in ranges):continue
        p=[nodes[n.get('ref')] for n in w.findall('nd')]
        ways[ident]=dict(**tags(w),v=int(w.get('version')),date=w.get('timestamp')[:10],p=p)
        if ident in surroundings:ways[ident]['context']=True
    for r in doc.findall('relation'):
        members=[(int(m.get('ref')),m.get('role')) for m in r.findall('member') if m.get('type')=='way']
        if not all(i in ways for i,role in members):continue
        for i,role in members:
            if role=='outer':
                ways[i].update(**tags(r),relation=int(r.get('id')),holes=[j for j,t in members if t=='inner'])
    assert ways[1491861502]['name']=='图书馆' and 'building' in ways[1491861518]
    data={'attribution':'© OpenStreetMap contributors · ODbL 1.0','origin':ORIGIN,'angle':ROT,'ways':ways}
    if context:
        atlas=ET.parse(context)
        index={n.get('id'):point(n) for n in atlas.findall('node')}
        river={}
        for w in atlas.findall('way'):
            ident=int(w.get('id'))
            if ident not in (50062182,638123772):continue
            river[ident]=dict(**tags(w),v=int(w.get('version')),date=w.get('timestamp')[:10],
                              p=[index[n.get('ref')] for n in w.findall('nd')])
        assert len(river)==2
        (ROOT/'data/river.json').write_text(json.dumps(river,ensure_ascii=False,separators=(',',':'))+'\n')
    (ROOT/'data/osm.json').write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n')

if __name__=='__main__': extract(*sys.argv[1:])
