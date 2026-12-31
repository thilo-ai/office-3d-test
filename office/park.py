"""The park outside: lawn, a path, benches, bushes and trees that grow from code. The office is on the first floor."""
import math
import random
import bpy
import numpy as np
from mathutils import Quaternion, Vector
from . import build as B, plan as P, sizes as S
from .materials import Nodes, rgb

GROUND = -4.2                    # metres below our floor
LEAF = {'linden': (('5E8A33', '3F6B22', '86A548'), 0.115), 'maple': (('4C7A2C', '2F5A1E', '739A3E'), 0.13),
        'birch': (('7FA345', '5C8431', 'A3B95B'), 0.085), 'bush': (('3F6A2A', '2C4F1E', '5F8438'), 0.06)}


def leaves(name, colors):
    """Thin leaves: a part of the light shines through them."""
    n = Nodes(name)
    one, tree = n.new('NewGeometry').outputs['Random Per Island'], n.new('ObjectInfo').outputs['Random']
    mix = n.new('Math', {0: one, 1: 0.7}, operation='MULTIPLY').outputs[0]
    mix = n.new('Math', {0: tree, 1: 0.3, 2: mix}, operation='MULTIPLY_ADD').outputs[0]
    color = n.ramp(mix, (0.0, colors[1]), (0.5, colors[0]), (1.0, colors[2]))
    n.p(color=color, rough=0.5)
    through = n.new('BsdfTranslucent', {0: color}).outputs[0]
    both = n.new('MixShader', {0: 0.42, 1: n.b.outputs[0], 2: through})
    n.set(n.t.nodes['Material Output'].inputs['Surface'], both.outputs[0])
    n.m.diffuse_color = rgb(colors[0])
    return n.m


def bark(name, light):
    n = Nodes(name)
    g = n.noise(n.coord((9, 9, 2)), 2.2, 6, 0.7)
    a, b = ('B9B5AB', '55504A') if light else ('5D5043', '2F2822')
    n.p(color=n.ramp(g, (0.35, b), (0.62, a)), rough=0.95, normal=n.bump(g, 0.8, 0.02))
    return n.m


def lawn(name):
    n = Nodes(name)
    v = n.coord()
    slow, mid, fine = n.noise(v, 0.12, 4), n.noise(v, 1.7, 5, 0.65), n.noise(v, 38, 4, 0.75)
    color = n.ramp(slow, (0.3, '56772F'), (0.7, '7A9540'))
    for g, low in ((mid, 0.72), (fine, 0.45)):
        m = n.new('Mix', data_type='RGBA', blend_type='MULTIPLY')
        n.set(m.inputs['Factor'], 1.0)
        n.set(m.inputs[6], color)
        n.set(m.inputs[7], n.ramp(g, (0.3, (low, low, low, 1)), (0.68, (1.08, 1.08, 1.0, 1))))
        color = m.outputs[2]
    n.p(color=color, rough=0.9, normal=n.bump(fine, 0.9, 0.05))
    return n.m


def gravel(name):
    n = Nodes(name)
    g = n.noise(n.coord(), 45, 4, 0.7)
    n.p(color=n.ramp(g, (0.3, '9A8D79'), (0.7, 'CFC4AF')), rough=0.95, normal=n.bump(g, 0.7, 0.02))
    return n.m


def grow(seed, height, spread, count=(10, 5, 4, 3), bare=0.24):
    """The skeleton of a tree: pieces of branches, and the places where leaves hang."""
    dice = random.Random(seed)
    pieces, tips = [], []

    def branch(p, d, long, r, level):
        steps = 6 if level == 0 else 4 if level < 3 else 2
        places = []
        for i in range(steps):
            wild = 0.05 if level == 0 else 0.20
            d = (d + Vector([dice.uniform(-wild, wild) for _ in range(3)]) + Vector((0, 0, 0.05 if level else 0))).normalized()
            q = p + d * long / steps
            r1 = r * (1 - 0.72 * (i + 1) / steps)
            pieces.append((p, q, r * (1 - 0.72 * i / steps), r1))
            places.append((p, q, d, r1))
            p = q
        if level == len(count):
            tips.extend(q for _, q, _, _ in places)
            return
        for i in range(count[level]):
            t = (bare if level == 0 else 0.25) + (1 - (bare if level == 0 else 0.25)) * (i + dice.random() * 0.8) / count[level]
            a, b, way, thick = places[min(steps - 1, int(t * steps))]
            side = Quaternion(way, i * 2.4 + dice.uniform(-0.5, 0.5)) @ way.orthogonal().normalized()
            lift = dice.uniform(0.25, 0.55) if level == 0 else dice.uniform(0.4, 0.8)
            size = spread * (1.0 - 0.62 * max(0, t - 0.35) / 0.65) if level == 0 else long * dice.uniform(0.42, 0.62)
            branch(a.lerp(b, dice.random()), (side + way * lift).normalized(), size, thick * (0.5 if level == 0 else 0.62), level + 1)
        tips.append(p)
    branch(Vector((0, 0, -0.2)), Vector((0, 0, 1)), height * 0.86, height * 0.021, 0)
    return pieces, tips


