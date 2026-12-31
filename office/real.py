"""The real look: paint, oak floor, tiles, slats, skirting boards, door handles, the logo and the daylight.

Everything is made from code. Only the logo is read from a file outside of this repository, because the
repository is public: LOGO below, or the path in OFFICE_LOGO. Without that file the wall stays empty.
"""
import math
import os
import re
import bpy
from mathutils import Vector
from . import build as B, plan as P, sizes as S
from .materials import Nodes, rgb

LOGO = os.environ.get('OFFICE_LOGO') or os.path.expanduser('~/work/demo/blender-3d/logo.svg')


# ---- materials -----------------------------------------------------------------
def calc(n, op, a, b=0.0, c=0.0):
    return n.new('Math', {0: a, 1: b, 2: c}, operation=op).outputs[0]


def soft(n, value, a, b, to0=0.0, to1=1.0):
    return n.new('MapRange', {'Value': value, 'From Min': a, 'From Max': b, 'To Min': to0, 'To Max': to1},
                 interpolation_type='SMOOTHSTEP').outputs[0]


def times(n, a, b, factor=1.0, blend='MULTIPLY'):
    m = n.new('Mix', data_type='RGBA', blend_type=blend)
    for socket, v in ((m.inputs['Factor'], factor), (m.inputs[6], a), (m.inputs[7], b)):
        n.set(socket, v)
    return m.outputs[2]


def round_edges(n, radius):
    """Every real edge is a little round and catches light. Only Cycles shows it."""
    return n.new('Bevel', {'Radius': radius}, samples=4).outputs[0]


def paint(name, color='F5F4F1', rough=0.85, roller=0.10, edge=0.002):
    """Wall paint put on with a roller."""
    n = Nodes(name)
    v = n.coord()
    fine, slow = n.noise(v, 420, 3, 0.6), n.noise(v, 1.3, 3)
    shade = soft(n, slow, 0.3, 0.7, 0.975, 1.0)
    bump = n.new('Bump', {'Height': fine, 'Strength': roller, 'Distance': 0.0004, 'Normal': round_edges(n, edge)})
    n.p(color=times(n, rgb(color), n.new('CombineColor', {0: shade, 1: shade, 2: shade}).outputs[0]), rough=rough, normal=bump.outputs[0])
    n.m.diffuse_color = rgb(color)
    return n.m


def oak_floor(name):
    """Oiled oak planks that run from the terrace to the other end. Each plank has its own colour and grain."""
    n = Nodes(name)
    w, long = S.PLANK[0] * B.CM, S.PLANK[1] * B.CM
    xyz = n.new('SeparateXYZ', {0: n.new('TexCoord').outputs['Object']}).outputs
    across = calc(n, 'DIVIDE', xyz[1], w)
    row = calc(n, 'FLOOR', across)
    shift = n.new('TexWhiteNoise', {'W': row}, noise_dimensions='1D').outputs['Value']
    along = calc(n, 'ADD', calc(n, 'DIVIDE', xyz[0], long), calc(n, 'MULTIPLY', shift, 7.31))
    number = n.new('CombineXYZ', {0: calc(n, 'FLOOR', along), 1: row}).outputs[0]
    dice = n.new('SeparateColor', {0: n.new('TexWhiteNoise', {'Vector': number}, noise_dimensions='2D').outputs['Color']}).outputs
    own = n.new('CombineXYZ', {0: calc(n, 'MULTIPLY_ADD', dice[0], 31.0, xyz[0]), 1: calc(n, 'MULTIPLY_ADD', dice[1], 17.0, xyz[1]),
                               2: calc(n, 'MULTIPLY', dice[2], 9.0)}).outputs[0]
    stretch = lambda s: n.new('Mapping', {'Vector': own, 'Scale': s}).outputs[0]
    wide = n.noise(stretch((0.55, 8.5, 1)), 2.1, 5, 0.55, 1.6)
    line = n.noise(stretch((1.6, 60, 1)), 1.5, 4, 0.6, 0.5)
    pores = n.noise(stretch((7, 330, 1)), 1.4, 2, 0.6)
    color = n.ramp(wide, (0.25, '9C7750'), (0.42, 'B58F64'), (0.56, 'C4A077'), (0.75, 'A98259'))
    color = times(n, color, n.ramp(line, (0.30, (0.66, 0.58, 0.50, 1)), (0.58, (1, 1, 1, 1))), 0.55)
    color = times(n, color, n.ramp(pores, (0.34, (0.50, 0.40, 0.32, 1)), (0.50, (1, 1, 1, 1))), 0.45)
    color = times(n, color, n.ramp(dice[2], (0.0, (0.78, 0.75, 0.72, 1)), (0.5, (0.97, 0.96, 0.95, 1)), (1.0, (1.12, 1.10, 1.06, 1))))
    side = lambda q, size: calc(n, 'MULTIPLY', calc(n, 'MINIMUM', calc(n, 'FRACT', q), calc(n, 'SUBTRACT', 1.0, calc(n, 'FRACT', q))), size)
    joint = soft(n, calc(n, 'MINIMUM', side(across, w), side(along, long)), 0.0004, 0.0016)      # 0 in the joint
    color = times(n, color, n.ramp(joint, (0.0, (0.20, 0.15, 0.11, 1)), (1.0, (1, 1, 1, 1))))
    height = calc(n, 'ADD', calc(n, 'MULTIPLY', joint, 1.0), calc(n, 'MULTIPLY', pores, 0.12))
    n.p(color=color, rough=soft(n, line, 0.3, 0.7, 0.44, 0.34), normal=n.bump(height, 0.5, 0.0008))
    n.m.diffuse_color = rgb('B58F64')
    return n.m


