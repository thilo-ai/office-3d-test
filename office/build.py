"""Makes the Blender objects from the plan. 1 Blender unit is 1 metre, north is +Y."""
import math
import bpy
from mathutils import Vector
from . import plan as P, sizes as S

CM = 0.01
OLD = 'old '
COLORS = {                       # plain colours for now, the look comes later
    'White wall': (0.86, 0.86, 0.85, 1), 'Grey floor': (0.36, 0.37, 0.38, 1),
    'Terrace floor': (0.52, 0.52, 0.51, 1), 'White door': (0.80, 0.80, 0.79, 1),
    'Black frame': (0.03, 0.03, 0.035, 1), 'Glass': (0.62, 0.78, 0.86, 0.25),
    'Clear glass': (0.66, 0.82, 0.86, 0.06),
}


def clear():
    """Empties the scene. The window may still be drawing the old materials and pictures at this moment,
    and Blender crashes when they vanish under it. So they only get a new name here, and are deleted
    at the next call, when nothing has used them for a whole build."""
    for group in (bpy.data.objects, bpy.data.meshes, bpy.data.lights, bpy.data.cameras, bpy.data.curves,
                  bpy.data.collections):
        for item in list(group):
            group.remove(item)
    kept = (bpy.data.materials, bpy.data.worlds, bpy.data.images)
    for group in kept:
        for item in list(group):
            if item.name.startswith(OLD):
                group.remove(item)
    for group in kept:
        for item in list(group):
            if group is not bpy.data.images or item.name.startswith('Screen '):
                item.name = OLD + item.name


def material(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    from . import real
    if name in real.MAKE:
        return real.MAKE[name](name)
    color = COLORS[name]
    m = bpy.data.materials.new(name)
    m.diffuse_color = color
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color[:3], 1)
    b.inputs['Alpha'].default_value = color[3]
    if color[3] < 1:
        m.surface_render_method = 'BLENDED'          # clear glass, no grain
    b.inputs['Roughness'].default_value = 0.05 if color[3] < 1 else 0.7
    return m


def light():
    """An even white sky and a soft sun, so that white walls look white. The camera sees a grey sky."""
    scene = bpy.context.scene
    scene.view_settings.view_transform = 'Khronos PBR Neutral'
    scene.eevee.use_raytracing = scene.eevee.use_shadow_jitter_viewport = True
    world = scene.world = bpy.data.worlds.new('Sky')
    world.use_nodes = True
    n, link = world.node_tree.nodes, world.node_tree.links.new
    n.clear()
    out, mix, path = n.new('ShaderNodeOutputWorld'), n.new('ShaderNodeMixShader'), n.new('ShaderNodeLightPath')
    sky, seen = n.new('ShaderNodeBackground'), n.new('ShaderNodeBackground')
    sky.inputs[0].default_value, sky.inputs[1].default_value = (1, 1, 1, 1), 0.95
    seen.inputs[0].default_value = (0.10, 0.115, 0.135, 1)
    link(path.outputs['Is Camera Ray'], mix.inputs[0])
    link(sky.outputs[0], mix.inputs[1])
    link(seen.outputs[0], mix.inputs[2])
    link(mix.outputs[0], out.inputs[0])
    sun = bpy.data.lights.new('Sun', 'SUN')
    sun.energy, sun.angle = 1.2, 0.6
    ob = bpy.data.objects.new('Sun', sun)
    ob.rotation_euler = (math.radians(10), math.radians(9), 0)
    collection('Light').objects.link(ob)


def collection(name):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(c)
    return c


def mesh_object(name, verts, faces, mat, coll):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.materials.append(material(mat))
    me.update()
    ob = bpy.data.objects.new(name, me)
    collection(coll).objects.link(ob)
    return ob


def solid(name, boxes, mat, coll, origin=(0, 0, 0)):
    """One object from boxes (x0, x1, y0, y1, z0, z1) in plan cm. Faces between boxes are left out."""
    axes = [sorted({v for b in boxes for v in b[i:i + 2]}) for i in (0, 2, 4)]
    full = set()
    for i in range(len(axes[0]) - 1):
        for j in range(len(axes[1]) - 1):
            for k in range(len(axes[2]) - 1):
                c = [(axes[n][q] + axes[n][q + 1]) / 2 for n, q in enumerate((i, j, k))]
                if any(b[0] < c[0] < b[1] and b[2] < c[1] < b[3] and b[4] < c[2] < b[5] for b in boxes):
                    full.add((i, j, k))
    verts, index, faces = [], {}, []

    def vert(i, j, k):
        if (i, j, k) not in index:
            index[i, j, k] = len(verts)
            verts.append((axes[0][i] * CM - origin[0], -axes[1][j] * CM - origin[1],
                          axes[2][k] * CM - origin[2]))
        return index[i, j, k]

    sides = {(-1, 0, 0): ((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)),
             (1, 0, 0): ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)),
             (0, -1, 0): ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)),
             (0, 1, 0): ((0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)),
             (0, 0, -1): ((0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)),
             (0, 0, 1): ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1))}
    for c in sorted(full):
        for d, corners in sides.items():
            if tuple(a + b for a, b in zip(c, d)) not in full:
                # the plan's y points south, so the order of the corners is turned around
                faces.append([vert(*(a + b for a, b in zip(c, q))) for q in reversed(corners)])
    ob = mesh_object(name, verts, faces, mat, coll)
    ob.location = origin
    return ob