def mesh(name, pieces, tips, kind, per_tip, seed, light_bark=False, reach=0.34):
    rng = np.random.default_rng(seed)
    verts, faces, sides = [], [], 6
    for p, q, r0, r1 in pieces:
        d = (q - p).normalized()
        a = d.orthogonal().normalized()
        b = d.cross(a)
        k = len(verts)
        for c, r in ((p, r0), (q, r1)):
            verts += [c + (a * math.cos(i * math.tau / sides) + b * math.sin(i * math.tau / sides)) * max(r, 0.004) for i in range(sides)]
        faces += [(k + i, k + (i + 1) % sides, k + sides + (i + 1) % sides, k + sides + i) for i in range(sides)]
    wood = np.array(verts, np.float32).reshape(-1, 3)
    colors, size = LEAF[kind]
    at = np.repeat(np.array(tips, np.float32).reshape(-1, 3), per_tip, axis=0)
    n = len(at)
    at = at + rng.normal(0, reach / 2, (n, 3)).astype(np.float32)
    along = rng.normal(0, 1, (n, 3)) + (0, 0, -0.5)               # leaves hang a little
    along /= np.linalg.norm(along, axis=1)[:, None]
    side = np.cross(along, rng.normal(0, 1, (n, 3)))
    side /= np.linalg.norm(side, axis=1)[:, None]
    up = np.cross(along, side)
    s = (size * rng.uniform(0.7, 1.25, n))[:, None]
    leaf = np.stack([at, at + along * s * 0.45 + side * s * 0.36 + up * s * 0.10, at + along * s,
                     at + along * s * 0.45 - side * s * 0.36 + up * s * 0.10], axis=1).reshape(-1, 3)
    me = bpy.data.meshes.new(name)
    allv = np.concatenate([wood, leaf.astype(np.float32)])
    quads = np.concatenate([np.array(faces, np.int32).reshape(-1, 4), np.arange(4 * n, dtype=np.int32).reshape(-1, 4) + len(wood)])
    me.vertices.add(len(allv))
    me.vertices.foreach_set('co', allv.ravel())
    me.loops.add(quads.size)
    me.loops.foreach_set('vertex_index', quads.ravel())
    me.polygons.add(len(quads))
    me.polygons.foreach_set('loop_start', np.arange(0, quads.size, 4, dtype=np.int32))
    me.materials.append(bark('Bark ' + name, light_bark))
    me.materials.append(leaves('Leaves ' + name, colors))
    index = np.zeros(len(quads), np.int32)
    index[len(faces):] = 1
    me.polygons.foreach_set('material_index', index)
    me.polygons.foreach_set('use_smooth', index == 0)
    me.update(calc_edges=True)
    return me


def bush(seed):
    dice = random.Random(seed)
    tips = []
    for _ in range(420):
        d = Vector([dice.gauss(0, 1) for _ in range(3)]).normalized()
        r = dice.uniform(0.72, 1.0) * (1 + 0.18 * math.sin(5 * d.x + seed) * math.cos(4 * d.y))
        tips.append(Vector((d.x * r, d.y * r, abs(d.z) * r * 0.9 + 0.08)))
    return mesh(f'Bush {seed}', [(Vector((0, 0, 0)), Vector((0, 0, 0.5)), 0.03, 0.01)], tips, 'bush', 26, seed, reach=0.16)


