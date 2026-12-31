"""What the open window can show: the empty office, the furniture catalogue, and the furnished rooms."""
import math
import os
import bpy
from mathutils import Vector
from . import build as B, catalogue, furniture as F, layout as L, plan as P, real, sizes as S, view as V

CENTER = (6.9, -3.2, 0.6)


def around(degrees, distance, height):
    """A place around the middle of the office. 0 degrees looks from the south to the north."""
    a = math.radians(degrees)
    return (CENTER[0] + distance * math.sin(a), CENTER[1] - distance * math.cos(a), height)


def empty_office():
    B.clear()
    B.light()
    V.plain_look()
    V.put(around(-32, 15.5, 12.5), CENTER)
    yield 0.4
    for _ in B.floors():
        yield 0.4

    # a new wall starts every 0.2 seconds and needs 0.5 seconds to grow, while the view turns slowly
    walls, whole = [], len(P.walls) * 0.2 + 0.5
    for k in V.clock(whole):
        now = k * whole
        while len(walls) < len(P.walls) and len(walls) * 0.2 <= now:
            walls.append(B.wall(P.walls[len(walls)]))
        for i, o in enumerate(walls):
            o.scale.z = max(0.01, 1 - (1 - min(1, (now - i * 0.2) / 0.5)) ** 2)
        V.put(around(-32 + 32 * k, 15.5, 12.5), CENTER)
        yield V.FRAME
    B.railing()
    yield 0.3
    for w in P.windows:
        B.window(w)
        yield 0.3
    leaves = []
    for d in P.doors:
        leaf = B.door(d)[1]
        leaf.rotation_euler.z = leaf['closed']
        leaves.append(leaf)
        yield 0.25
    for k in V.clock(1.2):
        k = k * k * (3 - 2 * k)
        for leaf in leaves:
            leaf.rotation_euler.z = leaf['closed'] + (leaf['open'] - leaf['closed']) * k
        yield V.FRAME
    B.ceiling()
    yield from V.move(around(0, 7.5, 15.5), CENTER, 2.5)


def furniture():
    yield from catalogue.show()


def drop(items):
    """Lets some pieces come down from above together."""
    obs = [L.put(i) for i in items]
    for k in V.clock(0.4):
        for o, i in zip(obs, items):
            o.location.z = i.z / 100 + 0.5 * (1 - k) ** 2
        yield V.FRAME


def house(ready, tiles=True):
    """The empty office rises quickly. The items in 'ready' stand in it from the start."""
    B.clear()
    V.plain_look()
    V.space().lens = L.LENS
    B.light()
    V.put(around(-16, 21, 21), CENTER)
    list(B.floors())
    yield 0.3
    walls = [B.wall(w) for w in P.walls]
    for k in V.clock(0.5):
        for o in walls:
            o.scale.z = max(0.01, 1 - (1 - k) ** 2)
        yield V.FRAME
    B.railing()
    for w in P.windows:
        B.window(w)
    for d in P.doors:
        B.door(d)
    B.ceiling()
    if ready:
        list(B.glass_wall())
        real.details(tiles)
    for i in ready:
        L.put(i)
    yield 0.4
    for piece in sorted({i.piece for i in L.ITEMS}):      # make the meshes first, so nothing stops later
        F.mesh(piece)
        yield 0.1


def rooms(done=()):
    """The furniture comes in, room by room. Rooms in 'done' are furnished from the start, because
    everybody has seen them already."""
    yield from house([i for i in L.ITEMS if i.room in done])
    for room, eye, target in L.VIEWS:
        if room in done:
            continue
        yield from V.move(eye, target, 1.8)
        for group in L.groups(room):
            yield from drop(group)
            yield 0.2
        if room == 'big':
            yield from V.move(*L.GLASS_VIEW, 1.8)
            yield from glass_wall()
        yield 0.8
    yield from V.move(*L.WHOLE, 2.5)


def rest():
    """All rooms after the big one."""
    yield from rooms(done=('big',))


def slide(items, dx, dy):
    """Puts pieces dx, dy (cm on the plan) beside their place. Gives back a generator that slides them in."""
    before = set(bpy.context.scene.objects)
    for i in items:
        L.put(i)
    new = [o for o in bpy.context.scene.objects if o not in before and o.parent is None]    # with the lights
    ends = [o.location.copy() for o in new]

    def at(k):
        for o, end in zip(new, ends):
            o.location = end.x + dx / 100 * k, end.y - dy / 100 * k, end.z

    def go():
        for k in V.clock(1.4):
            at(1 - k * k * (3 - 2 * k))
            yield V.FRAME
    at(1)
    return go()