def wall_boxes(w):
    a0, a1 = (w.x0, w.x1) if w.along_x else (w.y0, w.y1)
    boxes, at = [], a0

    def add(p, q, z0, z1):
        if q > p and z1 > z0:
            boxes.append((p, q, w.y0, w.y1, z0, z1) if w.along_x else (w.x0, w.x1, p, q, z0, z1))
    for o in sorted(w.openings, key=lambda o: o.a0):
        add(at, o.a0, 0, w.top)
        add(o.a0, o.a1, 0, o.z0)
        add(o.a0, o.a1, o.z1, w.top)
        at = o.a1
    add(at, a1, 0, w.top)
    return boxes


def across(w, d0, d1, a0, a1, z0, z1):
    """A box in a wall: d across the wall from its north or west face, a along it."""
    if w.along_x:
        return (a0, a1, w.y0 + d0, w.y0 + d1, z0, z1)
    return (w.x0 + d0, w.x0 + d1, a0, a1, z0, z1)


def thickness(w):
    return (w.y1 - w.y0) if w.along_x else (w.x1 - w.x0)


# ---- parts -----------------------------------------------------------------
def floors():
    for name, (x0, x1, y0, y1), mat in (('Floor', P.inner_floor, 'Grey floor'),
                                        ('Terrace floor', P.terrace_floor, 'Terrace floor')):
        yield solid(name, [(x0, x1, y0, y1, -S.FLOOR, 0)], mat, 'Floor')


def ceiling():
    """Closes the rooms for pictures from the inside. Hidden in the window, or nobody could look in."""
    x0, x1, y0, y1 = P.inner_floor
    ob = solid('Ceiling', [(x0, x1, y0, y1, S.CEILING, S.CEILING + S.FLOOR)], 'White wall', 'Ceiling')
    ob.hide_viewport = ob.hide_render = True
    return ob


def wall(w):
    return solid(w.name, wall_boxes(w), 'White wall', 'Walls')


def railing():
    r, bar = P.railing, S.RAILING
    boxes = [(r.x0, r.x1, r.y0, r.y1, z, z + bar) for z in (10, r.top / 2, r.top - bar)]
    posts = max(2, round((r.y1 - r.y0) / 100) + 1)
    for i in range(posts):
        y = r.y0 + (r.y1 - r.y0 - bar) * i / (posts - 1)
        boxes.append((r.x0, r.x1, y, y + bar, 0, r.top))
    return solid(r.name, boxes, 'Black frame', 'Terrace')


def window(w):
    o, f, mid = w.opening, S.WINDOW_FRAME, thickness(w.wall) / 2
    d0, d1 = mid - S.WINDOW_FRAME_DEPTH / 2, mid + S.WINDOW_FRAME_DEPTH / 2
    box = lambda *a: across(w.wall, d0, d1, *a)
    parts = [box(o.a0, o.a1, o.z0, o.z0 + f), box(o.a0, o.a1, o.z1 - f, o.z1),
             box(o.a0, o.a0 + f, o.z0, o.z1), box(o.a1 - f, o.a1, o.z0, o.z1)]
    for i in range(1, w.panes):
        m = o.a0 + (o.a1 - o.a0) * i / w.panes
        parts.append(box(m - f / 2, m + f / 2, o.z0, o.z1))
    frame = solid(w.name, parts, 'Black frame', 'Windows')
    glass = solid(w.name + ', glass', [across(w.wall, mid - 0.5, mid + 0.5, o.a0 + f, o.a1 - f, o.z0 + f, o.z1 - f)],
                  'Glass', 'Windows')
    return frame, glass