def needle_felt(name, color='727272'):
    """Plain needle felt: short pressed fibres that lie in all directions, dull, no pattern."""
    n = Nodes(name)
    v = n.coord()
    stretch = lambda s: n.new('Mapping', {'Vector': v, 'Scale': s}).outputs[0]
    fibres = calc(n, 'MAXIMUM', n.noise(stretch((900, 160, 1)), 1.0, 2, 0.6, 1.2), n.noise(stretch((160, 900, 1)), 1.0, 2, 0.6, 1.2))
    shade = calc(n, 'MULTIPLY', soft(n, fibres, 0.38, 0.72, 0.82, 1.16), soft(n, n.noise(v, 2.2, 4), 0.3, 0.7, 0.97, 1.03))
    n.p(color=times(n, rgb(color), n.new('CombineColor', {0: shade, 1: shade, 2: shade}).outputs[0]), rough=1.0, spec=0.15,
        normal=n.bump(fibres, 0.6, 0.0012))
    n.m.diffuse_color = rgb(color)
    return n.m


def tiles(name, color, size, joint='8F8C86', rough=0.35):
    n = Nodes(name)
    xyz = n.new('SeparateXYZ', {0: n.new('TexCoord').outputs['Object']}).outputs
    part = []
    for q in xyz[:2]:
        f = calc(n, 'FRACT', calc(n, 'DIVIDE', q, size))
        part.append(calc(n, 'MULTIPLY', calc(n, 'MINIMUM', f, calc(n, 'SUBTRACT', 1.0, f)), size))
    flat = soft(n, calc(n, 'MINIMUM', *part), 0.001, 0.0022)
    cloud = n.noise(n.coord(), 3.5, 7, 0.65, 0.4)
    stone = times(n, rgb(color), n.ramp(cloud, (0.3, (0.88, 0.88, 0.88, 1)), (0.7, (1.05, 1.05, 1.05, 1))))
    n.p(color=times(n, rgb(joint), stone, flat, 'MIX'), rough=rough, normal=n.bump(flat, 0.5, 0.001))
    n.m.diffuse_color = rgb(color)
    return n.m