def view_of(room):
    return next(v[1:] for v in L.VIEWS if v[0] == room)


def changes():
    """The last changes: the meeting table 10 cm down, then radiators, air conditioners and the kitchen tiles."""
    new = lambda i: i.piece.startswith(('radiator', 'air conditioner'))
    table = [i for i in L.ITEMS if i.room == 'meeting' and i.group.split('/')[0] == 'table']
    yield from house([i for i in L.ITEMS if i not in table and not new(i)], tiles=False)
    way = slide(table, 0, -10)
    yield from V.move(*view_of('meeting'), 1.8)
    yield 1.0
    yield from way
    yield 1.2
    for room, view in (('three', L.above(13.9, -0.35, 11.0, -24, 58)), ('small', L.above(1.5, -1.75, 8.5, -170, 66)),
                       ('big', L.above(1.9, -5.7, 10.5, -165, 52))):
        yield from V.move(*view, 1.8)
        for i in L.ITEMS:
            if i.room == room and new(i):
                yield from drop([i])
        yield 0.8
        if room == 'big':                                     # the radiator behind the camera
            yield from V.move(*L.above(1.6, -3.6, 8.0, -20, 55), 1.8)
            yield 0.8
    yield from V.move(*view_of('kitchen'), 1.8)
    for row in real.kitchen_tiles():
        end = row.location.x
        for k in V.clock(0.35):
            row.location.x = end - 0.45 * (1 - k) ** 2
            yield V.FRAME
    yield 1.0
    yield from V.move(*L.WHOLE, 2.0)


def pictures(folder):
    """The finished pictures of pictures.py as boards behind the office: first the office from above, then room by room."""
    from .pictures import VIEWS
    yield from drawings(folder, [name + '.jpg' for name in VIEWS], 7.2, 9 / 16, 4, 10.6, 1.0, 44, True, 1.1)


def floors(folder):
    """The big office with the grey carpet and with the oak: first the carpet slides over the floor of the model and
    away again, then the two pictures of pictures.FLOORS come down side by side. The oak stays."""
    from .pictures import FLOOR_VIEW, FLOORS
    yield from house(L.ITEMS)
    felt = real.carpet()
    me = felt.data
    x0, x1 = min(v.co.x for v in me.vertices), max(v.co.x for v in me.vertices)
    edge = [v for v in me.vertices if v.co.x == x0]           # it comes in from the glass wall

    def cover(k):
        for v in edge:
            v.co.x = x1 - max(0.001, k) * (x1 - x0)
        me.update()
    cover(0)
    yield 0.4
    yield from V.move(*L.above(2.6, -3.3, 9.5, -24, 50), 2.0)
    yield 1.0
    eye, target = Vector(FLOOR_VIEW[0]), Vector(FLOOR_VIEW[1])
    yield from V.move(eye, target, 2.5, lens=36)              # the same place as in the pictures
    yield 1.5
    for a, b, wait in ((0, 1, 3.0), (1, 0, 2.5)):
        for k in V.clock(2.5):
            cover(a + (b - a) * k * k * (3 - 2 * k))
            yield V.FRAME
        yield wait
    felt.hide_viewport = True
    yield from V.move(*L.WHOLE, 2.5, lens=L.LENS)
    yield from boards(folder, [name + '.jpg' for name in FLOORS], 11.5, 9 / 16, 2, 16.5, 2.5, 34, False, 1.5)


def drawings(folder, names=None, wide=7.0, ratio=297 / 420, per_row=3, near=12.6, hold=1.3, far=37, first_above=False, travel=1.5):
    """The pages of drawings/office.pdf as boards behind the office. folder: the pages as page-1.png, ..."""
    names = names or sorted(n for n in os.listdir(folder) if n.startswith('page-') and n.endswith('.png'))
    yield from house(L.ITEMS)
    yield from boards(folder, names, wide, ratio, per_row, near, hold, far, first_above, travel)


