"""Real looking pictures from inside the rooms, calculated with Cycles on the graphics chip.

Blender -b --factory-startup -P office/pictures.py -- <folder> [width] [samples] [name ...]
The finished ones, 2560 x 1440, are in pictures/. The logo may be seen in them, the logo file itself stays out, see real.py.
"""
import os
import sys
import time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
from mathutils import Vector
from office import layout as L, park, real

# name: (eye, target, focal length in mm, exposure, white balance: kelvin and tint). Metres, like in Blender.
VIEWS = {
    'office-from-above': (*L.above(6.85, -2.75, 26.5, -4, 68), 42.5, -0.45, 6300, 10),
    'big-office-1': ((4.70, -2.42, 1.72), (0.9, -4.60, 1.05), 19, 1.15, 6350, 10),
    'big-office-2': ((0.28, -2.42, 1.68), (4.6, -4.75, 1.00), 19, 1.15, 6350, 10),
    'kitchen-1': ((7.42, -2.38, 1.62), (4.6, -4.9, 1.05), 19, 2.15, 5350, 8),
    'kitchen-2': ((6.72, -1.55, 1.62), (6.62, -5.5, 1.00), 19, 2.15, 5350, 8),
    'small-office-1': ((3.78, -1.84, 1.70), (0.2, -0.80, 0.92), 17, 1.05, 6350, 10),
    'small-office-2': ((0.22, -1.78, 1.66), (4.3, -0.42, 1.00), 19, 0.8, 6350, 10),
    'office-for-three-1': ((11.42, -0.35, 1.58), (15.4, -1.95, 1.02), 20, 1.35, 6500, 14),
    'office-for-three-2': ((15.48, -1.02, 1.62), (11.4, -1.45, 1.00), 19, 1.35, 6500, 14),
    'meeting-room-1': ((15.40, -3.20, 1.55), (11.6, -5.2, 1.08), 20, 1.6, 6350, 13),
    'meeting-room-2': ((11.52, -3.22, 1.60), (15.5, -5.0, 1.00), 19, 1.6, 6350, 13),
}
# the same view twice, only the floor is different
FLOOR_VIEW = (0.24, -2.40, 1.95), (4.0, -4.22, 0.34), 17, 1.15, 6350, 10
FLOORS = {'floor-carpet': FLOOR_VIEW, 'floor-oak': FLOOR_VIEW}


def setup(width, samples):
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    p = bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type = 'METAL'
    p.get_devices()
    for d in p.devices:
        d.use = d.type == 'METAL'
    c = s.cycles
    c.device, c.samples, c.use_adaptive_sampling, c.adaptive_threshold = 'GPU', samples, True, 0.015
    c.use_denoising, c.denoiser = True, 'OPENIMAGEDENOISE'
    c.max_bounces, c.diffuse_bounces, c.transparent_max_bounces, c.sample_clamp_indirect = 12, 8, 32, 6
    s.render.resolution_x, s.render.resolution_y = width, width * 9 // 16
    cam = bpy.data.cameras.new('Pictures')
    cam.sensor_width, cam.clip_start = 36, 0.02
    s.camera = bpy.data.objects.new('Pictures', cam)
    s.collection.objects.link(s.camera)
    r = s.render
    r.image_settings.file_format, r.image_settings.quality = 'JPEG', 93
    for name in dir(r):                                          # no dates or names inside the files
        if name.startswith('use_stamp'):
            setattr(r, name, False)


def picture(name, path):
    s = bpy.context.scene
    eye, target, lens, light, kelvin, tint = {**VIEWS, **FLOORS}[name]
    eye, target = Vector(eye), Vector(target)
    s.camera.data.lens = lens
    above = eye.z > 3
    for ob in bpy.data.collections['Ceiling'].objects:
        ob.hide_render = above
    bpy.data.objects['Carpet'].hide_render = not name.endswith('-carpet')
    s.camera.location = eye
    level = Vector((target.x, target.y, eye.z))                  # the camera stays level, so walls stand upright
    s.camera.rotation_euler = (level - eye).to_track_quat('-Z', 'Y').to_euler()
    s.camera.data.shift_y = (target.z - eye.z) / (level - eye).length * lens / 36
    if above:
        s.camera.rotation_euler, s.camera.data.shift_y = (target - eye).to_track_quat('-Z', 'Y').to_euler(), 0
    s.view_settings.exposure = light
    s.view_settings.use_white_balance, s.view_settings.white_balance_temperature = True, kelvin
    s.view_settings.white_balance_tint = tint
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)


def main():
    folder, *rest = sys.argv[sys.argv.index('--') + 1:]
    numbers, names = [int(q) for q in rest if q.isdigit()], [q for q in rest if not q.isdigit()]
    t = time.time()
    L.everything()
    real.carpet()
    real.daylight()
    park.plant_park()
    setup(*(numbers + [960, 96][len(numbers):]))
    print('BUILT', round(time.time() - t, 1), 's')
    for name in names or (*VIEWS, *FLOORS):
        t = time.time()
        picture(name, os.path.join(folder, name + '.jpg'))
        print('PICTURE', name, round(time.time() - t, 1), 's')


if __name__ == '__main__':
    main()
