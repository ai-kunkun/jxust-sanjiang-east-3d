"""Compact glTF from the actual Blender loop triangles. No renderer plug-in needed."""
import json,struct
from transport import fixed_positions,flat_normals,pack as pack_web
from collections import defaultdict
import numpy as np
from geometry import ROOT, colors

def linear(hexcode):
    rgb=[int(hexcode[i:i+2],16)/255 for i in (0,2,4)]
    return [x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in rgb]

def export_glb(objects):
    bins=defaultdict(list)
    for ob in objects:
        mesh=ob.data
        mesh.calc_loop_triangles()
        pos=np.empty((len(mesh.vertices),3),dtype=np.float32)
        mesh.vertices.foreach_get('co',pos.ravel())
        pos=pos[:,[0,2,1]]
        pos[:,2]*=-1
        count=len(mesh.loop_triangles)
        idx=np.empty((count,3),dtype=np.int32)
        mat=np.empty(count,dtype=np.int32)
        mesh.loop_triangles.foreach_get('vertices',idx.ravel())
        mesh.loop_triangles.foreach_get('material_index',mat)
        for i,m in enumerate(mesh.materials):
            rows=idx[mat==i]
            if len(rows):bins[m.name].append(pos[rows])
    data=bytearray()
    doc={'asset':{'version':'2.0','generator':'JXUST East / Blender 4.5 · metres',
                  'copyright':'Map data © OpenStreetMap contributors, ODbL 1.0. See SOURCES.md'},
         'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'name':'Sanjiang East','mesh':0}],
         'meshes':[{'primitives':[]}],'materials':[],'bufferViews':[],'accessors':[],'buffers':[]}
    def add(arr,kind,ctype,target,bounds=False):
        while len(data)%4:data.append(0)
        view=len(doc['bufferViews'])
        doc['bufferViews'].append(dict(buffer=0,byteOffset=len(data),byteLength=arr.nbytes,target=target))
        data.extend(arr.tobytes())
        a=dict(bufferView=view,componentType=ctype,type=kind,count=len(arr))
        if bounds:a.update(min=arr.min(0).tolist(),max=arr.max(0).tolist())
        doc['accessors'].append(a)
        return len(doc['accessors'])-1
    total=0
    for name,sections in sorted(bins.items()):
        tri=np.round(np.concatenate(sections),4)
        n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        length=np.linalg.norm(n,axis=1)
        ok=length>1.e-7
        if not ok.any():continue
        normals=n[ok]/length[ok,None]
        total+=len(normals)
        combined=np.concatenate([tri[ok].reshape(-1,3),np.round(np.repeat(normals,3,axis=0),5)],axis=1)
        verts,index=np.unique(combined,axis=0,return_inverse=True)
        idx32=len(verts)>65534
        iv=add(index.reshape(-1).astype('<u4' if idx32 else '<u2'),'SCALAR',5125 if idx32 else 5123,34963)
        pos=fixed_positions(verts[:,:3])
        positions=add(pos,'VEC3',5126,34962,True)
        normals=add(flat_normals(pos,index.reshape(-1)),'VEC3',5126,34962)
        attrs={'POSITION':positions,'NORMAL':normals}
        shiny=name in ['verdigris','graniteJet','blackWater','rib','ribShade','glass','curtain','water','pool','pane','greenGlass']
        mat={'name':name,'doubleSided':True,
             'pbrMetallicRoughness':{'baseColorFactor':linear(colors[name])+[1.0],
            'metallicFactor':.24 if shiny else .04,'roughnessFactor':.22 if shiny else .84}}
        doc['meshes'][0]['primitives'].append(dict(attributes=attrs,indices=iv,material=len(doc['materials'])))
        doc['materials'].append(mat)
    while len(data)%4:data.append(0)
    doc['buffers'].append({'byteLength':len(data)})
    js=json.dumps(doc,ensure_ascii=False,separators=(',',':')).encode('utf-8')
    js+=b' '*((-len(js))%4)
    pack=struct.pack
    raw=pack('<4sII',b'glTF',2,28+len(data)+len(js))+pack('<I4s',len(js),b'JSON')+js+pack('<I4s',len(data),b'BIN\x00')+data
    p=ROOT/'models/east.glb';p.write_bytes(raw)
    # Avoid .gz extension, to prevent transparent HTTP decompression on some hosts.
    zipped=pack_web(raw)
    (ROOT/'assets/east.bin').write_bytes(zipped)
    print('Exported',total,'triangles,',len(raw),'bytes in GLB,',len(zipped),'over the wire',flush=True)