def pane(name, tint, dim=1.0, mirror=1.0):
    """A window pane: light goes straight through, and it reflects more when seen from the side.
    dim: how bright the outside looks to the camera, like when a photographer puts two exposures together.
    mirror: how strongly the camera sees reflections in it."""
    n = Nodes(name)
    seen = n.new('LightPath').outputs['Is Camera Ray']
    clear = n.new('BsdfTransparent', {0: times(n, (*tint, 1), (dim, dim, dim, 1), seen)}).outputs[0]
    shine = n.new('BsdfAnisotropic', {'Color': (1, 1, 1, 1), 'Roughness': 0.0}).outputs[0]
    geo = n.new('NewGeometry').outputs                       # the Fresnel node goes black on the back of a flat pane
    facing = calc(n, 'ABSOLUTE', n.new('VectorMath', {0: geo['Incoming'], 1: geo['Normal']}, operation='DOT_PRODUCT').outputs['Value'])
    fresnel = calc(n, 'MULTIPLY_ADD', calc(n, 'POWER', calc(n, 'SUBTRACT', 1.0, facing), 5.0), 0.9, 0.035)
    direct = calc(n, 'SUBTRACT', 1.0, n.new('LightPath').outputs['Is Shadow Ray'])
    direct = calc(n, 'MULTIPLY', direct, calc(n, 'MULTIPLY_ADD', seen, mirror - 1.0, 1.0))
    mix = n.new('MixShader', {0: calc(n, 'MULTIPLY', fresnel, direct), 1: clear, 2: shine})
    n.set(n.t.nodes['Material Output'].inputs['Surface'], mix.outputs[0])
    n.m.surface_render_method = 'BLENDED'
    n.m.diffuse_color = (0.7, 0.8, 0.85, 0.2)
    return n.m


def slat_oak(name):
    """Oak, a little different from slat to slat."""
    n = Nodes(name)
    own = calc(n, 'MULTIPLY', n.new('NewGeometry').outputs['Random Per Island'], 40.0)
    place = n.new('VectorMath', {0: n.new('TexCoord').outputs['Object'], 1: n.new('CombineXYZ', {0: own, 1: own, 2: own}).outputs[0]},
                  operation='ADD').outputs[0]
    stretch = lambda s: n.new('Mapping', {'Vector': place, 'Scale': s}).outputs[0]
    wide, pores = n.noise(stretch((14, 14, 0.9)), 2.4, 5, 0.55, 1.0), n.noise(stretch((260, 260, 6)), 1.5, 3, 0.6)
    color = n.ramp(wide, (0.28, '94693F'), (0.45, 'AE8152'), (0.6, 'BC9163'), (0.76, '9F7447'))
    color = times(n, color, n.ramp(pores, (0.34, (0.55, 0.44, 0.34, 1)), (0.52, (1, 1, 1, 1))), 0.5)
    tone = n.ramp(n.new('NewGeometry').outputs['Random Per Island'], (0, (0.80, 0.78, 0.76, 1)), (1, (1.08, 1.06, 1.03, 1)))
    n.p(color=times(n, color, tone), rough=0.5,
        normal=n.new('Bump', {'Height': pores, 'Strength': 0.2, 'Distance': 0.0003, 'Normal': round_edges(n, 0.0025)}).outputs[0])
    n.m.diffuse_color = rgb('AE8152')
    return n.m


def coated(name, color, rough, edge=0.0015, metal=0.0):
    n = Nodes(name)
    grain = n.noise(n.coord(), 1500, 2)
    n.p(color=rgb(color), rough=rough, metal=metal,
        normal=n.new('Bump', {'Height': grain, 'Strength': 0.12, 'Distance': 0.0002, 'Normal': round_edges(n, edge)}).outputs[0])
    n.m.diffuse_color = rgb(color)
    return n.m


MAKE = {
    'White wall': paint,
    'Grey floor': oak_floor,                                     # the slab of the rooms
    'Grey carpet': needle_felt,
    'Terrace floor': lambda k: tiles(k, 'A9A6A0', 0.6, '6E6B66', 0.7),
    'Bathroom tiles': lambda k: tiles(k, 'B9B6B0', 0.6),
    'Kitchen tiles': lambda k: tiles(k, 'B9B6B0', S.KITCHEN_TILES[1] * B.CM),
    'White door': lambda k: coated(k, 'EBEAE6', 0.42),
    'Black frame': lambda k: coated(k, '1E1F21', 0.42),
    'Handle': lambda k: coated(k, '232325', 0.35, 0.001, 0.6),
    'Glass': lambda k: pane(k, (0.96, 0.985, 0.975), 0.66, 0.35),
    'Clear glass': lambda k: pane(k, (0.955, 0.98, 0.97)),
    'Slat': slat_oak,
    'Felt': lambda k: coated(k, '19191A', 0.95),
}


