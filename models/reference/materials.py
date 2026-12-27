"""Compile the four Poly Haven textures and the V08 entrance inscription.
Requires FFmpeg with libwebp. Source JPEG bytes are matched to their recorded
checksums; no downloaded asset or local path is needed at web runtime.
"""
import argparse,json,hashlib,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]

def encode(source,dest,temp,ff):
    names=['leafy_grass','granite_tile_04','sandstone_blocks_08','worn_asphalt']
    manifest=''.join(path.read_text(encoding='utf-8') for path in (source/'Sources').glob('*.json'))
    cmd=[ff,'-hide_banner','-loglevel','error','-y']
    flags=['-c:v','libwebp','-compression_level','5','-frames:v','1','-map_metadata','-1']
    inputs=[]
    for name in names:
        path=temp/(name+'.jpg')
        if hashlib.md5(path.read_bytes()).hexdigest() not in manifest:raise ValueError(name)
        inputs+=['-i',str(path)]
    stages=';'.join(f'[{i}:v]scale=768:768:flags=lanczos,format=yuv420p[a{i}]' for i in range(4))
    stages+=';[a0][a1][a2][a3]xstack=inputs=4:layout=0_0|768_0|0_768|768_768'
    subprocess.run(cmd+inputs+['-filter_complex',stages]+flags+['-quality','80',str(dest/'materials.webp')],check=True)
    subprocess.run(cmd+['-i',str(temp/'inscription.png')]+flags+['-quality','89',str(dest/'inscription.webp')],check=True)
    # The original face UVs are affine (orthographic stone projection).
    # Fit them to the millimetre-quantized world positions for use by the shader.
    import numpy as np
    mesh=next(m for m in json.loads((temp/'scene.json').read_text())['meshes'] if '地标原石' in m['name'])
    data=np.load(temp/f"mesh-{mesh['id']}.npz")
    p=data['p']@data['poses'][0,:,:3].T+data['poses'][0,:,3]
    uv=json.loads((temp/'stone-uv.json').read_text())
    coords=p[[int(x) for x in uv]]
    xy=np.column_stack([coords[:,0],coords[:,2],np.ones(len(coords))])
    solved=np.linalg.lstsq(xy,np.asarray(list(uv.values())),rcond=None)[0]
    print('Stone projection',solved,'max absolute UV error',np.abs(xy@solved-np.asarray(list(uv.values()))).max())

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('source',type=Path)
    cli.add_argument('intermediate',type=Path)
    cli.add_argument('--dest',type=Path,default=ROOT/'assets')
    cli.add_argument('--ffmpeg',default='ffmpeg')
    a=cli.parse_args()
    encode(a.source,a.dest,a.intermediate,a.ffmpeg)