def plant_park():
    kinds = [mesh(f'Tree {i + 1}', *grow(seed, high, wide), kind, per, seed, kind == 'birch')
             for i, (kind, seed, high, wide, per) in enumerate((('linden', 3, 12.0, 4.6, 11), ('maple', 8, 10.5, 4.4, 10),
                                                                ('birch', 21, 13.0, 3.1, 12), ('linden', 34, 9.5, 4.2, 11)))]
    bushes = [bush(1), bush(2)]
    west, east = P.out_w * B.CM, P.out_e * B.CM
    south = P.south * B.CM / 2
    dice = random.Random(11)
    here = B.collection('Park').objects

    def stand(me, x, y, size):
        ob = bpy.data.objects.new(me.name, me)
        ob.location, ob.rotation_euler.z = (x, y, GROUND), dice.uniform(0, math.tau)
        ob.scale = (size * dice.uniform(0.92, 1.08), size * dice.uniform(0.92, 1.08), size)
        here.link(ob)
    path = lambda y: 15.5 + 2.6 * math.sin(y * 0.09 + 0.6)          # how far the path is from the house
    taken = []
    for edge, way in ((west, -1), (east, 1)):
        # some trees by hand, so that the windows show lawn, a trunk and crowns
        for far, y, kind, size in ((9.5, 5.2, 0, 1.0), (11.0, -9.5, 1, 1.0), (21.5, 0.5, 2, 1.0), (23.0, -7.5, 3, 1.1), (27.0, 8.0, 1, 1.15)):
            stand(kinds[kind], edge + way * far, y - south, size)
            taken.append((edge + way * far, y - south))
        tries = 0
        while tries < 900:
            tries += 1
            far = 27 + 62 * dice.random() ** 0.8
            y = dice.uniform(-1, 1) * (16 + far * 0.75)
            x = edge + way * far
            if all((x - a) ** 2 + (y - b) ** 2 > (5.2 if far < 50 else 4.2) ** 2 for a, b in taken):
                stand(dice.choice(kinds), x, y, dice.uniform(0.85, 1.35) * (1 + max(0, far - 50) / 90))
                taken.append((x, y))
        for _ in range(26):
            y = dice.uniform(-26, 26)
            far = path(y) + dice.choice((-1, 1)) * dice.uniform(2.6, 5.5)
            if far > 9:
                stand(dice.choice(bushes), edge + way * far, y, dice.uniform(0.55, 1.15))
        # path
        ys = [q * 0.8 - 60 for q in range(151)]
        v = [(edge + way * (path(y) + side), y, GROUND + 0.02) for y in ys for side in (-1.1, 1.1)]
        me = bpy.data.meshes.new('Path')
        me.from_pydata(v, [], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(ys) - 1)])
        me.materials.append(bpy.data.materials.get('Gravel') or gravel('Gravel'))
        here.link(bpy.data.objects.new('Path', me))
        for y in (-11.5, 2.0):                                       # benches
            x = edge + way * (path(y) + 1.7)
            seat = [(q, q + 0.09, y - 0.9, y + 0.9, 0.42, 0.46) for q in (0, 0.11, 0.22, 0.33)]
            rest = [(0.42, 0.45, y - 0.9, y + 0.9, z, z + 0.09) for z in (0.55, 0.68, 0.81)]
            legs = [(0.02, 0.45, y + s, y + s + 0.06, 0, 0.42) for s in (-0.75, 0.69)] + [(0.45, 0.49, y + s, y + s + 0.06, 0, 0.9) for s in (-0.75, 0.69)]
            for name, boxes, mat in (('Bench', seat + rest, 'Slat'), ('Bench, legs', legs, 'Black frame')):
                cm = [((x + (way * a if way > 0 else way * b)) * 100, (x + (way * b if way > 0 else way * a)) * 100, -d * 100, -c * 100,
                       (GROUND + e) * 100, (GROUND + f) * 100) for a, b, c, d, e, f in boxes]
                B.solid(name, cm, mat, 'Park')
    for x, y, kind, size in ((-7.5, 9.0, 1, 0.95), (-1.0, 11.5, 0, 1.0), (5.5, 9.5, 2, 0.9), (11.5, 12.0, 3, 1.1), (18.0, 9.0, 0, 0.9)):
        stand(kinds[kind], x, y, size)                               # behind the house, only seen from above
    for i in range(16):
        stand(dice.choice(bushes), -3.5 + i * 1.35 + dice.uniform(-0.3, 0.3), dice.choice((2.2, -9.3)) + dice.uniform(-0.5, 0.5), dice.uniform(0.6, 1.0))
    # the floors below ours, seen from above
    B.solid('House below', [(P.out_w - 0.5, P.out_e + 0.5, -S.LONG_WALL - 0.5, P.south + S.LONG_WALL + 0.5, GROUND * 100, -0.5)], 'White wall', 'Park')
    me = bpy.data.meshes.new('Lawn')
    size, n = 300, 60
    v = [((i / n - 0.5) * size, (j / n - 0.5) * size, GROUND - 0.03 + 0.03 * math.sin(i * 1.7) * math.cos(j * 1.3)) for j in range(n + 1) for i in range(n + 1)]
    me.from_pydata(v, [], [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(n) for i in range(n)])
    me.materials.append(lawn('Lawn'))
    here.link(bpy.data.objects.new('Lawn', me))