# ---- details of the building -----------------------------------------------------
def skirting():
    """White boards along the foot of every wall inside."""
    t, h = S.SKIRTING
    boxes = []
    for w in P.walls:
        if w.name.startswith('Terrace'):
            continue
        for x0, x1, y0, y1, z0, z1 in B.wall_boxes(w):
            if z0 == 0:
                west = 0 if x0 <= P.terr_e else t                # nothing on the terrace
                boxes.append((max(x0 - west, P.terr_e), x1 + t, y0 - t, y1 + t, 0, h))
    return B.solid('Skirting boards', boxes, 'White door', 'Details')


def wet_rooms():
    return [B.solid(f'{r} floor', [(P.rooms[r][0], P.rooms[r][1], P.rooms[r][2], P.rooms[r][3], 0, 0.3)], 'Bathroom tiles', 'Details')
            for r in ('WC', 'Bathroom 1', 'Bathroom 2')]


def carpet():
    """The grey carpet on the oak of the big office, up to the glass wall. The oak is the main floor, so details()
    leaves it out. It is only made to compare the two."""
    x0, _, y0, y1 = P.rooms['Big office']
    return B.solid('Carpet', [(x0, P.glass_x, y0, y1, 0, S.CARPET)], 'Grey carpet', 'Details')


def tile_rows():
    """The tiles along the kitchen wall like on the plan, row by row from the stub to the outer wall."""
    x, size, end = P.kitchen - S.KITCHEN_TILES[0], S.KITCHEN_TILES[1], P.south - S.VENT_BLOCK[1]
    rows, y = [], P.stub_s
    while y < end:
        rows.append((x, P.kitchen, y, min(y + size, end)))
        y += size
    return rows + [(x, P.kitchen - S.VENT_BLOCK[0], end, P.south)]                    # beside the vent block


def kitchen_tiles():
    corner = P.kitchen * B.CM, -P.stub_s * B.CM, 0                                    # the joints start here
    return [B.solid(f'Kitchen tiles, row {i + 1}', [(*r, 0, 0.3)], 'Kitchen tiles', 'Details', corner) for i, r in enumerate(tile_rows())]


