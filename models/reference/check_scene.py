"""Reopen and verify the public Blender derivative, optionally rendering a still."""
from pathlib import Path
import argparse,json
import bpy
from math import atan,degrees
from mathutils import Quaternion, Vector
from collections import Counter

def compare(sc,source):
    """Compare every Blender frame to a pose file saved by scripts/capture.mjs."""
    from math import pi
    track=json.loads(source.read_text())
    assert track['fps']==sc.render.fps and len(track['frames'])==sc.frame_end
    assert track['width']*9==track['height']*16
    base=Quaternion((1,0,0),pi*.5)
    worst=[0.,0.,0.]
    bpy.context.window.scene=sc
    for j,(x,h,z,a,b,c,w,fov) in enumerate(track['frames']):
        sc.frame_set(j+1)
        cam=sc.camera
        position=Vector((x,-z,h))
        q=base@Quaternion((w,a,b,c))
        expected=degrees(2*atan(.5625*18/cam.data.lens))
        orientation=min((q-cam.rotation_quaternion).magnitude,(q+cam.rotation_quaternion).magnitude)
        errors=((cam.location-position).length,orientation,abs(expected-fov))
        worst=list(map(max,worst,errors))
        if (j+1)%600==0:print('Compared',j+1,'/',sc.frame_end,flush=True)
    # The renderer avoids new projection matrices for changes below .01 degrees.
    print('Maximum deviation',source.name,'[metres, quaternion norm, degrees]',worst,flush=True)
    assert worst[0]<.0002 and worst[1]<.00008 and worst[2]<.011,worst
    sc.frame_set(1)
    return worst

def verify(path,out=None,shot='A01',width=960,samples=6,require_rail=False,match=None):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    scenes=sorted(bpy.data.scenes,key=lambda x:x.name)
    assert len(scenes)==5 if require_rail else len(scenes) in (4,5)
    lake,pair=scenes[-2:]
    assert lake.camera.name.startswith('sunset') and len(pair.timeline_markers)==2
    assert lake.render.resolution_x*642==lake.render.resolution_y*1460
    assert pair.render.resolution_x*3==pair.render.resolution_y*4
    assert lake['east_twilight']==1.
    base,film=scenes[:2]
    assert base.camera.name.startswith('A01')
    assert len([o for o in base.objects if o.type=='CAMERA'])==67
    assert len(film.timeline_markers)==12 and film.frame_end==1800
    assert base['乔木点位']==10082 and base['地被点位']==17703
    for im in bpy.data.images:
        if im.source=='FILE':
            assert im.packed_file is not None and im.filepath.startswith('//'),im.name
            assert all(p.filepath==im.filepath for p in im.packed_files)
    assert not list(bpy.utils.blend_paths(absolute=False,packed=False)),list(bpy.utils.blend_paths(absolute=False,packed=False))
    fixed={o.name[:3]:o for o in base.objects if o.type=='CAMERA'}
    assert (fixed['A01'].location-Vector((125.892,-151.716,1.56))).length<.001
    print('Scenes',[(s.name,len(s.objects),s.frame_end) for s in scenes],flush=True)
    print('Packed images',[(im.name,im.filepath) for im in bpy.data.images if im.source=='FILE'])
    bpy.context.window.scene=film
    for i in range(1,1801,37):
        film.frame_set(i)
        marker=max((m for m in film.timeline_markers if m.frame<=i),key=lambda m:m.frame)
        assert film.camera==marker.camera
        assert abs(film.camera.rotation_quaternion.magnitude-1)<.002
    film.frame_set(1530)
    assert film['east_snow']>.99
    if match:compare(film,match/'V08-flight.json')
    if len(scenes)==5:
        ride=scenes[2]
        bpy.context.window.scene=ride
        assert len([o for o in ride.objects if o.name.startswith('车厢 ')])==4
        assert ride.frame_end in (3600,1650)
        for i in (1,ride.frame_end//2,ride.frame_end):
            ride.frame_set(i)
            assert (ride.camera.location-ride.objects['车厢 1'].location).length<2
        ride.frame_set(round(ride.frame_end*.87))
        assert ride['east_snow']>.95
        if match:compare(ride,match/('V08-ride.json' if ride.frame_end==3600 else 'V08-lake.json'))
    bpy.context.window.scene=base
    bpy.context.view_layer.update()
    expected=sum(o['点位数量'] for o in base.objects if '点位数量' in o)
    dg=bpy.context.evaluated_depsgraph_get()
    count=Counter()
    for inst in dg.object_instances:
        if inst.is_instance:count[inst.object.name]+=1
    print('Plant instances',sum(count.values()),'of',expected,'points',flush=True)
    if sum(count.values())<expected:
        print('Instance totals by source',count,flush=True)
    assert sum(count.values())>=expected
    print('Verified',len(bpy.data.meshes),'meshes,',len(bpy.data.materials),'materials',flush=True)
    if out:
        chosen=base
        if shot.startswith('F:'):
            chosen=film
        elif shot.startswith('R:'):
            chosen=scenes[2]
        elif shot in ('sunset','lawn','plaza'):
            chosen=lake if shot=='sunset' else pair
        else:base.camera=fixed[shot]
        bpy.context.window.scene=chosen
        if chosen in (lake,pair):
            chosen.frame_set(2 if shot=='plaza' else 1)
            assert chosen.camera.name.startswith(shot)
        elif chosen!=base:chosen.frame_set(int(shot.split(':')[1]))
        chosen.render.engine='CYCLES'
        chosen.cycles.device='CPU';chosen.cycles.samples=samples
        height=round(width*chosen.render.resolution_y/chosen.render.resolution_x)
        chosen.render.resolution_x=width;chosen.render.resolution_y=height
        out.parent.mkdir(parents=True,exist_ok=True)
        chosen.render.threads_mode='FIXED';chosen.render.threads=4
        chosen.render.filepath=str(out.resolve())
        bpy.ops.render.render(write_still=True)
        assert out.stat().st_size>20000
        print('Rendered',out,flush=True)

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('file',type=Path)
    cli.add_argument('--rail',action='store_true')
    cli.add_argument('--match',type=Path,help='Directory with web flight and ride JSON camera files')
    cli.add_argument('--out',type=Path)
    cli.add_argument('--shot',default='A01')
    cli.add_argument('--width',type=int,default=960)
    cli.add_argument('--samples',type=int,default=6)
    a=cli.parse_args()
    verify(a.file,a.out,a.shot,a.width,a.samples,a.rail,a.match)
