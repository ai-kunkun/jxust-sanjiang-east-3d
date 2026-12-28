"""Reopen a generated campus, then render stills, 360 views or a frame range.

Use the same Python environment as rebuild.py. The source file is never saved.
CUDA_VISIBLE_DEVICES can restrict a worker to a single allocated GPU. On a
shared host, start one worker per *available* GPU and use --shard to split work.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import time

import bpy
from mathutils import Vector


def device(kind, index):
    if kind == 'CPU':
        return 'CPU'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = kind
    prefs.refresh_devices()
    matches = [d for d in prefs.devices if d.type == kind]
    if not 0 <= index < len(matches):
        raise RuntimeError(f'No {kind} device {index}. Found {len(matches)}.')
    selected = matches[index]
    for item in prefs.devices:
        item.use = item.id == selected.id and item.type == kind
    if sum(int(d.use) for d in prefs.devices) != 1:
        raise RuntimeError('Expected exactly one enabled Cycles device.')
    print('DEVICE', kind, selected.name, flush=True)
    return selected.name


def requested(items, fixed, scenes):
    for raw in items.split(','):
        name = raw.strip()
        if name == 'all':
            yield from sorted(fixed)
        elif name in fixed or name in ('lawn', 'sunset', 'plaza'):
            yield name
        elif m := re.fullmatch(r'([FR]):([0-9]+)(?:-([0-9]+))?(?:/([0-9]+))?', name):
            key, lo, hi, stride = m.groups()
            lo, hi, stride = int(lo), int(hi or lo), int(stride or 1)
            if key == 'R' and '03' not in scenes:
                raise ValueError('The selected scene does not include the ride.')
            last = scenes[{'F': '02', 'R': '03'}[key]].frame_end
            if not (1 <= lo <= hi <= last and stride >= 1):
                raise ValueError('Invalid frame interval '+name)
            for frame in range(lo, hi + 1, stride):
                yield f'{key}{frame:04}'
        else:
            raise ValueError('Unknown view '+name)


def activate(key, scenes, fixed):
    if key in fixed:
        sc, frame = scenes['01'], 1
    elif key == 'sunset':
        sc, frame = scenes['04'], 1
    elif key in ('lawn', 'plaza'):
        sc, frame = scenes['05'], (1 if key == 'lawn' else 2)
    else:
        sc, frame = scenes['02' if key[0] == 'F' else '03'], int(key[1:])
    bpy.context.window.scene = sc
    sc.frame_set(frame)
    if key in fixed:
        sc.camera = fixed[key]
    return sc


def spherical(sc, camera):
    # Keep the horizon level and keep the original heading in the image centre.
    lens = camera.copy()
    lens.data = camera.data.copy()
    lens.animation_data_clear()
    lens.data.animation_data_clear()
    sc.collection.objects.link(lens)
    f = camera.matrix_world.to_quaternion() @ Vector((0, 0, -1))
    f.z = 0
    if f.length < .0001:
        f = Vector((0, 1, 0))
    lens.rotation_mode = 'QUATERNION'
    lens.rotation_quaternion = f.to_track_quat('-Z', 'Y')
    lens.data.type = 'PANO'
    lens.data.panorama_type = 'EQUIRECTANGULAR'
    sc.camera = lens
    return lens


def illuminate_paths(scene):
    """One downward light at each lamp, not one per emitting vertex."""
    import numpy as np
    from collections import defaultdict
    from math import radians
    bins = defaultdict(list)
    for obj in scene.objects:
        if obj.type != 'MESH' or not re.search('灯头|庭院照明|宫灯|路灯|广场.*灯', obj.name):
            continue
        slots = [i for i, m in enumerate(obj.data.materials)
                 if re.search('灯罩|泛光灯|投光灯|^28 |^58 |^90 ', m.name)]
        if not slots:
            continue
        verts = {v for face in obj.data.polygons if face.material_index in slots for v in face.vertices}
        for v in verts:
            p = obj.matrix_world @ obj.data.vertices[v].co
            bins[tuple(round(x/2) for x in p)].append(tuple(p))
    points = [np.mean(v, axis=0) for v in bins.values() if len(v) >= 3]
    group = bpy.data.collections.new('22 夜间人行道灯光')
    scene.collection.children.link(group)
    kept = []
    for x, y, h in sorted(points, key=lambda p: -p[2]):
        if not 2.7 < h < 14. or any((x-u)**2+(y-v)**2 < 2.25 for u, v in kept):
            continue
        kept.append((x, y))
        light = bpy.data.lights.new('步道 · 暖白', type='SPOT')
        light.color = (1., .741, .427) if h < 7. else (.973, .884, .712)
        light.energy = 9.2*h*h
        light.spot_size = radians(132)
        light.spot_blend = .81
        light.shadow_soft_size = .37
        # Under the diffuser and offset from the pole's own shadow.
        lamp = bpy.data.objects.new('路灯', light)
        group.objects.link(lamp)
        lamp.location = (x+.26, y-.137, h-.71)
    print('PATH LIGHTS', len(kept), flush=True)


def illuminate_landmarks(scene):
    """Evening lighting study, not a survey of fixture power or switch times.

    Positions follow the sports-light meshes, the stone and stadium envelopes
    in the supplied model. These lights are local to the temporary night scene.
    """
    from math import radians
    group = bpy.data.collections.new("23 夜景 · 场地与地标补光（估算）")
    scene.collection.children.link(group)
    neutral = (.825, .905, 1.)
    warm = (1., .779, .529)

    def lamp(name, start, target, watts, colour=neutral, size=0., angle=91):
        src = bpy.data.lights.new(name, type='AREA' if size else 'SPOT')
        src.color = colour
        src.energy = watts
        if size:
            src.shape = 'RECTANGLE'
            src.size = size
            src.size_y = .42
        else:
            src.spot_size = radians(angle)
            src.spot_blend = .83
            src.shadow_soft_size = .29
        obj = bpy.data.objects.new(name, src)
        group.objects.link(obj)
        obj.location = start
        obj.rotation_euler = (Vector(target) - Vector(start)).to_track_quat('-Z', 'Y').to_euler()

    # Two rows at the 8 track fixtures and 12 court poles. Aim across the
    # playing surface rather than directly into the eye-level cameras.
    for x in (400., 504.):
        for y in (-366., -328., -290., -252.):
            lamp('跑道投光', (x, y, 13.13), (452.+.136*(x-452.), y, .4), 18300., angle=69)
    for y in (-206., -110.):
        for i in range(6):
            x = 412.6 + i*18.3
            lamp('球场照明', (x, y, 9.), (x, -158.+.325*(y+158.), .4), 5700., angle=82)
    # Grazing lights under the perforated white aluminium panels and the
    # orange canopy. Keep small dark gaps between pools on the folded surface.
    for side in (-1, 1):
        for i in range(7):
            x = 195.55+i*15.5
            y = -368.+side*36.
            lamp('体育馆 · 折面', (x, y, 13.4), (x, -368.+side*31., 23.8), 365., (.874, .934, 1.), size=7.4)
            lamp('体育馆 · 首层', (x, y, 9.6), (x, -368.+side*34., 4.), 195., warm, size=4.7)
        for i in range(5):
            x = 242.+side*57.7
            y = -393.4+i*12.7
            lamp('体育馆 · 山墙', (x, y, 13.1), (242.+side*53., y, 22.), 368., size=6.5)
            lamp('体育馆 · 台阶', (x, y, 9.7), (242.+side*59., y, 4.), 369., warm, size=5.)
    # South entrance, plaza and sculpture. Low-output washes reveal the
    # letters and curves without tinting the entire plaza in their colour.
    for x in (-8.4, -2.8, 2.8, 8.4):
        lamp('校名石', (x, -410.9, .89), (x, -407., 2.37), 90., warm, size=3.8)
    for obj in list(scene.objects):
        if obj.name.startswith('南阳门 | 旗帜'):
            centre = sum((obj.matrix_world @ Vector(v) for v in obj.bound_box), Vector()) / 8
            lamp('旗台', centre + Vector((.9, -5., -8.)), centre, 713., angle=49)
    for side in (-1, 1):
        lamp('印纹 · 石阶', (side*6., -234.1, 1.), (side*3., -229., 8.), 429., warm, angle=68)
        lamp('女神 · 基座', (68.+side*6.6, 365.7, 1.7), (68., 362., 8.6), 312., warm, angle=72)
        lamp('桥腹', (-97.5+side*6., -122., .57), (-97.5+side*4., -119., 3.4), 25., warm, size=2.)
    lamp('女神 · 上部', (76., 373., 5.4), (69., 362., 11.), 861., warm, angle=42)
    # The two facades facing away from the lakeside reference are estimates.
    # Use softer grazing light opposite the documented entrance and red wall.
    for i in (-2, -1, 0, 1, 2):
        x = i*7.55
        lamp('图书馆 · 北侧', (x, 51.34, 23.32), (x, 47., 16.5), 154., warm, size=3.65)
        lamp('图书馆 · 西侧', (-51.34, x, 23.32), (-47., x, 16.5), 154., warm, size=3.65)
    lamp('图书馆 · 北阶', (0., 52., 11.7), (0., 55., 3.), 1020., neutral, size=11.)
    # Day and dusk share a distant aerial veil. At night the sky radiance
    # entering that approximation should decrease along with the horizon.
    haze = bpy.data.node_groups.get('赣南 · 远景空气透视')
    if haze:
        for node in haze.nodes:
            if node.type == 'EMISSION':
                node.inputs['Strength'].default_value = .36
    print('ACCENT LIGHTS', len(group.objects), flush=True)


def weather(scenes, mode):
    """Temporarily relight static cameras without changing the source file."""
    if mode == 'original':
        return
    scene = scenes['01']
    def layer(sc, number):
        return next(g for g in sc.collection.children if g.name.startswith(number+' '))
    def sun(sc):
        return next(o for o in layer(sc, '15').objects if o.type == 'LIGHT')
    if mode in ('dusk', 'night'):
        late = scenes['04']
        scene.world = late.world.copy()
        scene.collection.children.unlink(layer(scene, '15'))
        scene.collection.children.link(layer(late, '15'))
        if not any(g.name.startswith('20 ') for g in scene.collection.children):
            scene.collection.children.link(layer(late, '20'))
        scene['east_twilight'] = 1.
        if mode == 'night':
            illuminate_paths(scene)
            illuminate_landmarks(scene)
            scene.view_settings.exposure = .61
            scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value = .116
            light = sun(scene)
            light.data = light.data.copy()
            light.data.energy = .229
            light.data.color = (.471, .604, 1.)
            light.rotation_euler = Vector((.52, -.15, -.73)).to_track_quat('-Z', 'Y').to_euler()
            # Keep moonlit surfaces cool, with the original warm lamp colour.
            b = scene.world.node_tree.nodes['Background']
            t = scene.world.node_tree
            node = t.nodes.new('ShaderNodeMixRGB')
            node.blend_type = 'MULTIPLY'
            node.inputs[0].default_value = 1.
            node.inputs[2].default_value = (.214, .419, .989, 1.)
            t.links.new(b.inputs['Color'].links[0].from_socket, node.inputs[1])
            t.links.new(node.outputs[0], b.inputs['Color'])
    if mode == 'snow':
        scene['east_snow'] = 1.
        scene['east_twilight'] = .465
        light = sun(scene)
        light.data = light.data.copy()
        light.data.energy = 1.56
        light.data.color = (.764, .838, 1.)
        scene.world = scene.world.copy()
        nodes = scene.world.node_tree.nodes
        nodes['Background'].inputs['Strength'].default_value = .373
        if nodes.get('cloud-cover'):
            nodes['cloud-cover'].outputs[0].default_value = .904


def render(args):
    start = time.perf_counter()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if not args.file.is_file() or args.file.suffix.lower() != '.blend':
        raise FileNotFoundError(args.file)
    bpy.ops.wm.open_mainfile(filepath=str(args.file.resolve()), load_ui=False, use_scripts=False)
    scenes = {s.name[:2]: s for s in bpy.data.scenes}
    fixed = {o.name[:3]: o for o in scenes['01'].objects if o.type == 'CAMERA'}
    if len(fixed) != 67:
        raise ValueError('Expected a complete East Garden HD build.')
    ratios = {sc.name: sc.render.resolution_y / sc.render.resolution_x for sc in scenes.values()}
    shard, total = map(int, args.shard.split('/'))
    if not 1 <= shard <= total:
        raise ValueError('Use --shard 1/3, 2/3 or 3/3, for example.')
    keys = list(dict.fromkeys(requested(args.shots, fixed, scenes)))[shard - 1::total]
    if args.weather != 'original' and any(k not in fixed for k in keys):
        raise ValueError('--weather applies to fixed views A01…E14 only')
    weather(scenes, args.weather)
    selected = device(args.device, args.gpu)
    source_sha = hashlib.sha256(args.file.read_bytes()).hexdigest()
    print('OPEN', args.file.name, len(keys), 'views', round(time.perf_counter() - start, 3), flush=True)
    for key in keys:
        sc = activate(key, scenes, fixed)
        cam = sc.camera
        w = args.width
        h = w // 2 if args.panorama else round(w * ratios[sc.name])
        stem = ('P-' if args.panorama else '') + key
        extension = '.png' if args.format == 'PNG' else '.jpg'
        final = out / (stem + extension)
        record = out / (stem + '.json')
        moving = args.profile == 'motion' and sc.name[:2] in ('02', '03') and not args.panorama
        shutter = args.shutter if moving else 0.
        # Never blur a cut between two different cameras or weather keys.
        if moving and sc.name.startswith('02') and sc.frame_current in (1, sc.frame_end):
            shutter = 0.
        if moving and any(mark.frame - sc.frame_current in (0, 1) for mark in sc.timeline_markers):
            shutter = 0.
        accel = args.device == 'OPTIX' and args.profile != 'proof' and not args.cpu_denoise
        info = dict(view=key, scene=sc.name, frame=sc.frame_current, camera=cam.name,
                    width=w, height=h, samples=args.samples, profile=args.profile, panorama=args.panorama,
                    shutter=shutter, gpu_denoise=accel, weather=args.weather,
                    engine='CYCLES', blender=bpy.app.version_string, source=source_sha, format=args.format)
        if args.weather == 'night':
            info['lighting'] = 'courts-and-facades-3'
        if final.is_file() and record.is_file() and not args.overwrite:
            saved = json.loads(record.read_text())
            if all(saved.get(k) == v for k, v in info.items()) and saved['sha256'] == hashlib.sha256(final.read_bytes()).hexdigest():
                print('SKIP', key, flush=True)
                continue
            raise FileExistsError(f'{final.name} uses other settings. Use a new output directory.')
        if args.panorama:
            lens = spherical(sc, cam)
        c = sc.cycles
        c.device = 'CPU' if args.device == 'CPU' else 'GPU'
        c.samples = args.samples
        c.use_denoising = True
        c.denoising_use_gpu = accel
        if args.profile == 'studio':
            c.max_bounces = 7
            c.diffuse_bounces = 3
            c.glossy_bounces = 4
            c.transparent_max_bounces = 16
            c.sample_clamp_indirect = 8
            c.adaptive_threshold = .014
            c.adaptive_min_samples = min(12, args.samples)
        if args.profile == 'motion':
            c.adaptive_threshold = .038
            c.max_bounces = 4
            c.diffuse_bounces = 2
            c.glossy_bounces = 2
            c.sample_clamp_indirect = 6
            c.use_animated_seed = False
        r = sc.render
        r.engine = 'CYCLES'
        r.use_motion_blur = shutter > 0.
        r.motion_blur_shutter = shutter
        r.threads_mode = 'FIXED'
        r.threads = args.threads
        r.use_persistent_data = len(keys) > 1 and not args.panorama
        r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
        r.image_settings.file_format = args.format
        r.image_settings.color_mode = 'RGB'
        r.image_settings.quality = 97
        r.image_settings.compression = 15
        temp = out / ('.' + stem + f'-{os.getpid()}' + extension)
        r.filepath = str(temp)
        print('START', key, w, h, args.samples, args.device, flush=True)
        then = time.perf_counter()
        bpy.ops.render.render(write_still=True, scene=sc.name)
        dt = round(time.perf_counter() - then, 3)
        if not temp.is_file() or temp.stat().st_size < 4000:
            raise RuntimeError('Incomplete output '+str(temp))
        info.update(device=args.device, processor=selected, seconds=dt, size=temp.stat().st_size,
                    sha256=hashlib.sha256(temp.read_bytes()).hexdigest())
        temp.replace(final)
        tempmeta = out / ('.' + stem + '.json.part')
        tempmeta.write_text(json.dumps(info, ensure_ascii=False, indent=2) + '\n')
        tempmeta.replace(record)
        print('DONE', key, dt, 's', info['size'], 'bytes', flush=True)
        if args.panorama:
            sc.camera = cam
            data = lens.data
            bpy.data.objects.remove(lens, do_unlink=True)
            bpy.data.cameras.remove(data)
    print('COMPLETE', len(keys), round(time.perf_counter() - start, 3), flush=True)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('file', type=Path)
    cli.add_argument('--out', type=Path, required=True)
    cli.add_argument('--shots', default='sunset,lawn,plaza', help='A01,all,plaza,F:1-1800/5,R:90')
    cli.add_argument('--width', type=int, default=1920)
    cli.add_argument('--samples', type=int, default=32)
    cli.add_argument('--profile', choices=('proof', 'studio', 'motion'), default='proof')
    cli.add_argument('--device', choices=('CPU', 'OPTIX', 'CUDA', 'METAL', 'HIP', 'ONEAPI'), default='CPU')
    cli.add_argument('--gpu', type=int, default=0)
    cli.add_argument('--threads', type=int, default=4)
    cli.add_argument('--shutter', type=float, default=.31, help='Shutter time in frames, motion sequences only')
    cli.add_argument('--cpu-denoise', action='store_true', help='Disable GPU denoising on OptiX')
    cli.add_argument('--panorama', action='store_true')
    cli.add_argument('--weather', choices=('original', 'dusk', 'night', 'snow'), default='original')
    cli.add_argument('--shard', default='1/1')
    cli.add_argument('--format', choices=('PNG', 'JPEG'), default='PNG')
    cli.add_argument('--overwrite', action='store_true')
    opts = cli.parse_args()
    if not 64 <= opts.width <= 32768 or opts.samples < 1 or not 1 <= opts.threads <= 512:
        cli.error('Check resolution, samples and CPU thread count.')
    if not 0 <= opts.shutter <= 1:
        cli.error('Shutter must be in the range 0..1 frames.')
    render(opts)
