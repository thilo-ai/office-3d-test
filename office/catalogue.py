"""Shows every piece of furniture on a clean stage, one by one, in three rows like in a catalogue."""
import math
import os
import bpy
from mathutils import Vector
from . import build as B, furniture as F, materials as M, sizes as S, view as V

LENS = 85
BACKGROUND = 'E3E1DC'            # behind the big wall, hardly ever seen
size = lambda s: ' × '.join(f'{q:g}' for q in s) + ' cm'

# name: text, size on the label, x and y on the stage in cm, turn, pieces that belong to it
SPOTS = {
    'desk 140': ('Desk 140', size((140, 80)) + ', electric', -285, 40, 0, ()),
    'desk 120': ('Desk 120', size((120, 80)) + ', electric', -105, 40, 0, ()),
    'office chair': ('Office chair', size(S.OFFICE_CHAIR[:2]) + ', height 125–133', -245, -165, 28, ()),
    'meeting table': ('Meeting table', size(S.MEETING_TABLE) + f', opens to {S.MEETING_TABLE_OPEN}', 95, 40, 0, ()),
    'meeting chair': ('Meeting chair', size(S.MEETING_CHAIR), 95, -165, -32, ()),
    'sideboard': ('Sideboard and 65-inch TV', size(S.SIDEBOARD), 180, 308, 0, ('tv',)),
    'kitchen': ('Kitchen', size(S.KITCHEN[:2]) + ', oven, dishwasher, sink, hob', -210, 300, 0, ('hood', 'tap')),
    'fridge': ('Fridge', size(S.FRIDGE), 10, 297, 0, ()),
    'bar table': ('Bar table', size(S.BAR_TABLE), 295, 40, 0, ()),
    'bar stool': ('Bar stool', size(S.BAR_STOOL), 295, -165, 30, ()),
    'rubber plant': ('Rubber plant', 'about 165 cm high', 335, 285, 0, ()),
    'snake plant': ('Snake plant', 'about 92 cm high', -90, -165, 0, ()),
}
row = lambda name: (SPOTS[name][3] > -50) + (SPOTS[name][3] > 200)     # 0 is the front row
WALL = 330                       # front of the wall behind the last row
# how each piece is looked at: side in degrees, height angle, height and depth of the picture in cm
LOOK = {
    'desk 140': (-24, 20, 142, 175), 'desk 120': (24, 20, 142, 165), 'office chair': (-14, 12, 134, 80),
    'meeting table': (-28, 18, 92, 215), 'meeting chair': (16, 12, 108, 80), 'sideboard': (-17, 7, 200, 200),
    'kitchen': (-20, 11, 262, 300), 'fridge': (-24, 8, 186, 110), 'bar table': (-26, 14, 116, 140),
    'bar stool': (-12, 13, 104, 70), 'rubber plant': (10, 8, 172, 95), 'snake plant': (0, 16, 98, 60),
}
OVERVIEW = ((0.1, -9.6, 4.3), (0.1, 0.9, 0.78))


def light():
    """A bright photo studio: soft light from above, a window-like panel for reflections, one soft sun."""
    scene = bpy.context.scene
    scene.view_settings.view_transform = 'Khronos PBR Neutral'
    e = scene.eevee
    e.use_raytracing, e.use_shadow_jitter_viewport = True, True
    world = scene.world = bpy.data.worlds.new('Studio')
    world.use_nodes = True
    world.probe_resolution = '1024'
    t = world.node_tree
    t.nodes.clear()
    n, link = lambda k: t.nodes.new('ShaderNode' + k), t.links.new

    def ramp(source, *stops):
        """Brightness along one direction, from -1 to 1."""
        m, r = n('MapRange'), n('ValToRGB')
        m.inputs['From Min'].default_value = -1
        link(source, m.inputs[0])
        link(m.outputs[0], r.inputs[0])
        el = r.color_ramp.elements
        while len(el) < len(stops):
            el.new(0.5)
        for q, (pos, v) in zip(el, stops):
            q.position, q.color = (pos + 1) / 2, (v, v, v, 1)
        return r.outputs[0]
    xyz = n('SeparateXYZ')
    link(n('TexCoord').outputs['Generated'], xyz.inputs[0])
    # dark and bright zones give metal and glass something to reflect
    high = ramp(xyz.outputs[2], (-1, 0.25), (0.05, 0.22), (0.35, 0.40), (0.55, 0.95), (1, 1.0))
    side = ramp(xyz.outputs[0], (-0.95, 0.05), (-0.75, 0.95), (-0.42, 0.95), (-0.30, 0.10), (0.25, 0.10), (0.36, 0.6), (0.62, 0.6), (0.80, 0.05))
    add, sky, seen, mix, path, out = (n(k) for k in ('MixRGB', 'Background', 'Background', 'MixShader', 'LightPath', 'OutputWorld'))
    add.blend_type = 'ADD'
    add.inputs[0].default_value = 1
    link(high, add.inputs[1])
    link(side, add.inputs[2])
    sky.inputs[1].default_value = 0.78
    link(add.outputs[0], sky.inputs[0])
    seen.inputs[0].default_value = M.rgb(BACKGROUND)
    link(path.outputs['Is Camera Ray'], mix.inputs[0])
    link(sky.outputs[0], mix.inputs[1])
    link(seen.outputs[0], mix.inputs[2])
    link(mix.outputs[0], out.inputs[0])
    sun = bpy.data.lights.new('Studio sun', 'SUN')
    sun.energy, sun.angle = 1.7, 0.3
    ob = bpy.data.objects.new('Studio sun', sun)
    ob.rotation_euler = (math.radians(38), math.radians(-24), 0)
    B.collection('Light').objects.link(ob)