def slats():
    """Oak slats from the floor to the ceiling, over the whole wall behind the TV."""
    wide, deep, space, back = S.SLATS
    y0, y1, x = P.tv_n, P.south, P.meet_w
    B.solid('Slats, back', [(x, x + back, y0, y1, 0, S.CEILING)], 'Felt', 'Details')
    n = int((y1 - y0 + space) // (wide + space))
    step = (y1 - y0 - wide) / (n - 1)
    return B.solid('Slats', [(x + back, x + back + deep, y0 + i * step, y0 + i * step + wide, 0, S.CEILING) for i in range(n)], 'Slat', 'Details')


def handles():
    """A lever on both sides of every inner door. The leaves are made in build.door()."""
    for d in P.doors:
        leaf = bpy.data.objects.get(d.name)
        if not leaf:
            continue
        xs, ys = [v.co.x for v in leaf.data.vertices], [v.co.y for v in leaf.data.vertices]
        a, z = max(xs) * 100 - 6.5, S.DOOR_HANDLE
        parts = []
        for face, way in ((min(ys) * 100, -1), (max(ys) * 100, 1)):
            for deep0, deep1, x0, x1, z0, z1 in ((0, 0.8, a - 2.6, a + 2.6, z - 2.6, z + 2.6), (0.8, 4.6, a - 0.9, a + 0.9, z - 0.9, z + 0.9),
                                                 (4.0, 5.6, a - 12.5, a + 0.9, z - 0.9, z + 0.9), (0, 0.8, a - 2.6, a + 2.6, z - 12, z - 6.8)):
                y = sorted((-(face + way * deep0), -(face + way * deep1)))          # solid() turns y around
                parts.append((x0, x1, *y, z0, z1))
        ob = B.solid(d.name + ', handle', parts, 'Handle', 'Details')
        ob.parent = leaf


# ---- logo ------------------------------------------------------------------------
def read_logo():
    """[(colour, points)], width, height, name. Knows only straight lines: M, L, V, H, Z."""
    if not os.path.isfile(LOGO):
        return None
    with open(LOGO, encoding='utf-8') as f:
        svg = f.read()
    shapes = []
    for tag in re.findall(r'<path[^>]*>', svg):
        d, fill = re.search(r'\bd="([^"]*)"', tag), re.search(r'fill="#([0-9A-Fa-f]{6})"', tag)
        if not d or not fill:
            continue
        points = []
        for cmd, rest in re.findall(r'([MLVHZ])([^MLVHZ]*)', d[1]):
            q = [float(v) for v in re.findall(r'-?[\d.]+', rest)]
            if cmd in 'ML':
                points += list(zip(q[::2], q[1::2]))
            elif cmd == 'V':
                points += [(points[-1][0], v) for v in q]
            elif cmd == 'H':
                points += [(v, points[-1][1]) for v in q]
        if points[0] == points[-1]:
            points.pop()
        shapes.append((fill[1], points))
    name = re.search(r'<title>([^<]*)</title>', svg)
    xs, ys = [p[0] for _, s in shapes for p in s], [p[1] for _, s in shapes for p in s]
    return shapes, max(xs), max(ys), name[1] if name else ''


def logo():
    """The logo as a sign on the long outer wall beside the desks: a painted plate for each shape, and the name in
    solid letters. It stands a little in front of the wall, so it throws a soft shadow."""
    found = read_logo()
    if not found:
        return None
    shapes, w, h, name = found
    k = S.LOGO_HEIGHT * B.CM / h
    deep, off = 0.018, 0.012
    letters = None
    if name:
        curve = bpy.data.curves.new('Logo name', 'FONT')
        path = os.path.join(bpy.utils.system_resource('DATAFILES', path='fonts'), 'Inter.woff2')
        curve.font = bpy.data.fonts.load(path, check_existing=True)
        curve.body, curve.size, curve.extrude, curve.offset = name, S.LOGO_HEIGHT * B.CM * 0.62, deep / 2, 0.0035
        curve.align_y = 'CENTER'
        letters = bpy.data.objects.new('Logo, name', curve)
        curve.materials.append(coated('Logo letters', '24302D', 0.45))
        B.collection('Details').objects.link(letters)
        bpy.context.view_layer.update()
    space = 0.28 * S.LOGO_HEIGHT * B.CM
    total = w * k + (space + letters.dimensions.x if letters else 0)
    # the wall is seen from the north, so its right side is west
    right, y, z = S.LOGO_AT[0] * B.CM + total / 2, -P.south * B.CM + off, S.LOGO_AT[1] * B.CM
    for i, (color, points) in enumerate(shapes):
        flat = [(right - x * k, z + (h / 2 - q) * k) for x, q in points]
        n = len(flat)
        verts = [(a, y, c) for a, c in flat] + [(a, y + deep, c) for a, c in flat]
        faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(j, j + n, (j + 1) % n + n, (j + 1) % n) for j in range(n)]
        me = bpy.data.meshes.new('Logo')
        me.from_pydata(verts, [], faces)
        key = 'Logo ' + color
        me.materials.append(bpy.data.materials.get(key) or coated(key, color, 0.4))
        me.update()
        B.collection('Details').objects.link(bpy.data.objects.new(f'Logo, part {i + 1}', me))
    if letters:
        letters.rotation_euler = math.pi / 2, 0, math.pi
        letters.location = right - w * k - space, y + deep / 2, z
    return total


def lamps():
    """Small round ceiling lights in the kitchen part and the hallway, which have no window."""
    glow = bpy.data.materials.get('Lamp') or Nodes('Lamp').p(color=(0, 0, 0, 1), glow=rgb('FFE9CF'), power=9.0).m
    y = lambda k: P.big_n + 70 + k * 125
    spots = [(x, y(k)) for x in (P.glass_x + 85, P.kitchen - 85) for k in range(3)]
    spots += [((P.hall_w + P.kitchen) / 2, q) for q in (60, 170)] + [(P.bath_w + q, (P.hall_n + P.hall_s) / 2) for q in (70, 215)]
    for x, q in spots:
        light = bpy.data.lights.new('Ceiling light', 'SPOT')
        light.energy, light.color = S.LAMP_POWER, (1.0, 0.86, 0.70)
        light.spot_size, light.spot_blend, light.shadow_soft_size = math.radians(125), 0.9, 0.04
        ob = bpy.data.objects.new('Ceiling light', light)
        ob.location = x * B.CM, -q * B.CM, S.CEILING * B.CM - 0.02
        B.collection('Light').objects.link(ob)
        ring = [(x * B.CM + 0.045 * math.cos(a), -q * B.CM + 0.045 * math.sin(a), S.CEILING * B.CM - 0.002) for a in (-i * math.tau / 32 for i in range(32))]
        me = bpy.data.meshes.new('Ceiling light')
        me.from_pydata(ring, [], [tuple(range(32))])
        me.materials.append(glow)
        B.collection('Ceiling').objects.link(bpy.data.objects.new('Ceiling light, glass', me))


