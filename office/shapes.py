"""Shapes for the furniture. A Shape collects parts in centimetres and becomes one mesh in metres.

x is the width, y the depth (the front of a piece looks to -y), z is up.
"""
import math
from contextlib import contextmanager
import bmesh
import bpy
from mathutils import Matrix, Vector
from . import materials

PI = math.pi


def move(x=0, y=0, z=0):
    return Matrix.Translation((x, y, z))


def turn(degrees, axis='Z'):
    return Matrix.Rotation(math.radians(degrees), 4, axis)


def rounded_rect(w, d, r, n=6, cx=0, cy=0):
    r = min(r, w / 2 - 1e-3, d / 2 - 1e-3)
    pts = []
    for k, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for i in range(n + 1):
            a = (k + i / n) * PI / 2
            pts.append((cx + sx * (w / 2 - r) + r * math.cos(a), cy + sy * (d / 2 - r) + r * math.sin(a)))
    return pts


def round_square(u, v, corner):
    """Pulls the corners of the square -1..1 in. corner 0 keeps it square, 0.5 makes a circle."""
    if corner <= 0 or (u == 0 and v == 0):
        return u, v
    n = -math.log(2) / math.log(math.sqrt(1 - corner))
    k = max(abs(u), abs(v)) / (abs(u) ** n + abs(v) ** n) ** (1 / n)
    return u * k, v * k


def fillet(points, r, n=8, closed=False):
    """A path with round corners."""
    p = [Vector(q) for q in points]
    out = []
    for i, c in enumerate(p):
        if not closed and i in (0, len(p) - 1):
            out.append(c)
            continue
        a, b = p[i - 1] - c, p[(i + 1) % len(p)] - c
        ang = a.angle(b)
        if ang > PI - 0.02:
            out.append(c)
            continue
        d = min(r / math.tan(ang / 2), a.length * 0.49, b.length * 0.49)
        s, e, w = c + a.normalized() * d, c + b.normalized() * d, math.sin(ang / 2)
        for k in range(n + 1):
            t = k / n
            q0, q1, q2 = (1 - t) ** 2, 2 * t * (1 - t) * w, t * t
            out.append((s * q0 + c * q1 + e * q2) / (q0 + q1 + q2))
    return out


def smooth_path(points, n=8, closed=False):
    """A soft curve through all points (Catmull-Rom)."""
    p = [Vector(q) for q in points]
    c = len(p)
    at = (lambda i: p[i % c]) if closed else (lambda i: p[max(0, min(c - 1, i))])
    out = []
    for i in range(c if closed else c - 1):
        a, b, d, e = at(i - 1), at(i), at(i + 1), at(i + 2)
        for k in range(n):
            t = k / n
            out.append(0.5 * (2 * b + (d - a) * t + (2 * a - 5 * b + 4 * d - e) * t * t
                              + (3 * b - a - 3 * d + e) * t ** 3))
    if not closed:
        out.append(p[-1])
    return out