def door(d):
    """Frame and leaf. The leaf turns around its hinge; its angle when open is in leaf['open']."""
    w, o, f, t = d.wall, d.opening, d.frame, thickness(d.wall)
    top = o.z1 - S.DOOR_FRAME
    box = lambda *a: across(w, -1, t + 1, *a)              # 1 cm in front of the wall on both sides
    frame = solid(d.name + ', frame', [box(o.a0, o.a0 + f, 0, o.z1), box(o.a1 - f, o.a1, 0, o.z1),
                                       box(o.a0, o.a1, top, o.z1)], 'White door', 'Doors')
    low = d.hinge == 'low'
    a = o.a0 + f if low else o.a1 - f
    face = (w.y1 if d.swing > 0 else w.y0) if w.along_x else (w.x1 if d.swing > 0 else w.x0)
    way = 1 if low else -1
    if w.along_x:
        hinge, closed, opened = (a, face), Vector((way, 0)), Vector((0, -d.swing))
    else:
        hinge, closed, opened = (face, a), Vector((0, -way)), Vector((d.swing, 0))
    turn = 1 if closed.x * opened.y - closed.y * opened.x > 0 else -1
    width, y0, y1 = (o.a1 - o.a0 - 2 * f) * CM, *sorted((0, -turn * S.DOOR_LEAF * CM))
    z0, z1 = 0.005, top * CM - 0.003
    v = [(x, y, z) for z in (z0, z1) for x, y in ((0, y0), (width, y0), (width, y1), (0, y1))]
    leaf = mesh_object(d.name, v, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)],
                       'White door', 'Doors')
    leaf.location = (hinge[0] * CM, -hinge[1] * CM, 0)
    leaf['closed'] = math.atan2(closed.y, closed.x)
    leaf['open'] = leaf['closed'] + turn * math.pi / 2 * d.is_open
    leaf.rotation_euler.z = leaf['open']
    return frame, leaf


def glass_wall():
    """The parts of the glass wall in the order in which they are put up; the last one is the sliding door.
    door['closed'] and door['open'] are its places along the wall, in metres."""
    f, deep = S.GLASS_FRAME
    x0, x1, d = P.glass_x - deep / 2, P.glass_x + deep / 2, P.glass_door
    n, s, top, bar = P.glass_n, P.glass_s, S.CEILING, d.z1
    first = d.a1 + f                                        # the fixed glass starts here
    wide = (s - f - first - (S.GLASS_PANES - 1) * f) / S.GLASS_PANES
    panes = [(first + i * (wide + f), first + i * (wide + f) + wide) for i in range(S.GLASS_PANES)]
    posts = [(n, n + f), (d.a1, first)] + [(b, b + f) for _, b in panes]
    parts = [(x0, x1, a, b, 0, top) for a, b in posts]
    parts += [(x0, x1, n, s, bar, bar + f), (x0, x1, n, s, top - f, top), (x0, x1, first, s, 0, f)]
    yield solid('Glass wall, frame', parts, 'Black frame', 'Glass wall')
    c = P.glass_x
    for i, (a, b, z0, z1) in enumerate([(a, b, f, bar) for a, b in panes] +
                                       [(a, b, bar + f, top - f) for a, b in [(d.a0, d.a1)] + panes]):
        yield solid(f'Glass wall, pane {i + 1}', [(c - 0.5, c + 0.5, a, b, z0, z1)], 'Clear glass', 'Glass wall')
    # the door hangs from a rail on the kitchen side
    over = (S.GLASS_DOOR_LEAF - S.GLASS_DOOR) / 2
    y0, y1, travel = d.a0 - over, d.a1 + over, S.GLASS_DOOR
    yield solid('Glass wall, rail', [(x1, x1 + 5, y0, y1 + travel, bar - 1, bar + f)], 'Black frame', 'Glass wall')
    g0, g1, w = x1 + 0.8, x1 + 4.0, 4.5
    z0, z1 = 0.8, bar - 1.2
    leaf = solid('Sliding door', [(g0, g1, y0, y0 + w, z0, z1), (g0, g1, y1 - w, y1, z0, z1), (g0, g1, y0, y1, z0, z0 + w),
                                  (g0, g1, y0, y1, z1 - w, z1),
                                  (g1, g1 + 3.4, y0 + 1.4, y0 + 3.2, 88, 90), (g1, g1 + 3.4, y0 + 1.4, y0 + 3.2, 126, 128),
                                  (g1 + 1.8, g1 + 3.4, y0 + 1.4, y0 + 3.2, 84, 132)], 'Black frame', 'Glass wall')
    mid = (g0 + g1) / 2
    glass = solid('Sliding door, glass', [(mid - 0.4, mid + 0.4, y0 + w, y1 - w, z0 + w, z1 - w)], 'Clear glass', 'Glass wall')
    glass.parent = leaf
    leaf['closed'], leaf['open'] = 0.0, -travel * S.GLASS_DOOR_OPEN * CM
    leaf.location.y = leaf['open']
    yield leaf


def everything():
    """The whole empty office at once, for pictures without a window."""
    clear()
    light()
    list(floors())
    for w in P.walls:
        wall(w)
    railing()
    for w in P.windows:
        window(w)
    for d in P.doors:
        door(d)
    ceiling()