def stage():
    m = 30
    B.collection('Stage')
    for name, v, mat in (
            ('Stage floor', [(-m, -m, 0), (m, -m, 0), (m, m, 0), (-m, m, 0)], 'stage'),
            ('Stage wall', None, 'stage wall')):
        if v:
            me = bpy.data.meshes.new(name)
            me.from_pydata(v, [], [(0, 1, 2, 3)])
        else:
            from .shapes import Shape
            s = Shape(name)
            s.box(-3000, 3000, WALL, WALL + 12, 0, 1500, mat, 0)
            me = s.mesh()
        if not me.materials:
            me.materials.append(M.get(mat))
        B.collection('Stage').objects.link(bpy.data.objects.new(name, me))


def label(name):
    """Name and size as real letters on the floor."""
    title, text, x, y, *_ = SPOTS[name]
    path = os.path.join(bpy.utils.system_resource('DATAFILES', path='fonts'), 'Inter.woff2')
    front = {'back': 72, 'middle': 58, 'front': 48}['back' if y > 200 else 'middle' if y > -50 else 'front']
    for words, high, down in ((title, 0.13, 0), (text, 0.075, 0.135)):
        c = bpy.data.curves.new('Label ' + words, 'FONT')
        c.body, c.size, c.align_x, c.resolution_u = words, high, 'CENTER', 4
        c.font = bpy.data.fonts.load(path, check_existing=True)
        c.materials.append(M.get('label'))
        ob = bpy.data.objects.new('Label ' + words, c)
        ob.location = (x / 100, (y - front) / 100 - down, 0.002)
        B.collection('Labels').objects.link(ob)


def place(name, x=0, y=0, z=0, turned=0, coll='Furniture'):
    """Puts a piece into the scene. Sizes in cm, y points away from the viewer."""
    ob = bpy.data.objects.new(name.capitalize(), F.mesh(name))
    ob.location = (x / 100, y / 100, z / 100)
    ob.rotation_euler.z = math.radians(turned)
    B.collection(coll).objects.link(ob)
    return ob


def niche_light(x, y, turned=0):
    """The LED strip of the sideboard really gives light."""
    lamp = bpy.data.lights.new('Sideboard LED', 'AREA')
    lamp.shape, lamp.size, lamp.size_y = 'RECTANGLE', (S.SIDEBOARD[0] - 8) / 100, 0.012
    lamp.energy, lamp.color = 2.2, (1.0, 0.72, 0.42)
    ob = bpy.data.objects.new('Sideboard LED', lamp)
    a, d = math.radians(turned), (-S.SIDEBOARD[1] / 2 + 2.6) / 100
    ob.location = (x / 100 - d * math.sin(a), y / 100 + d * math.cos(a), (S.SIDEBOARD[2] - 3.4) / 100)
    ob.rotation_euler = (math.radians(32), 0, a)         # down and a little to the back
    B.collection('Light').objects.link(ob)


def parts(name):
    """The piece on its spot, with all that belongs to it."""
    _, _, x, y, turned, more = SPOTS[name]
    yield place(name, x, y, 0, turned)
    for other in more:
        if other == 'tv':
            niche_light(x, y)
            yield place('tv', x, WALL - S.TV[1] / 2, S.TV_BOTTOM)
        else:
            dx, dy, z = F.hood_place() if other == 'hood' else F.tap_place()
            yield place(other, x + dx, y + dy, z)


def look(name, closer=1.0, side=0.0):
    """Eye and target for one piece, so that it fills the window."""
    _, _, x, y, *_ = SPOTS[name]
    a, up, high, wide = LOOK[name]
    a, up = math.radians(a + side), math.radians(up)
    half = 36 / LENS                                     # half the width of the window at 1 m
    far = max(wide / 2 / half, high / 2 / (half * 0.5)) * 1.24 * closer / 100 + 0.35
    target = Vector((x / 100, y / 100, high * 0.485 / 100))
    return target + far * Vector((math.sin(a) * math.cos(up), -math.cos(a) * math.cos(up), math.sin(up))), target


def everything():
    """The whole stage at once, for pictures without a window."""
    B.clear()
    light()
    stage()
    for name in SPOTS:
        label(name)
        list(parts(name))


def show():
    """For the open window: each piece comes alone, the view goes close and around it, then all of them."""
    B.clear()
    V.plain_look()
    V.space().lens = LENS
    light()
    stage()
    V.put(*OVERVIEW)
    yield 0.4
    for name in F.MODELS:                                # make all meshes first, so nothing stops later
        F.mesh(name)
        yield 0.1
    for name in sorted(SPOTS, key=lambda k: (-row(k), SPOTS[k][2])):
        yield from V.move(*look(name, 1.06, -7), 0.5)
        label(name)
        for ob in parts(name):
            ground = ob.location.z
            for k in V.clock(0.3):
                k = 1 - (1 - k) ** 2
                ob.location.z = ground + 0.22 * (1 - k) ** 1.5
                ob.scale = [0.92 + 0.08 * k] * 3
                yield V.FRAME
        yield from V.move(*look(name, 0.92, 7), 0.6)
    yield from V.move(*OVERVIEW, 1.6)