def boards(folder, names, wide, ratio, per_row, near, hold, far, first_above, travel):
    """Pictures side by side behind the office. The camera goes from one to the next."""
    high, gap, back, low = wide * ratio, 0.4, 4.0, 3.4
    hung, rows = [], math.ceil(len(names) / per_row)
    for i, name in enumerate(names):
        image = bpy.data.images.load(os.path.join(folder, name))
        image.name = f'Screen page {i + 1}'                   # with this name clear() takes care of it
        image.pack()
        mat = page_material(image)
        w, h = wide / 2, high / 2
        me = bpy.data.meshes.new(image.name)
        me.from_pydata([(-w, 0, -h), (w, 0, -h), (w, 0, h), (-w, 0, h)], [], [(0, 1, 2, 3)])
        uv = me.uv_layers.new()
        for k, q in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
            uv.data[k].uv = q
        me.materials.append(mat)
        row, column = divmod(i, per_row)
        in_row = min(per_row, len(names) - row * per_row)
        at = (CENTER[0] + (column - (in_row - 1) / 2) * (wide + gap), back, low + high / 2 + (rows - 1 - row) * (high + gap))
        hung.append((image.name, me, at))
        yield 0.05
    middle = (CENTER[0], back, low + (rows * (high + gap) - gap) / 2)
    overview = (CENTER[0], back - far, middle[2] + 9), (CENTER[0], back, middle[2] - 2.6 + (far - 37) * 0.2)
    if first_above:
        yield from V.move(*L.WHOLE, 1.8)
        yield 2.0
    yield from V.move(*overview, 1.8)
    for name, me, at in hung:
        ob = bpy.data.objects.new(name, me)
        B.collection('Drawings').objects.link(ob)
        for k in V.clock(0.4):
            ob.location = at[0], at[1], at[2] + 0.8 * (1 - k) ** 2
            yield V.FRAME
    yield 0.4
    for name, me, at in hung:
        yield from V.move((at[0], at[1] - near, at[2]), at, travel)
        yield hold
    yield from V.move(*overview, 1.8)