class Shape:
    def __init__(self, name):
        self.name, self.v, self.f, self.m, self.uv, self.mats = name, [], [], [], [], []
        self.stack = [Matrix()]

    @contextmanager
    def at(self, *matrices):
        m = self.stack[-1].copy()
        for q in matrices:
            m = m @ q
        self.stack.append(m)
        yield self
        self.stack.pop()

    def add(self, verts, faces, mat, uvs=None):
        m, base = self.stack[-1], len(self.v)
        self.v += [m @ Vector(p) for p in verts]
        if mat not in self.mats:
            self.mats.append(mat)
        k, flip = self.mats.index(mat), m.determinant() < 0
        for i, f in enumerate(faces):
            f = [q + base for q in f]
            u = list(uvs[i]) if uvs else None
            if flip:
                f.reverse()
                if u:
                    u.reverse()
            self.f.append(f)
            self.m.append(k)
            self.uv.append(u)

    def take(self, bm, mat):
        bm.verts.index_update()
        self.add([v.co.copy() for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces], mat)
        bm.free()

    # ---- hard parts --------------------------------------------------------
    def box(self, x0, x1, y0, y1, z0, z1, mat, r=0.25, seg=2):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1)
        for v in bm.verts:
            v.co = ((x0 + x1) / 2 + v.co.x * (x1 - x0), (y0 + y1) / 2 + v.co.y * (y1 - y0),
                    (z0 + z1) / 2 + v.co.z * (z1 - z0))
        r = min(r, 0.45 * min(x1 - x0, y1 - y0, z1 - z0))
        if r > 0:
            bmesh.ops.bevel(bm, geom=bm.edges[:], offset=r, segments=seg, profile=0.5, affect='EDGES')
        self.take(bm, mat)

    def prism(self, points, h0, h1, mat, r=0.25, seg=2, plane='xy'):
        """A flat outline pulled from h0 to h1. plane: the plane in which the outline lies."""
        put = {'xy': lambda a, b, h: (a, b, h), 'xz': lambda a, b, h: (a, h, b),
               'yz': lambda a, b, h: (h, a, b)}[plane]
        bm = bmesh.new()
        low = [bm.verts.new(put(a, b, h0)) for a, b in points]
        high = [bm.verts.new(put(a, b, h1)) for a, b in points]
        n = len(points)
        rims = [bm.faces.new(low), bm.faces.new(high)]
        for i in range(n):
            bm.faces.new((low[i], low[(i + 1) % n], high[(i + 1) % n], high[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        if r > 0:
            edges = [e for f in rims for e in f.edges]
            bmesh.ops.bevel(bm, geom=edges, offset=min(r, 0.45 * abs(h1 - h0)), segments=seg, profile=0.5,
                            affect='EDGES')
        self.take(bm, mat)

    def cells(self, boxes, mat, r=0.2, seg=2):
        """Boxes joined to one body, with rounded outer edges. Good for a plate with a hole."""
        axes = [sorted({v for b in boxes for v in b[i:i + 2]}) for i in (0, 2, 4)]
        full = set()
        for i in range(len(axes[0]) - 1):
            for j in range(len(axes[1]) - 1):
                for k in range(len(axes[2]) - 1):
                    c = [(axes[n][q] + axes[n][q + 1]) / 2 for n, q in enumerate((i, j, k))]
                    if any(b[0] < c[0] < b[1] and b[2] < c[1] < b[3] and b[4] < c[2] < b[5] for b in boxes):
                        full.add((i, j, k))
        bm, seen = bmesh.new(), {}

        def vert(q):
            if q not in seen:
                seen[q] = bm.verts.new([axes[n][q[n]] for n in range(3)])
            return seen[q]
        for c in sorted(full):
            for n in range(3):
                for side in (0, 1):
                    d = list(c)
                    d[n] += 1 if side else -1
                    if tuple(d) in full:
                        continue
                    a, b = (n + 1) % 3, (n + 2) % 3
                    loop = []
                    for u, w in ((0, 0), (1, 0), (1, 1), (0, 1)):
                        q = list(c)
                        q[n] += side
                        q[a] += u
                        q[b] += w
                        loop.append(vert(tuple(q)))
                    bm.faces.new(loop if side else loop[::-1])
        if r > 0:
            sharp = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > 0.5]
            bmesh.ops.bevel(bm, geom=sharp, offset=r, segments=seg, profile=0.5, affect='EDGES')
        self.take(bm, mat)

    def lathe(self, profile, mat, seg=48, x=0, y=0):
        """Turns a profile of (radius, height), from bottom to top on the outside, around z."""
        verts, rows, faces = [], [], []
        for r, z in profile:
            if r < 1e-6:
                rows.append([len(verts)] * seg)
                verts.append((x, y, z))
            else:
                rows.append(list(range(len(verts), len(verts) + seg)))
                verts += [(x + r * math.cos(2 * PI * j / seg), y + r * math.sin(2 * PI * j / seg), z)
                          for j in range(seg)]
        for a, b in zip(rows, rows[1:]):
            for j in range(seg):
                f = [a[j], a[(j + 1) % seg], b[(j + 1) % seg], b[j]]
                f = [q for i, q in enumerate(f) if q not in f[:i]]
                if len(f) > 2:
                    faces.append(f)
        self.add(verts, faces, mat)

    def cyl(self, r, z0, z1, mat, x=0, y=0, seg=40, edge=0.15):
        e = min(edge, r * 0.4, abs(z1 - z0) * 0.4)
        self.lathe([(0, z0), (r - e, z0), (r - e * 0.3, z0 + e * 0.3), (r, z0 + e), (r, z1 - e),
                    (r - e * 0.3, z1 - e * 0.3), (r - e, z1), (0, z1)], mat, seg, x, y)

    def rod(self, p0, p1, r, mat, r1=None, seg=20, edge=0.1):
        """A round bar between two points."""
        a, b = Vector(p0), Vector(p1)
        q = (b - a).to_track_quat('Z', 'Y').to_matrix().to_4x4()
        h, r1 = (b - a).length, r if r1 is None else r1
        e = min(edge, r * 0.4, r1 * 0.4, h * 0.4)
        with self.at(Matrix.Translation(a) @ q):
            self.lathe([(0, 0), (r - e, 0), (r, e), (r1, h - e), (r1 - e, h), (0, h)], mat, seg)

    def tube(self, path, r, mat, seg=14, closed=False, flat=1.0, up=None):
        """A pipe along a path. flat < 1 makes it thinner in the direction of 'up'. r may be a list."""
        p = [Vector(q) for q in path]
        n = len(p)
        rs = r if isinstance(r, (list, tuple)) else [r] * n
        tan = []
        for i in range(n):
            a = p[i - 1] if (closed or i) else p[0]
            b = p[(i + 1) % n] if (closed or i < n - 1) else p[-1]
            tan.append((b - a).normalized())
        ref = Vector(up) if up else (Vector((0, 0, 1)) if abs(tan[0].z) < 0.9 else Vector((1, 0, 0)))
        verts, faces, nor = [], [], None
        for i in range(n):
            if up or nor is None:
                nor = ref - tan[i] * ref.dot(tan[i])
            else:
                nor = nor - tan[i] * nor.dot(tan[i])
            nor.normalize()
            side = tan[i].cross(nor)
            for j in range(seg):
                a = 2 * PI * j / seg
                verts.append(p[i] + (nor * math.cos(a) * flat + side * math.sin(a)) * rs[i])
        for i in range(n if closed else n - 1):
            for j in range(seg):
                k, l = (i + 1) % n, (j + 1) % seg
                faces.append((i * seg + j, i * seg + l, k * seg + l, k * seg + j))
        if not closed:
            faces.append(tuple(range(seg - 1, -1, -1)))
            faces.append(tuple((n - 1) * seg + j for j in range(seg)))
        self.add(verts, faces, mat)

    # ---- soft parts --------------------------------------------------------
    def surface(self, fn, nu, nv, mat, thick=0, back=None):
        """A sheet from fn(u, v) with u and v from 0 to 1. Its normal is du x dv."""
        idx = lambda i, j: i * (nv + 1) + j
        g = [Vector(fn(i / nu, j / nv)) for i in range(nu + 1) for j in range(nv + 1)]
        faces, uvs = [], []
        for i in range(nu):
            for j in range(nv):
                faces.append((idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)))
                uvs.append(((i / nu, j / nv), ((i + 1) / nu, j / nv), ((i + 1) / nu, (j + 1) / nv), (i / nu, (j + 1) / nv)))
        self.add(g, faces, mat, uvs)
        if not thick:
            return
        nor = []
        for i in range(nu + 1):
            for j in range(nv + 1):
                du = g[idx(min(i + 1, nu), j)] - g[idx(max(i - 1, 0), j)]
                dv = g[idx(i, min(j + 1, nv))] - g[idx(i, max(j - 1, 0))]
                nor.append(du.cross(dv).normalized())
        low = [p - q * thick for p, q in zip(g, nor)]
        self.add(low, [f[::-1] for f in faces], back or mat, [u[::-1] for u in uvs])
        rim = [idx(i, 0) for i in range(nu)] + [idx(nu, j) for j in range(nv)] + \
              [idx(i, nv) for i in range(nu, 0, -1)] + [idx(0, j) for j in range(nv, 0, -1)]
        c = len(rim)
        self.add([g[q] for q in rim] + [low[q] for q in rim],
                 [(i, i + c, (i + 1) % c + c, (i + 1) % c) for i in range(c)], back or mat)

    def loft(self, rings, mat, cap=False):
        """Joins outlines with the same number of points. Rings that go up are seen from outside."""
        n, verts, faces = len(rings[0]), [p for r in rings for p in r], []
        for k in range(len(rings) - 1):
            for i in range(n):
                j = (i + 1) % n
                faces.append((k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i))
        if cap:
            faces.append(tuple((len(rings) - 1) * n + i for i in range(n)))
        self.add(verts, faces, mat)

    def quad(self, a, b, c, d, mat):
        """A flat picture: a is its lower left corner, then lower right, upper right, upper left."""
        self.add([a, b, c, d], [(0, 1, 2, 3)], mat, [((0, 0), (1, 0), (1, 1), (0, 1))])

    def cushion(self, w, d, h, mat, fn=None, n=(22, 22), power=7, corner=0.28, crown=0.0, under=1.0,
                dent=None, piping=None, radius=5, seams='v'):
        """A soft pad around the zero point. fn bends it, dent(u, v) from 0 to 1 presses seams into it.
        With seams its lines stay straight: seams='v' for seams across, 'u' for seams along the depth."""
        nu, nv = n
        fn = fn or (lambda x, y, z: (x, y, z))
        us = [math.sin((2 * i / nu - 1) * PI / 2) for i in range(nu + 1)]
        vs = [math.sin((2 * j / nv - 1) * PI / 2) for j in range(nv + 1)]
        if dent:                                   # seams need an even grid in the middle
            us = [0.5 * a + 0.5 * (2 * i / nu - 1) for i, a in enumerate(us)]
            vs = [0.5 * a + 0.5 * (2 * j / nv - 1) for j, a in enumerate(vs)]

        def point(u, v, side):
            if dent:
                a, across, along = (v, w / 2, d / 2) if seams == 'v' else (u, d / 2, w / 2)
                over = max(0.0, abs(a) * along - (along - radius)) / radius
                k = 1 - radius / across * (1 - math.sqrt(max(0.0, 1 - over * over)))
                x, y = (u * k, v) if seams == 'v' else (u, v * k)
            else:
                x, y = round_square(u, v, corner)
            x, y = x * w / 2, y * d / 2
            t = math.sqrt(max(0.0, (1 - abs(u) ** power) * (1 - abs(v) ** power)))
            z = h / 2 * t * (side if side > 0 else side * under)
            if side > 0:
                z += crown * (1 - u * u) * (1 - v * v)
                if dent:
                    z -= dent(u, v) * t
            return Vector(fn(x, y, z))
        idx = lambda i, j: i * (nv + 1) + j
        top = [point(u, v, 1) for u in us for v in vs]
        low = [point(u, v, -1) for u in us for v in vs]
        base = len(top)
        rim = lambda i, j: i in (0, nu) or j in (0, nv)
        lo = lambda i, j: idx(i, j) if rim(i, j) else idx(i, j) + base
        faces = []
        for i in range(nu):
            for j in range(nv):
                faces.append((idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)))
                faces.append((lo(i, j), lo(i, j + 1), lo(i + 1, j + 1), lo(i + 1, j)))
        self.add(top + low, faces, mat)
        if piping:
            r, pm = piping
            path = [top[idx(i, 0)] for i in range(nu)] + [top[idx(nu, j)] for j in range(nv)] + \
                   [top[idx(i, nv)] for i in range(nu, 0, -1)] + [top[idx(0, j)] for j in range(nv, 0, -1)]
            self.tube(path, r, pm, seg=8, closed=True)

    # ---- finish ------------------------------------------------------------
    def size(self):
        lo = [min(p[i] for p in self.v) for i in range(3)]
        hi = [max(p[i] for p in self.v) for i in range(3)]
        return lo, hi

    def fit(self, width, depth, height, limit=0.08):
        """Small correction to the exact size from sizes.py, centred, standing on the floor."""
        lo, hi = self.size()
        k = [want / (hi[i] - lo[i]) for i, want in enumerate((width, depth, height))]
        if max(abs(q - 1) for q in k) > limit:
            raise ValueError(f'{self.name}: drawn {[round(hi[i] - lo[i], 1) for i in range(3)]}, '
                             f'wanted {(width, depth, height)}')
        c = [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]]
        self.v = [Vector(((p.x - c[0]) * k[0], (p.y - c[1]) * k[1], (p.z - c[2]) * k[2])) for p in self.v]
        return self

    def mesh(self, angle=38):
        me = bpy.data.meshes.new(self.name)
        me.from_pydata([p * 0.01 for p in self.v], [], self.f)
        for name in self.mats:
            me.materials.append(materials.get(name))
        me.polygons.foreach_set('material_index', self.m)
        me.polygons.foreach_set('use_smooth', [True] * len(self.f))
        flat = []
        for f, u in zip(self.f, self.uv):
            for q in (u or [(0, 0)] * len(f)):
                flat += q
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', flat)
        me.update()
        me.set_sharp_from_angle(angle=math.radians(angle))
        # big flat faces decide the shading, so rounded edges look clean and flat faces stay flat
        ob = bpy.data.objects.new('weigh', me)
        bpy.context.scene.collection.objects.link(ob)
        w = ob.modifiers.new('w', 'WEIGHTED_NORMAL')
        w.keep_sharp, w.weight = True, 60
        bpy.context.view_layer.update()
        done = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(me)
        done.name = self.name
        return done