def details(tiles=True):
    skirting()
    wet_rooms()
    if tiles:
        kitchen_tiles()
    slats()
    handles()
    logo()


# ---- daylight ----------------------------------------------------------------------
WINDOW_LIGHT = 13, 17                                            # watt for each m2 of window: terrace side, east side
SUN = 236, 31                                                    # where the sun stands: degrees from north over east, height


def daylight():
    """Afternoon sun and a clear sky, instead of build.light(). The ceiling lights are on where there is no window."""
    lamps()
    scene = bpy.context.scene
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    old = bpy.data.objects.get('Sun')
    if old:
        bpy.data.objects.remove(old)
    world = scene.world = bpy.data.worlds.new('Daylight')
    world.use_nodes = True
    t = world.node_tree
    t.nodes.clear()
    sky, back, out = (t.nodes.new('ShaderNode' + q) for q in ('TexSky', 'Background', 'OutputWorld'))
    sky.sky_type = 'MULTIPLE_SCATTERING'
    sky.sun_disc = False
    turn, up = map(math.radians, SUN)
    sky.sun_elevation, sky.sun_rotation = up, turn
    sky.aerosol_density = 1.2
    back.inputs[1].default_value = 0.42
    t.links.new(sky.outputs[0], back.inputs[0])
    t.links.new(back.outputs[0], out.inputs[0])
    sun = bpy.data.lights.new('Sun', 'SUN')
    sun.energy, sun.angle, sun.color = 13.0, math.radians(0.8), (1.0, 0.90, 0.76)
    ob = bpy.data.objects.new('Sun', sun)
    to_sun = Vector((math.sin(turn) * math.cos(up), math.cos(turn) * math.cos(up), math.sin(up)))
    ob.rotation_euler = to_sun.to_track_quat('Z', 'Y').to_euler()
    B.collection('Light').objects.link(ob)
    # tells Cycles where the light comes in: much less noise in the rooms
    for w in P.windows:
        o = w.opening
        area = bpy.data.lights.new('Portal ' + w.name, 'AREA')
        area.shape, area.size, area.size_y = 'RECTANGLE', (o.z1 - o.z0) * B.CM, (o.a1 - o.a0) * B.CM
        area.cycles.is_portal = True
        p = bpy.data.objects.new(area.name, area)
        east = w.wall is P.w_east
        x = w.wall.x1 + 2 if east else w.wall.x0 - 2
        p.location = x * B.CM, -(o.a0 + o.a1) / 2 * B.CM, (o.z0 + o.z1) / 2 * B.CM
        p.rotation_euler.y = math.radians(90 if east else -90)     # looks into the room
        B.collection('Light').objects.link(p)
        # soft daylight in the window itself, because the rooms are deep and the trees take a part of the sky
        glow = bpy.data.lights.new('Daylight ' + w.name, 'AREA')
        glow.shape, glow.size, glow.size_y = 'RECTANGLE', area.size - 0.15, area.size_y - 0.15
        glow.energy, glow.color = WINDOW_LIGHT[1 if east else 0] * glow.size * glow.size_y, (1.0, 0.975, 0.94)
        g = bpy.data.objects.new(glow.name, glow)
        g.location = (w.wall.x0 - 1.5 if east else w.wall.x1 + 1.5) * B.CM, p.location.y, p.location.z
        g.rotation_euler = p.rotation_euler
        g.visible_camera = g.visible_glossy = False
        B.collection('Light').objects.link(g)
