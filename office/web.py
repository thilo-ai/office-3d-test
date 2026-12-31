"""The model for the page in site/: the same office from the same sizes, light enough for a phone.

Blender -b --factory-startup -P office/web.py -- <folder> [samples]

It builds everything again with fewer edges, and calculates the daylight once into two pictures ("light maps") that lie
over the model. Writes raw.glb, light-0.webp, light-1.webp, shadow.webp and office.json. After it, site/scripts/model.mjs
packs raw.glb. `npm run model` in site/ does both.
"""
import json
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
import numpy as np
from mathutils import Vector
from office import build as B, furniture, layout as L, materials as M, plan as P, real, shapes, sizes as S

SIZE = 2048                                                  # pixels of one light map
BRIGHTEST = 7.0                                              # the light that is white in the light maps
THIN = 2                                                     # a part is at least as wide, or it stays dark
GAP = 3                                                      # pixels between two parts in a light map
FURNITURE_PIXEL = 0.0116                                     # metres of a piece for one pixel of light
HIDDEN = 'Glass', 'Clear glass'
MIDDLE = {'soil': '33261D', 'bark': '6B5A45', 'brown fabric': '533826', 'black fabric': '2B2C30'}                  # materials that do not know their own middle colour


# ---- the same shapes with fewer edges --------------------------------------------------
class Light(shapes.Shape):
    def add(self, verts, faces, mat, uvs=None):
        if mat == 'mesh grey':                               # the net of the chair becomes one see-through sheet
            nu, nv = 62, 74                                  # as in furniture.office_chair()
            assert len(verts) == nu * nv * 8, 'the net of the chair was changed, change it here too'
            us, vs = [round(i * nu / 8) for i in range(9)], [round(j * nv / 10) for j in range(11)]
            corner = {(0, 0): 0, (1, 0): 1, (1, 1): 2, (0, 1): 3}
            pick = lambda i, j: verts[(min(i, nu - 1) * nv + min(j, nv - 1)) * 8 + corner[int(i == nu), int(j == nv)]]
            verts = [pick(i, j) for i in us for j in vs]
            faces = [(i * 11 + j, (i + 1) * 11 + j, (i + 1) * 11 + j + 1, i * 11 + j + 1) for i in range(8) for j in range(10)]
            uvs = None
        super().add(verts, faces, mat, uvs)

    def box(self, x0, x1, y0, y1, z0, z1, mat, r=0.25, seg=2):
        super().box(x0, x1, y0, y1, z0, z1, mat, r if r >= 0.35 else 0, 1)

    def prism(self, points, h0, h1, mat, r=0.25, seg=2, plane='xy'):
        super().prism(points, h0, h1, mat, r if r >= 0.35 else 0, 1, plane)

    def cells(self, boxes, mat, r=0.2, seg=2):
        super().cells(boxes, mat, r if r >= 0.35 else 0, 1)

    def lathe(self, profile, mat, seg=48, x=0, y=0):
        wide = max(r for r, _ in profile)
        super().lathe(profile, mat, min(seg, 6 if wide < 1 else 10 if wide < 4 else 24), x, y)

    def cyl(self, r, z0, z1, mat, x=0, y=0, seg=40, edge=0.15):
        self.lathe([(0, z0), (r, z0), (r, z1), (0, z1)], mat, seg, x, y)

    def rod(self, p0, p1, r, mat, r1=None, seg=20, edge=0.1):
        a, b = Vector(p0), Vector(p1)
        q = (b - a).to_track_quat('Z', 'Y').to_matrix().to_4x4()
        with self.at(shapes.move(*a) @ q):
            self.lathe([(0, 0), (r, 0), (r if r1 is None else r1, (b - a).length), (0, (b - a).length)], mat, seg)

    def tube(self, path, r, mat, seg=14, closed=False, flat=1.0, up=None):
        p = [Vector(q) for q in path]
        rs = r if isinstance(r, (list, tuple)) else [r] * len(p)
        keep, way = [0], None                                # only the points where the pipe really bends
        for i in range(1, len(p) - 1):
            new = p[i + 1] - p[i]
            way = way or p[i] - p[i - 1]
            if new.length and way.length and way.angle(new) > math.radians(16):
                keep.append(i)
                way = new
        keep.append(len(p) - 1)
        super().tube([p[i] for i in keep], [rs[i] for i in keep], mat, 4 if max(rs) < 0.6 else 6 if max(rs) < 1.4 else 8, closed, flat, up)

    def surface(self, fn, nu, nv, mat, thick=0, back=None):
        leaf = 'leaf' in mat                                 # a leaf is one sheet that is seen from both sides
        super().surface(fn, 2 if leaf else max(2, nu // 4), 6 if leaf else max(3, nv // 4), mat, 0 if leaf else thick, back)

    def cushion(self, w, d, h, mat, fn=None, n=(22, 22), dent=None, piping=None, seams='v', **kw):
        few = [max(6, min(10, q // 2)) for q in n]
        if dent:                                             # the seams stay
            few['uv'.index(seams)] = n['uv'.index(seams)] // 2 * 2
        args = {k: kw.pop(k) for k in ('power', 'corner', 'crown', 'under', 'radius') if k in kw}
        shallow = dent and (lambda u, v: 0.4 * dent(u, v))   # a deep seam needs more edges
        super().cushion(w, d, h, mat, fn, tuple(few), dent=shallow, piping=None, seams=seams, **args)


def fewer_edges():
    order = 'power', 'corner', 'crown', 'under', 'dent', 'piping', 'radius', 'seams'
    plain = Light.cushion

    def cushion(self, w, d, h, mat, fn=None, n=(22, 22), *more, **kw):
        plain(self, w, d, h, mat, fn, n, **dict(zip(order, more)), **kw)
    Light.cushion = cushion
    furniture.Shape = Light


# ---- pictures of the patterns ------------------------------------------------------------
def rect(name, w, h, origin=(0, 0), turned=False, uv=None):
    """A flat piece in the xy plane, or with the grain upwards in xz. Its picture coordinates go from 0 to 1."""
    x, y = origin
    put = (lambda a, b: (a, 0, b)) if turned else (lambda a, b: (a, b, 0))
    me = bpy.data.meshes.new(name)
    me.from_pydata([put(x, y), put(x + w, y), put(x + w, y + h), put(x, y + h)], [], [(0, 1, 2, 3)])
    me.uv_layers.new(name='UVMap').data.foreach_set('uv', [0, 0, 1, 0, 1, 1, 0, 1])
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def target(mat, image):
    t = mat.node_tree
    n = t.nodes.get('bake') or t.nodes.new('ShaderNodeTexImage')
    n.name, n.image = 'bake', image
    t.nodes.active = n


def bake(obs, kind, margin, **kw):
    bpy.ops.object.select_all(action='DESELECT')
    for ob in obs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.bake(type=kind, margin=margin, use_clear=False, **kw)


def pattern(name, mat, w, h, px, py, **kw):
    """The colours of one of our materials as a picture."""
    ob = rect('pattern', w, h, **kw)
    ob.data.materials.append(mat)
    ob.location.z = -50
    image = bpy.data.images.new(name, px, py)
    target(mat, image)
    bpy.context.scene.cycles.samples = 16
    bake([ob], 'DIFFUSE', 0, pass_filter={'COLOR'})
    bpy.data.objects.remove(ob)
    return image


def smaller(image, w):
    k = image.copy()
    k.scale(w, round(w * image.size[1] / image.size[0]))
    return k


# ---- materials for the page --------------------------------------------------------------
# material: picture, metres of one picture, and the direction of the grain. None: the piece has its own coordinates.
def pictures():
    x0, x1, y0, y1 = (q * B.CM for q in P.inner_floor)
    tile = S.KITCHEN_TILES[1] * B.CM
    get = B.material
    oak = pattern('oak', M.get('oak x'), 1.8, 0.9, 1024, 512)
    return {
        'Grey floor': (pattern('floor', get('Grey floor'), x1 - x0, y1 - y0, 4096, 1704, origin=(x0, -y1)), (x1 - x0, y1 - y0), 'floor'),
        'Terrace floor': (pattern('terrace', get('Terrace floor'), 0.6, 0.6, 256, 256), (0.6, 0.6), 'xy'),
        'Bathroom tiles': (pattern('tiles', get('Bathroom tiles'), 0.6, 0.6, 256, 256), (0.6, 0.6), 'xy'),
        'Kitchen tiles': (pattern('kitchen tiles', get('Kitchen tiles'), tile, tile, 256, 256), (tile, tile), 'kitchen'),
        'Slat': (pattern('slats', get('Slat'), 0.6, 2.61, 256, 1024, turned=True), (0.6, 2.61), 'z'),
        'oak x': (oak, (1.8, 0.9), 'x'), 'oak y': (oak, (1.8, 0.9), 'y'), 'oak z': (oak, (1.8, 0.9), 'z grain'),
        'vintage': (pattern('vintage', M.get('vintage'), 0.6, 0.6, 256, 256), (0.6, 0.6), 'xy'),
        'worktop': (pattern('worktop', M.get('worktop'), 0.4, 0.4, 256, 256), (0.4, 0.4), 'xy'),
        'rubber leaf': (pattern('rubber leaf', M.get('rubber leaf'), 1, 1, 128, 256), None, None),
        'snake leaf': (pattern('snake leaf', M.get('snake leaf'), 1, 1, 128, 512), None, None),
    }


def project(me, slot, size, way):
    """Picture coordinates in metres on all faces with this material."""
    uv = me.uv_layers['UVMap'].data
    w, h = size
    for p in me.polygons:
        if p.material_index != slot:
            continue
        flat = max(range(3), key=lambda i: abs(p.normal[i]))
        for k in p.loop_indices:
            x, y, z = me.vertices[me.loops[k].vertex_index].co
            if way == 'floor':
                a, b = x - P.inner_floor[0] * B.CM, y + P.inner_floor[3] * B.CM
            elif way == 'kitchen':
                a, b = x - P.kitchen * B.CM, y + P.stub_s * B.CM
            elif way == 'xy':
                a, b = (y, z) if flat == 0 else (x, z) if flat == 1 else (x, y)
            else:                                            # wood: the grain lies along one axis
                along = {'x': x, 'y': y, 'z': z, 'z grain': z}[way]
                over = {'x': y if flat == 2 else z, 'y': x if flat == 2 else z}.get(way, y if flat == 0 else x)
                a, b = (over, along) if way == 'z' else (along, over)
            uv[k].uv = a / w, b / h


def for_the_page(old, patterns):
    """A simple material with the same colour. The page only knows colour, roughness and metal."""
    name = old.name
    new = bpy.data.materials.new('Page ' + name)
    new.use_nodes = True
    new.diffuse_color = old.diffuse_color
    b, a = new.node_tree.nodes['Principled BSDF'], old.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*old.diffuse_color[:3], 1)
    for k in ('Metallic', 'Roughness'):
        b.inputs[k].default_value = a.inputs[k].default_value if a and not a.inputs[k].is_linked else 0.5
    image = None
    if name in patterns:
        image = patterns[name][0]
    elif name.startswith('screen'):
        image = smaller(next(n.image for n in old.node_tree.nodes if n.type == 'TEX_IMAGE' and n.name != 'bake'), 256 if name in ('screen oven', 'screen desk') else 1024)
        b.inputs['Base Color'].default_value = (0.005, 0.005, 0.006, 1)
        b.inputs['Roughness'].default_value = 0.2
    elif a and a.inputs['Emission Strength'].default_value > 0 and a.inputs['Emission Color'].default_value[0] > 0:
        b.inputs['Emission Color'].default_value = a.inputs['Emission Color'].default_value
        b.inputs['Emission Strength'].default_value = 1.0
    if name in HIDDEN:
        b.inputs['Base Color'].default_value = (0.75, 0.86, 0.86, 1)
        b.inputs['Alpha'].default_value = 0.16
        b.inputs['Roughness'].default_value = 0.05
    if name == 'mesh grey':
        b.inputs['Alpha'].default_value = 0.62
    if image:
        t = new.node_tree.nodes.new('ShaderNodeTexImage')
        t.image = image
        new.node_tree.links.new(t.outputs[0], b.inputs['Emission Color' if name.startswith('screen') else 'Base Color'])
        if name.startswith('screen'):
            b.inputs['Emission Strength'].default_value = 1.0
        if name == 'oak shade':
            b.inputs['Base Color'].default_value = (0.3, 0.3, 0.3, 1)
    return new


def for_the_light(old):
    """The same colour without grain, so the calculated light is clean."""
    if old.name in HIDDEN:
        return old
    new = bpy.data.materials.new('Light ' + old.name)
    new.use_nodes = True
    b, a = new.node_tree.nodes['Principled BSDF'], old.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*old.diffuse_color[:3], 1)
    b.inputs['Roughness'].default_value = 0.8
    if a and old.name.startswith('led'):
        b.inputs['Emission Color'].default_value = a.inputs['Emission Color'].default_value
        b.inputs['Emission Strength'].default_value = a.inputs['Emission Strength'].default_value
    if old.name == 'mesh grey':
        b.inputs['Alpha'].default_value = 0.55
    return new


# ---- light maps --------------------------------------------------------------------------
def unwrap(me, pixels):
    """Lays all faces flat next to each other, for the light."""
    ob = bpy.data.objects.new('unwrap', me)
    bpy.context.scene.collection.objects.link(ob)
    layer = me.uv_layers.new(name='Light')
    me.uv_layers.active = layer
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0, scale_to_bounds=False)
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.data.objects.remove(ob)
    return pack(me, me.uv_layers['Light'], pixels)              # the old name of the layer is not valid any more


def skyline(boxes, scale, pixels):
    """Lays all boxes into the square, each as low as possible. Gives back their corners, or None if they do not fit."""
    line, out = [(0, 0, pixels)], []                         # x, height, width
    for w, h in boxes:
        w, h = math.ceil(max(THIN, w * scale)) + GAP, math.ceil(max(THIN, h * scale)) + GAP
        best = None
        for i, (x, _, _) in enumerate(line):
            if x + w > pixels:
                break
            y, j, left = 0, i, w
            while left > 0:
                y, left, j = max(y, line[j][1]), left - line[j][2], j + 1
            if y + h <= pixels and (best is None or y < best[0]):
                best = y, x, i, j, left
        if best is None:
            return None
        y, x, i, j, left = best
        rest = [(line[j - 1][0] + line[j - 1][2] + left, line[j - 1][1], -left)] if left < 0 else []
        line[i:j] = [(x, y + h, w)] + rest
        out.append((x, y))
    return out


def pack(me, layer, pixels):
    """Fills the square much better than Blender does it with so many long and narrow parts. Gives back its side:
    a small piece with many tiny parts needs a larger one."""
    from bpy_extras.mesh_utils import mesh_linked_uv_islands
    me.uv_layers.active = layer
    uv = np.empty(len(me.loops) * 2, np.float32)
    layer.data.foreach_get('uv', uv)
    uv = uv.reshape(-1, 2)
    parts = []
    for island in mesh_linked_uv_islands(me):
        loops = np.array([k for f in island for k in me.polygons[f].loop_indices])
        q = uv[loops] - uv[loops].min(0)
        if q[:, 1].max() > q[:, 0].max():                    # all parts lie on their long side
            q = np.stack([q[:, 1], q[:, 0].max() - q[:, 0]], 1)
        parts.append((loops, q, q.max(0)))
    parts.sort(key=lambda p: (-p[2][1], -p[2][0]))
    boxes = [tuple(p[2]) for p in parts]
    while skyline(boxes, 0, pixels) is None:
        pixels += 16
    low, high = 0.0, math.sqrt(pixels ** 2 / sum(w * h for w, h in boxes))
    for _ in range(12):
        mid = (low + high) / 2
        low, high = (mid, high) if skyline(boxes, mid, pixels) else (low, mid)
    for (loops, q, size), (x, y) in zip(parts, skyline(boxes, low, pixels)):
        uv[loops] = (q / np.maximum(size, 1e-9) * np.maximum(size * low, THIN) + (x + GAP / 2, y + GAP / 2)) / pixels
    layer.data.foreach_set('uv', uv.ravel())
    return pixels


def shelves(sizes):
    """Places squares in a light map, the big ones first."""
    out, x, y, high = {}, 0, 0, 0
    for name, q in sorted(sizes.items(), key=lambda s: -s[1]):
        if x + q > SIZE:
            x, y, high = 0, y + high, 0
        out[name] = x, y, q
        x, high = x + q, max(high, q)
    if y + high > SIZE:
        raise ValueError(f'the furniture needs {y + high} rows, there are {SIZE}')
    return out


def clean(image):
    """Takes the grain out of the calculated light."""
    s = bpy.context.scene
    tree = bpy.data.node_groups.new('clean', 'CompositorNodeTree')
    tree.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    a, d, o = tree.nodes.new('CompositorNodeImage'), tree.nodes.new('CompositorNodeDenoise'), tree.nodes.new('NodeGroupOutput')
    a.image = image
    tree.links.new(a.outputs[0], d.inputs[0])
    tree.links.new(d.outputs[0], o.inputs[0])
    s.compositing_node_group = tree
    s.render.resolution_x, s.render.resolution_y = image.size
    s.render.image_settings.file_format, s.render.image_settings.color_depth = 'OPEN_EXR', '32'
    s.render.filepath = os.path.join(bpy.app.tempdir, 'clean.exr')
    camera = bpy.data.objects.new('none', bpy.data.cameras.new('none'))
    camera.location.z = -500
    s.collection.objects.link(camera)
    s.camera, s.cycles.samples = camera, 1
    bpy.ops.render.render(write_still=True)
    s.compositing_node_group = None
    done = bpy.data.images.load(s.render.filepath, check_existing=False)
    return pixels(done)


def pixels(image):
    a = np.empty(image.size[0] * image.size[1] * 4, np.float32)
    image.pixels.foreach_get(a)
    return a.reshape(image.size[1], image.size[0], 4)


def save(a, path, quality, alpha=False):
    h, w = a.shape[:2]
    im = bpy.data.images.new('save', w, h, alpha=alpha)
    im.pixels.foreach_set(a.astype(np.float32).ravel())
    im.filepath_raw, im.file_format = path, 'WEBP'
    im.save(quality=quality)


def srgb(v):
    return np.where(v <= 0.0031308, v * 12.92, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - 0.055)


# ---- the parts -------------------------------------------------------------------------
def joined(obs, name):
    """One object from many, in the coordinates of the whole office."""
    out = []
    for ob in obs:
        k = ob.copy()
        k.data = ob.data.copy()
        k.parent, k.matrix_world = None, ob.matrix_world.copy()
        bpy.context.scene.collection.objects.link(k)
        if not k.data.uv_layers:
            k.data.uv_layers.new(name='UVMap')
        out.append(k)
    bpy.ops.object.select_all(action='DESELECT')
    for k in out:
        k.select_set(True)
    bpy.context.view_layer.objects.active = out[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if len(out) > 1:
        bpy.ops.object.join()
    out[0].name = out[0].data.name = name
    return out[0]


def unseen_faces(ob):
    """Takes away the faces nobody can see: under the floor and under the walls. The edge of the floor becomes white."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z < -0.9 and f.calc_center_median().z < 0.03], context='FACES')
    white = ob.data.materials.find('White wall')
    for f in bm.faces:
        if f.calc_center_median().z < -0.01:
            f.material_index = white
    bm.to_mesh(ob.data)
    bm.free()


def logo_picture():
    """The logo as a picture on the wall, like in the pictures and in the film. Its shapes stay out of the model."""
    parts = [o for o in bpy.data.objects if o.name.startswith('Logo')]
    if not parts:
        return None, []
    corners = [o.matrix_world @ Vector(c) for o in parts for c in o.bound_box]
    x0, x1, z0, z1 = min(c.x for c in corners), max(c.x for c in corners), min(c.z for c in corners), max(c.z for c in corners)
    y, w, h, mid = max(c.y for c in corners), x1 - x0 + 0.04, z1 - z0 + 0.04, ((x0 + x1) / 2, (z0 + z1) / 2)
    s = bpy.context.scene
    others = [o for o in s.objects if o not in parts and not o.hide_render]
    before = [(slot, slot.material) for o in parts for slot in o.material_slots]
    for o in others:
        o.hide_render = True
    for slot, m in before:
        flat = bpy.data.materials.new('flat')
        flat.use_nodes = True
        flat.node_tree.nodes.clear()
        e, out = flat.node_tree.nodes.new('ShaderNodeEmission'), flat.node_tree.nodes.new('ShaderNodeOutputMaterial')
        e.inputs[0].default_value = m.diffuse_color
        flat.node_tree.links.new(e.outputs[0], out.inputs[0])
        slot.material = flat
    cam = bpy.data.cameras.new('Logo')
    cam.type, cam.ortho_scale = 'ORTHO', max(w, h)
    eye = bpy.data.objects.new('Logo camera', cam)
    s.collection.objects.link(eye)
    eye.location, eye.rotation_euler = (mid[0], y + 1, mid[1]), (math.pi / 2, 0, math.pi)
    view = s.view_settings.view_transform, s.view_settings.look
    s.view_settings.look = 'None'
    s.view_settings.view_transform = 'Standard'
    s.camera, s.render.film_transparent, s.cycles.samples = eye, True, 64
    s.render.resolution_x, s.render.resolution_y = 1024, round(1024 * h / w)
    s.render.image_settings.file_format, s.render.image_settings.color_mode = 'PNG', 'RGBA'
    s.render.filepath = os.path.join(bpy.app.tempdir, 'sign.png')
    bpy.ops.render.render(write_still=True)
    s.render.film_transparent = False
    s.view_settings.view_transform, s.view_settings.look = view
    for o in others:
        o.hide_render = False
    for slot, m in before:
        slot.material = m
    image = bpy.data.images.load(s.render.filepath)
    image.name = 'sign'
    image.pack()
    me = bpy.data.meshes.new('Sign')
    a, b, c, d = mid[0] + w / 2, mid[0] - w / 2, mid[1] - h / 2, mid[1] + h / 2
    y = -P.south * B.CM + 0.014
    me.from_pydata([(a, y, c), (b, y, c), (b, y, d), (a, y, d)], [], [(0, 1, 2, 3)])
    me.uv_layers.new(name='UVMap').data.foreach_set('uv', [0, 0, 1, 0, 1, 1, 0, 1])
    m = bpy.data.materials.new('sign')
    m.use_nodes = True
    m.diffuse_color = (0.8, 0.8, 0.8, 1)
    me.materials.append(m)
    ob = bpy.data.objects.new('Sign', me)
    s.collection.objects.link(ob)
    return (ob, image), parts


# ---- numbers for the page ------------------------------------------------------------------
KITCHEN = 'Kitchen'


def numbers():
    """Rooms, walls and views for the little plan and the camera of the page. Metres: x to the east, y to the south."""
    cm = lambda q: [round(v * B.CM, 3) for v in q]
    r = dict(P.rooms)
    x0, x1, y0, y1 = r['Big office']
    r['Big office'], r[KITCHEN] = (x0, P.glass_x, y0, y1), (P.glass_x, x1, y0, y1)
    keys = {'big': 'Big office', 'kitchen': KITCHEN, 'small': 'Small office', 'three': 'Office for three', 'meeting': 'Meeting room'}
    from office.drawings import big_parts
    split = dict(zip(('big', 'kitchen'), big_parts()))       # the same areas as in the PDF
    rooms = []
    for key, eye, at in [('whole', *L.above(6.6, -3.05, 24.5, -14, 58))] + L.VIEWS:
        way = [round(a - b, 3) for a, b in zip(eye, at)]
        box = cm(r[keys[key]]) if key in keys else cm((P.out_w, P.out_e, -S.LONG_WALL, P.south + S.LONG_WALL))
        rooms.append({'key': key, 'name': keys.get(key, 'Whole office'), 'box': box, 'from': way,
                      'area': round(split.get(key) or (box[1] - box[0]) * (box[3] - box[2]), 1)})
    solid, clear = [], []
    for w in P.walls:
        for a0, a1, b0, b1, z0, z1 in B.wall_boxes(w):
            if z0 == 0:
                (clear if z1 < 150 else solid).append(cm((a0, a1, b0, b1)))
    for w in P.windows:
        o, k = w.opening, w.wall
        if o.z0 == 0:
            clear.append(cm((k.x0, k.x1, o.a0, o.a1)))
    f = S.GLASS_FRAME[1] / 2
    clear.append(cm((P.glass_x - f, P.glass_x + f, P.glass_door.a1, P.glass_s)))
    return {'rooms': rooms, 'walls': solid, 'windows': clear, 'ceiling': S.CEILING * B.CM, 'light': BRIGHTEST}


# ---- all together ----------------------------------------------------------------------------
def main():
    folder, *rest = sys.argv[sys.argv.index('--') + 1:]
    samples = int(rest[0]) if rest else 384
    os.makedirs(folder, exist_ok=True)
    s = bpy.context.scene
    from office import pictures as camera
    fewer_edges()
    items = L.everything()
    real.daylight()
    camera.setup(960, 16)
    s.cycles.use_adaptive_sampling = False
    s.render.bake.use_selected_to_active = False
    bpy.context.view_layer.update()
    ceiling = [o for o in s.objects if o.users_collection and o.users_collection[0].name == 'Ceiling']
    for o in ceiling:
        bpy.data.objects.remove(o)                           # everybody looks in from above, as in the picture from above
    for name, color in MIDDLE.items():
        M.get(name).diffuse_color = M.rgb(color)
    patterns = pictures()
    sign, logo = logo_picture()
    print('READY patterns', flush=True)

    # the building in one piece, the glass on its own, and the furniture where one shape is used again and again
    fixed = [o for o in s.objects if o.type == 'MESH' and o not in items and o not in logo and o.name != 'Sign']
    fixed = [o for o in fixed if not o.data.name.startswith('Piece ')]
    is_glass = lambda o: o.data.materials[0].name in HIDDEN
    glass, building = joined([o for o in fixed if is_glass(o)], 'Glass'), joined([o for o in fixed if not is_glass(o)], 'Building')
    for o in fixed:
        if not is_glass(o):
            bpy.data.objects.remove(o)
    unseen_faces(building)
    pieces = [o for o in s.objects if o.type == 'MESH' and o.data.name.startswith('Piece ')]
    if sign:
        pieces.append(sign[0])
    for me in {o.data for o in pieces} | {building.data}:
        for i, m in enumerate(me.materials):
            if m.name in patterns and patterns[m.name][1]:
                project(me, i, *patterns[m.name][1:])

    unwrap(building.data, SIZE)
    need = {}
    for me in {o.data for o in pieces}:
        area = sum(p.area for p in me.polygons)
        side = min(512, max(32, math.ceil(math.sqrt(area / 0.55) / FURNITURE_PIXEL / 16) * 16))
        side = unwrap(me, side)
        need |= {o.name: side for o in pieces if o.data == me}
    place = shelves(need)

    # light
    lit, page = {}, {}
    everything = [building, glass] + pieces
    for m in {slot.material for o in everything for slot in o.material_slots} | {m for o in everything for m in o.data.materials}:
        lit[m.name], page[m.name] = for_the_light(m), for_the_page(m, patterns)
    maps = [bpy.data.images.new(f'light {i}', SIZE, SIZE, float_buffer=True) for i in (0, 1)]
    ground = rect('Ground', 44, 32, origin=(-15, -19))
    ground.location.z = -S.FLOOR * B.CM
    white = bpy.data.materials.new('Ground')
    white.use_nodes = True
    white.diffuse_color = (0.8, 0.8, 0.8, 1)
    ground.data.materials.append(for_the_light(white))
    shade = bpy.data.images.new('shade', 704, 512, float_buffer=True)

    shine = {'pass_filter': {'DIRECT', 'INDIRECT'}}
    copies = {}
    for o in pieces + [building]:
        k = o.copy()
        k.data = o.data.copy()
        s.collection.objects.link(k)
        for i, slot in enumerate(o.material_slots):
            k.data.materials[i] = lit[slot.material.name]
            k.material_slots[i].link = 'DATA'
        k.data.uv_layers.active = k.data.uv_layers['Light']
        if o in pieces:
            x, y, q = (v / SIZE for v in place[o.name])
            uv = np.empty(len(k.data.loops) * 2, np.float32)
            k.data.uv_layers['Light'].data.foreach_get('uv', uv)
            k.data.uv_layers['Light'].data.foreach_set('uv', (uv.reshape(-1, 2) * q + (x, y)).ravel())
        copies[o.name] = k
        o.hide_render = True
    if sign:
        copies['Sign'].hide_render = True
    s.cycles.samples = samples

    def light(ob, image):
        for m in ob.data.materials:
            target(m, image)
        bake([ob], 'DIFFUSE', GAP, **shine)
    light(copies['Building'], maps[0])
    light(ground, shade)
    print('READY light of the building', flush=True)
    s.cycles.samples = max(16, samples // 2)
    for i, o in enumerate(pieces):
        if o.name == 'Sign':
            for q in logo:
                q.hide_render = True
            copies['Sign'].hide_render = False
        light(copies[o.name], maps[1])
    print('READY light of the furniture', flush=True)
    for q in list(copies.values()) + logo + [ground]:
        bpy.data.objects.remove(q)
    for i, im in enumerate(maps):
        raw = pixels(im)
        empty = raw[..., :3].sum(-1) == 0
        print('LIGHT', i, 'middle', round(float(np.median(raw[~empty][:, :3])), 3), '99.5 %', round(float(np.percentile(raw[..., :3], 99.5)), 2))
        a = clean(im)
        a[..., :3] = srgb(np.clip(a[..., :3] / BRIGHTEST, 0, 1))
        a[..., 3] = 1
        save(a, os.path.join(folder, f'light-{i}.webp'), 92)
    g = clean(shade)[..., :3].mean(-1)
    full = np.median(g)                                      # most of the ground lies in the sun
    h, w = g.shape                                           # fades out to the edge, so the ground has no border
    away = np.minimum(1, np.hypot((np.arange(w) + 0.5) / w * 2 - 1, (np.arange(h)[:, None] + 0.5) / h * 2 - 1))
    dark = np.clip(1 - g / full, 0, 1) * np.clip((1 - away) * 3.2, 0, 1)
    a = np.zeros((h, w, 4), np.float32)
    a[..., :3], a[..., 3] = (0.16, 0.24, 0.23), dark * 0.7
    save(a, os.path.join(folder, 'shadow.webp'), 80, True)

    # the file
    for o in everything:
        o.hide_render = False
        for slot in o.material_slots:
            if slot.link == 'OBJECT':
                slot.material = page[slot.material.name]
    for me in {o.data for o in everything}:
        for i, m in enumerate(me.materials):
            if m.name in page:
                me.materials[i] = page[m.name]
    if sign:
        t = sign[0].data.materials[0].node_tree
        n = t.nodes.new('ShaderNodeTexImage')
        n.image = sign[1]
        b = t.nodes['Principled BSDF']
        t.links.new(n.outputs[0], b.inputs['Base Color'])
        t.links.new(n.outputs[1], b.inputs['Alpha'])
    building['light'] = [0, 0.0, 0.0, 1.0]
    for o in pieces:                                         # glTF counts the rows of a picture from above
        x, y, q = (v / SIZE for v in place[o.name])
        o['light'] = [1, x, 1 - y - q, q]
        o.parent, o.matrix_world = None, o.matrix_world.copy()
    bpy.ops.object.select_all(action='DESELECT')
    for o in everything:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(folder, 'raw.glb'), export_format='GLB', use_selection=True, export_yup=True,
                              export_image_format='WEBP', export_image_quality=78, export_extras=True, export_apply=False,
                              export_animations=False, export_lights=False, export_cameras=False, export_materials='EXPORT')
    with open(os.path.join(folder, 'office.json'), 'w') as f:
        json.dump(numbers(), f, separators=(',', ':'))
    count = lambda me: sum(len(p.vertices) - 2 for p in me.polygons)
    print('TRIANGLES', sum(count(o.data) for o in everything), 'different', sum(count(me) for me in {o.data for o in everything}))
    for me in sorted({o.data for o in everything}, key=count):
        print('  ', me.name, count(me))
    print('READY')


if __name__ == '__main__':
    main()
