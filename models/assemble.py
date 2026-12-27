"""Make one shared, deterministic scene before writing Blender and glTF."""
from geometry import *
from architecture import academic
from landscape import landscape,stadium,plant,furniture,ranges
from landmarks import stone,sculpture
from planting import garden
from entrances import gardens
from mobility import mobility
from district import hinterland
def generate():
    landscape()
    stone()
    sculpture()
    academic()
    stadium()
    gardens()
    mobility()
    furniture()
    plant()
    garden()
    hinterland()
    ranges()
    print('Geometry:',len(site['buildings']),'building volumes,',len(site['trees']),'trees,',
          len(site['lights']),'lights,',sum(sum(map(len,g.values())) for g in parts.values()),'faces',flush=True)
    def normal(v):
        if isinstance(v,(float,np.floating)):return round(float(v),4)
        if isinstance(v,(list,tuple)):return [normal(i) for i in v]
        if isinstance(v,dict):return {k:normal(i) for k,i in v.items()}
        return v
    (ROOT/'data/world.json').write_text(json.dumps(normal(site),ensure_ascii=False,separators=(',',':'))+'\n')
if __name__=='__main__': generate()