def side_by_side(sheet, dx, room='three', group='desk 10', columns=4, steps=16):
    """The room on the left, its page of the PDF on the right, both looked at from above, in the same scale. A group
    of furniture starts dx cm to the right of its place (to the left with a minus) and slides into it in both. sheet: one picture with all pages of drawings.film(), row by row."""
    yield from house([i for i in L.ITEMS if not (i.room == room and i.group == group)])
    ends = [(ob, ob.location.x) for ob in (L.put(i) for i in L.ITEMS if i.room == room and i.group == group)]
    x0, x1, y0, y1 = P.rooms['Office for three']
    wide, high = 420 / 50, 297 / 50                             # A3 at 1:20, so 1 mm on paper is 2 cm here
    eye, target = L.above((P.out_e + 232) / 100, -(y0 + y1) / 200 - 0.1, 19.5, 0, 85)
    image = bpy.data.images.load(sheet)
    image.name = 'Screen film'                                # with this name clear() takes care of it
    image.pack()
    mat = page_material(image)
    me = bpy.data.meshes.new('Page')
    w, h = wide / 2, high / 2
    me.from_pydata([(-w, -h, 0), (w, -h, 0), (w, h, 0), (-w, h, 0)], [], [(0, 1, 2, 3)])
    me.materials.append(mat)
    uv = me.uv_layers.new()

    def page(n):
        row, column = divmod(n, columns)
        for k, (a, b) in enumerate(((0, 1), (1, 1), (1, 0), (0, 0))):
            uv.data[k].uv = (column + a) / columns, 1 - (row + b) / (steps // columns)
        me.update()

    def at(k):                                                # 0: before, 1: after
        for ob, end in ends:
            ob.location.x = end + dx / 100 * (1 - k)
        page(round(k * (steps - 1)))
    at(0)
    board = bpy.data.objects.new('Page', me)
    B.collection('Drawings').objects.link(board)
    board.location = P.out_e / 100 + 0.45 + w, target[1], 2.0
    board.rotation_euler.x = math.radians(5)                  # square to the view
    yield 0.2
    yield from V.move(eye, target, 2.0)
    yield 2.0
    for k in V.clock(4.0):
        at(k * k * (3 - 2 * k))
        yield V.FRAME


def page_material(image):
    """Shows a picture as it is, without light and shadow."""
    mat = bpy.data.materials.new(image.name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    tex, light, out = (nodes.new('ShaderNode' + n) for n in ('TexImage', 'Emission', 'OutputMaterial'))
    tex.image = image
    links.new(tex.outputs['Color'], light.inputs['Color'])
    links.new(light.outputs['Emission'], out.inputs['Surface'])
    return mat


def glass_wall():
    """The frame grows, the panes come one after another, then the door hangs in and slides."""
    for ob in B.glass_wall():
        ground = ob.location.z
        if ob.name == 'Glass wall, frame':
            for k in V.clock(0.8):
                ob.scale.z = max(0.01, 1 - (1 - k) ** 2)
                yield V.FRAME
        else:
            for k in V.clock(0.3):
                ob.location.z = ground + 0.6 * (1 - k) ** 2
                yield V.FRAME
        yield 0.1
    way = (ob['open'], ob['closed'], ob['closed'] + (ob['open'] - ob['closed']) / S.GLASS_DOOR_OPEN, ob['open'])
    for a, b in zip(way, way[1:]):                        # shut, wide open, and back a little
        for k in V.clock(1.2):
            ob.location.y = a + (b - a) * k * k * (3 - 2 * k)
            yield V.FRAME
        yield 0.3


def walk():
    """Through the model at eye level, on the way of walk.py. No ceiling and no park here, only the film has them."""
    from . import walk as W
    yield from house(L.ITEMS)
    leaf = bpy.data.objects['Sliding door']
    W.slide(leaf, 0)
    yield from V.move(*W.eye_target(0), 2.5, lens=36)
    yield 0.4
    for k in V.clock(S.WALK_SECONDS):
        now = k * S.WALK_SECONDS
        W.slide(leaf, now)
        V.put(*W.eye_target(now))
        yield V.FRAME
    yield 1.0
    yield from V.move(*L.WHOLE, 2.5, lens=L.LENS)


def film(folder, start=0, columns=8, rows=15):
    """Plays the calculated walk on a big screen behind the office. folder: sheet-1.jpg, ... with all pictures of the
    film side by side, row by row, and film.txt with their number. The clock says which one is seen.
    start: the second of the film where it begins."""
    count = int(open(os.path.join(folder, 'film.txt')).read())
    yield from house(L.ITEMS)
    wide = 8.0
    w, h, at = wide / 2, wide * 9 / 32, Vector((CENTER[0], 4.0, 6.5))
    corners = [(-w, 0, -h), (w, 0, -h), (w, 0, h), (-w, 0, h)]
    me = bpy.data.meshes.new('Film')
    me.from_pydata(corners, [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for i in range(math.ceil(count / (columns * rows))):
        image = bpy.data.images.load(os.path.join(folder, f'sheet-{i + 1}.jpg'))
        image.name = f'Screen film {i + 1}'                   # with this name clear() takes care of it
        image.pack()
        me.materials.append(page_material(image))
        # a tiny piece behind the screen, so the window has every sheet ready before the film starts
        dot = bpy.data.meshes.new('Film, ready')
        dot.from_pydata([(x / 500, 0.05, z / 500) for x, _, z in corners], [], [(0, 1, 2, 3)])
        dot.materials.append(me.materials[i])
        ob = bpy.data.objects.new('Film, ready', dot)
        ob.location = at
        B.collection('Drawings').objects.link(ob)
        yield 0.1
    edge = 0.0008                                             # stays off the neighbour pictures

    def show(n):
        sheet, n = divmod(n, columns * rows)
        row, column = divmod(n, columns)
        for q, (a, b) in enumerate(((edge, 1 - edge), (1 - edge, 1 - edge), (1 - edge, edge), (edge, edge))):
            uv.data[q].uv = (column + a) / columns, 1 - (row + b) / rows
        me.polygons[0].material_index = sheet
        me.update()
    shown = int(start / S.WALK_SECONDS * count)
    show(shown)
    screen = bpy.data.objects.new('Film', me)
    screen.location = at
    B.collection('Drawings').objects.link(screen)
    yield 0.4
    yield from V.move((at.x, at.y - 10.9, at.z), at, 2.0)
    behind = [c for c in bpy.data.collections if c.name != 'Drawings']
    for c in behind:                                          # nobody sees the office now, and the film runs smoother
        c.hide_viewport = True
    yield 1.5
    for k in V.clock(S.WALK_SECONDS - start):
        n = min(count - 1, int((start + k * (S.WALK_SECONDS - start)) / S.WALK_SECONDS * count))
        if n != shown:
            show(n)
            shown = n
        yield V.FRAME
    yield 0.5
    for c in behind:
        c.hide_viewport = False
