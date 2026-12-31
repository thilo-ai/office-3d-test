"""Every piece of furniture, modelled in centimetres. The outer sizes come from sizes.py.

Each function returns a Shape that stands on the floor around the zero point. Its front looks to -y.
Pieces that hang on a wall have the wall at the back.
"""
import math
import random
import bpy
from mathutils import Vector
from . import sizes as S
from .shapes import PI, Shape, fillet, move, round_square, rounded_rect, smooth_path, turn


# ============================================================ desk with equipment
def monitor(s, picture):
    """27 inch, stands on the zero point, looks to -y."""
    w, h = S.MONITOR
    pw, ph = S.MONITOR_PICTURE
    z0, front = 7, -6
    s.prism(rounded_rect(22, 18, 2.5), 0, 0.7, 'black smooth', 0.2)
    s.prism(rounded_rect(6, 2.4, 0.8, cy=3), 0.5, 27, 'black smooth', 0.1)
    s.box(-4, 4, -2, 4, 21, 29, 'black plastic', 0.6)
    s.prism(rounded_rect(w, h, 0.7, 4, 0, z0 + h / 2), front, front + 1.1, 'black smooth', 0.15, plane='xz')
    s.prism(rounded_rect(w * 0.74, h * 0.72, 4, 6, 0, z0 + h * 0.48), front + 0.9, front + 4.2, 'black plastic', 1.6, 4, 'xz')
    for i in range(9):                                   # air slots at the back
        s.box(-8 + i * 2 - 0.35, -8 + i * 2 + 0.35, front + 4.1, front + 4.25, z0 + 25, z0 + 28, 'dark inside', 0)
    b = z0 + h - ph - 0.75
    y = front - 0.02
    s.quad((-pw / 2, y, b), (pw / 2, y, b), (pw / 2, y, b + ph), (-pw / 2, y, b + ph), picture)
    s.box(w / 2 - 4, w / 2 - 3.2, front - 0.04, front + 0.1, z0 + 0.8, z0 + 0.95, 'led white', 0)


def laptop(s):
    """15 inch, open. The zero point is the middle of the hinge, on the desk."""
    w, d, t = S.LAPTOP
    base = 1.35
    s.prism(rounded_rect(w, d, 1.2, 6, 0, -d / 2), 0.15, base, 'aluminium', 0.3, 3)
    for x in (-w / 2 + 3, w / 2 - 3):
        for y in (-2.5, -d + 2.5):
            s.cyl(0.7, 0, 0.3, 'rubber', x, y, 16)
    p, k = 1.92, 1.66                                    # distance and size of the keys
    x0, y0 = -7.25 * p, -3.2
    s.box(x0 - 0.35, -x0 + 0.35, y0 - 5.75 * p, y0 + 0.35, base - 0.2, base + 0.02, 'black plastic', 0)
    rows = ([1] * 14, [1] * 13 + [1.5], [1.5] + [1] * 13, [1.75] + [1] * 11 + [1.75], [2.25] + [1] * 10 + [2.25],
            [1, 1, 1, 1.25, 5.25, 1.25, 1, 1, 1, 1])
    y = y0
    for r, row in enumerate(rows):
        deep = p * (0.62 if r == 0 else 1)
        x, stretch = x0, 14.5 / sum(row)
        for q in row:
            wide = q * p * stretch
            s.box(x + 0.13, x + wide - 0.13, y - deep + 0.13, y - 0.13, base, base + 0.13, 'key', 0.06, 1)
            x += wide
        y -= deep
    s.box(-6.2, 6.2, -d + 0.9, -d + 8.6, base - 0.1, base + 0.015, 'touchpad', 0)
    for x in (-1, 1):                                    # loudspeakers beside the keys
        for i in range(22):
            s.box(x * 15.6 - 0.5, x * 15.6 + 0.5, -4 - i * 0.45, -3.85 - i * 0.45, base - 0.1, base + 0.01, 'dark inside', 0)
    s.rod((-w / 2 + 3, 0.1, base), (w / 2 - 3, 0.1, base), 0.45, 'black plastic')
    with s.at(move(0, 0.1, base), turn(-20, 'X')):
        h = d - 0.6
        s.prism(rounded_rect(w, h, 1.2, 6, 0, h / 2 + 0.3), 0, 0.55, 'aluminium', 0.15, 2, 'xz')
        s.prism(rounded_rect(w - 0.5, h - 0.5, 1.0, 6, 0, h / 2 + 0.3), -0.04, 0.1, 'black smooth', 0, plane='xz')
        pw, ph = 33.2, 20.75
        b = 0.3 + (h - ph) / 2 + 0.3
        s.quad((-pw / 2, -0.06, b), (pw / 2, -0.06, b), (pw / 2, -0.06, b + ph), (-pw / 2, -0.06, b + ph), 'screen laptop')


def desk(width):
    s = Shape(f'Desk {width}')
    H, T = S.DESK_HEIGHT, S.DESK_TOP
    full = S.DESK_TOP_DEPTH + S.DESK_EXTENSION
    f, b = -full / 2, full / 2
    seam = f + S.DESK_TOP_DEPTH
    w, u = width / 2, H - T
    s.box(-w, w, f, seam - 0.06, u, H, 'white top', 0.18, 3)
    s.box(-w, w, seam + 0.06, b, u, H, 'white top', 0.18, 3)
    # frame: feet, columns in three parts, beams
    lx = w - 15
    for x in (-lx, lx):
        with s.at(move(x)):
            s.prism(rounded_rect(7.5, 70, 1.6), 1.0, 3.8, 'white metal', 0.6, 3)
            for y in (-31, 31):
                s.cyl(2.2, 0, 1.2, 'rubber', 0, y, 24)
            s.prism(rounded_rect(5.6, 8.6, 0.9), 3.6, 34, 'white metal', 0.15)
            s.prism(rounded_rect(4.9, 7.8, 0.8), 34, 51, 'white metal', 0.1)
            s.prism(rounded_rect(4.2, 7.0, 0.7), 51, u - 3, 'white metal', 0.1)
            s.box(-4.6, 4.6, -5.5, 5.5, u - 9.5, u - 3, 'white metal', 0.8, 3)          # motor
            s.box(-2.2, 2.2, -29, 32, u - 3, u, 'white metal', 0.25)
            for y in (-26, -14, 14, 29):
                s.cyl(0.55, u - 3.25, u - 2.9, 'steel', 0, y, 12, 0.08)
    for y in (-4.2, 4.2):
        s.box(-lx, lx, y - 1.6, y + 1.6, u - 5.6, u - 2.4, 'white metal', 0.3)
    s.box(-13, 13, -15, -7.5, u - 3.2, u - 0.02, 'white plastic', 0.5)                  # control box
    # cable tray under the back edge
    a = width / 2 - 28
    s.prism([(16, u - 1), (16, u - 9), (29, u - 9), (29, u - 1), (28.7, u - 1), (28.7, u - 8.7), (16.3, u - 8.7), (16.3, u - 1)],
            -a, a, 'white metal', 0.05, 1, 'yz')
    s.box(-20, 20, 19.5, 25.5, u - 8.6, u - 4.6, 'black plastic', 0.4)                  # power strip
    # hand switch under the front edge
    hx = w - 27
    s.prism(rounded_rect(12, 6, 1.2, cx=hx, cy=f + 3.4), u - 2.1, u - 0.02, 'black smooth', 0.35, 3)
    y = f + 0.38
    s.quad((hx - 4.8, y, u - 1.75), (hx - 1.8, y, u - 1.75), (hx - 1.8, y, u - 0.35), (hx - 4.8, y, u - 0.35), 'screen desk')
    for i in range(4):
        s.box(hx - 0.8 + i * 1.5, hx + 0.2 + i * 1.5, y - 0.08, y + 0.1, u - 1.45, u - 0.65, 'grey plastic', 0.05, 1)
    # riser
    rw, rd, rh = S.RISER
    ry = b - 3.6 - rd / 2
    s.box(-rw / 2, rw / 2, ry - rd / 2, ry + rd / 2, H + rh - 1.8, H + rh, 'white top', 0.3, 3)
    for x in (-rw / 2 + 0.9, 0, rw / 2 - 0.9):
        s.box(x - 0.9, x + 0.9, ry - rd / 2 + 0.6, ry + rd / 2 - 0.3, H, H + rh - 1.75, 'white top', 0.15)
    s.box(-rw / 2 + 1.7, rw / 2 - 1.7, ry + rd / 2 - 2.2, ry + rd / 2 - 0.8, H + 3.5, H + rh - 1.75, 'white top', 0.1)
    # two monitors turned to the person: this way 2 x 61 cm fit on 120 cm
    top = H + rh
    for k, pic in ((-1, 'screen code'), (1, 'screen plan')):
        with s.at(move(k * 31.4, ry + 1.5, top), turn(-k * 14)):
            monitor(s, pic)
        s.tube(smooth_path([(k * 31, ry + 5, top + 14), (k * 29, ry + 9, top + 6), (k * 20, b - 1.8, top - 1),
                            (k * 5, b - 1.9, H + 4), (k * 0.5, b - 1.9, H + 0.2)]), 0.3, 'black plastic', 8)
    s.cyl(1.7, H - 0.1, H + 0.3, 'grey plastic', 0, b - 1.9, 28)                        # cable outlet
    s.tube(smooth_path([(-a + 4, 24, u - 6), (-a - 3, 21, u - 13), (-lx + 4.3, 8, 40), (-lx + 4.2, 7, 12),
                        (-lx + 5, 14, 1.2), (-lx + 6, 24, 0.5), (-lx + 6, 36, 0.4)]), 0.38, 'white plastic', 8)
    with s.at(move(0, -9.5, H)):
        laptop(s)
    return s


# ============================================================ office chair
def office_chair():
    s = Shape('Office chair')
    W, D, H = S.OFFICE_CHAIR
    # star base with five double wheels
    s.lathe([(0, 7.6), (3.4, 7.6), (4.2, 8.6), (4.2, 12.6), (3.5, 14), (0, 14)], 'black plastic', 40)
    for i in range(5):
        with s.at(turn(-90 + i * 72)):
            s.tube(smooth_path([(2.5, 0, 11.2), (12, 0, 11.0), (22, 0, 9.6), (29.6, 0, 8.2)], 6),
                   [2.7 - 1.1 * k / 18 for k in range(19)], 'black plastic', 16, flat=0.72, up=(0, 0, 1))
            s.tube([(6, 0, 12.7), (16, 0, 12.2), (26, 0, 10.5)], 0.5, 'black smooth', 8)
            s.rod((28.6, 0, 4.6), (28.6, 0, 8.6), 0.75, 'steel z')
            with s.at(move(28.6, 0, 0), turn((25, -40, 70, 10, -65)[i])):
                for y in (-1.75, 1.75):
                    s.rod((-1.3, y - 1.0, 2.75), (-1.3, y + 1.0, 2.75), 2.75, 'black plastic', edge=0.5, seg=32)
                    s.rod((-1.3, y * 1.35 - 0.45, 2.75), (-1.3, y * 1.35 + 0.45, 2.75), 1.5, 'grey plastic', edge=0.2)
                s.box(-2.9, 1.0, -0.72, 0.72, 2.4, 5.6, 'black plastic', 0.6, 3)
    # gas spring
    s.cyl(2.75, 13.5, 27, 'black plastic', edge=0.4)
    s.cyl(2.2, 26.5, 33, 'black smooth', edge=0.2)
    s.cyl(1.4, 32, 39, 'chrome')
    # mechanism with levers
    s.box(-8, 8, -9, 13, 37.4, 42, 'black plastic', 1.4, 4)
    s.box(-11, 11, -13, 9, 41, 42.6, 'black metal', 0.3)
    for x, y in ((1, -3), (-1, 3)):
        s.rod((x * 7, y, 39.8), (x * 24, y, 39.2), 0.55, 'black smooth')
        s.box(min(x * 23, x * 29), max(x * 23, x * 29), y - 1.3, y + 1.3, 38.8, 39.7, 'black plastic', 0.4, 3)
    s.rod((0, -9, 39.6), (0, -14, 39.6), 1.9, 'black plastic', edge=0.5)
    # seat with a round front edge
    drop = lambda y: 4.2 * max(0, (-y - 11) / 13.5) ** 2.2
    s.cushion(47, 45, 3.6, 'black plastic', lambda x, y, z: (x, y - 2.5, 43.6 + z - drop(y) * 0.9), (20, 20), 9)
    s.cushion(51, 49, 7.6, 'black fabric', lambda x, y, z: (x, y - 2.5, 45.6 + z - drop(y) + 1.2 * (x / 25) ** 2), (30, 30), 6,
              0.3, crown=-0.7, piping=(0.28, 'black smooth'))
    # back: a grey mesh in a black frame
    lean = lambda q: 24.0 - 4.6 * math.exp(-((q + 0.55) / 0.38) ** 2) + 7.0 * ((q + 1) / 2) ** 1.6

    def back(u, q, out=0.0):
        u, q = round_square(u, q, 0.24)
        x = 23.2 * (1 - 0.13 * ((q + 1) / 2) ** 1.5) * u
        z = 79.5 + 27 * q
        return Vector((x, lean(q) - 5.0 * u * u + out, z))
    nu, nv, inset = 62, 74, 0.21
    verts, faces = [], []
    for i in range(nu):
        for j in range(nv):
            c = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            k = [(i + inset, j + inset), (i + 1 - inset, j + inset), (i + 1 - inset, j + 1 - inset), (i + inset, j + 1 - inset)]
            n = len(verts)
            verts += [back(2 * a / nu - 1, 2 * b / nv - 1) for a, b in c + k]
            faces += [(n + a, n + (a + 1) % 4, n + (a + 1) % 4 + 4, n + a + 4) for a in range(4)]
    s.add(verts, faces, 'mesh grey')
    m = 26
    border = [(-1 + 2 * i / m, -1) for i in range(m)] + [(1, -1 + 2 * i / m) for i in range(m)] + \
             [(1 - 2 * i / m, 1) for i in range(m)] + [(-1, 1 - 2 * i / m) for i in range(m)]
    s.tube([back(u, q, 0.3) for u, q in border], 1.45, 'black plastic', 14, closed=True, flat=0.85)
    # the carrier behind it
    s.tube(smooth_path([(0, 8, 40), (0, 20, 40.4), (0, 30, 45), (0, 32.6, 56), (0, 32.1, 66)], 7), 3.0, 'black plastic', 18, flat=0.55, up=(0, 1, 0.3))
    for k in (-1, 1):
        s.tube(smooth_path([(0, 32.1, 63), (k * 9, 32.5, 70), (k * 17, 30.1, 78), tuple(back(k * 0.985, 0.22, 1.2))], 7), 1.7, 'black plastic', 12, flat=0.7)
    s.tube(smooth_path([(0, 32.3, 62), (0, 33.5, 80), (0, 34.1, 96), (0, 33.6, 107), (0, 32.6, 117)], 7), 1.9, 'black plastic', 14, flat=0.55, up=(0, 1, 0))
    s.cushion(31, 11, 2.4, 'black plastic', lambda x, y, z: (x, lean(-0.52) + 1.9 - 5.0 * (x / 23) ** 2 - z, 65.5 + y), (20, 12), 5)
    # head rest
    s.cushion(30, 15.5, 5.0, 'black fabric', lambda x, y, z: (x, 28.6 - 4.6 * (x / 15) ** 2 - z + 0.012 * y * y, 120 + y), (24, 18), 4, 0.35,
              piping=(0.25, 'black smooth'))
    s.cushion(26, 12, 2.6, 'black plastic', lambda x, y, z: (x, 30.6 - 4.4 * (x / 15) ** 2 - z, 119.5 + y), (18, 12), 5)
    # arm rests
    for k in (-1, 1):
        s.tube(fillet([(k * 9, 1, 41.8), (k * 29.4, 1, 42.4), (k * 29.4, 1, 58)], 6), 2.7, 'black plastic', 16, flat=0.5)
        s.prism(rounded_rect(2.6, 6.2, 1.1, cx=k * 29.4, cy=1), 52, 66, 'black smooth', 0.2)
        s.box(k * 29.4 - 2.2, k * 29.4 + 2.2, -6, 8, 65.4, 67, 'black plastic', 0.5)
        s.cushion(8.6, 26, 3.4, 'black plastic', lambda x, y, z: (k * 28.7 + x, y - 1, 68.4 + z - 0.002 * y * y), (14, 22), 5, 0.4)
    return s.fit(W, D, H)


# ============================================================ meeting room
def meeting_table():
    s = Shape('Meeting table')
    W, D, H = S.MEETING_TABLE
    w, d, t = W / 2, D / 2, 3.6
    s.box(-w, -0.06, -d, d, H - t, H, 'oak x', 0.25, 3)
    s.box(0.06, w, -d, d, H - t, H, 'oak x', 0.25, 3)
    s.box(-w + 9, w - 9, -d + 9, d - 9, H - t - 6, H - t, 'cashmere', 0.3)
    for y in (-20, 20):                                  # rails of the extension
        s.box(-w + 14, w - 14, y - 1.5, y + 1.5, H - t - 7.4, H - t - 5.8, 'steel', 0.2)
    lx = w - 33
    for k in (-1, 1):
        s.prism(rounded_rect(24, 68, 5, 8, cx=k * lx), 0, 3.4, 'cashmere', 0.5, 3)
        s.prism(rounded_rect(13, 58, 5.5, 8, cx=k * lx), 3.2, H - t - 5.8, 'cashmere', 0.1)
        n = 15                                           # oak slats on the outer side
        for i in range(n):
            y = -21.7 + i * 43.4 / (n - 1)
            x = k * (lx + 6.4)
            s.box(min(x, x + k * 1.5), max(x, x + k * 1.5), y - 1.05, y + 1.05, 5, H - t - 7, 'oak z', 0.3, 2)
    s.box(-lx + 6, lx - 6, -3, 3, 20, 31, 'cashmere', 0.5, 3)
    return s


def sideboard():
    s = Shape('Sideboard')
    W, D, H = S.SIDEBOARD
    w, f, b = W / 2, -D / 2, D / 2
    s.box(-w + 4, w - 4, f + 5, b - 2, 0, 6.2, 'cashmere dark', 0.1)
    s.box(-w, w, f, b, H - 2.4, H, 'cashmere', 0.15, 3)
    for x0, x1 in ((-w, -w + 1.9), (w - 1.9, w)):
        s.box(x0, x1, f, b, 6, H - 2.4, 'cashmere', 0.12)
    s.box(-w + 1.8, w - 1.8, f + 2.2, b - 0.2, 6, H - 10, 'cashmere dark', 0.05)
    s.box(-w + 1.8, w - 1.8, f + 7.5, b - 0.2, H - 10.1, H - 2.3, 'cashmere', 0.05)        # light niche
    s.box(-w + 3, w - 3, f + 1.2, f + 2.4, H - 3.0, H - 2.35, 'aluminium', 0.05)
    s.box(-w + 3.2, w - 3.2, f + 1.35, f + 2.25, H - 3.15, H - 2.95, 'led warm', 0)
    n, x0 = 4, -w + 2.1
    step = (W - 4.2) / n
    for i in range(n):
        a, c = x0 + i * step + 0.15, x0 + (i + 1) * step - 0.15
        z0, z1 = 6.4, H - 10.3
        if i in (1, 2):
            s.box(a, c, f + 1.4, f + 2.1, z0, z1, 'oak shade', 0.05)
            m = 14
            p = (c - a) / m
            for j in range(m):
                s.box(a + j * p + 0.45, a + (j + 1) * p - 0.45, f, f + 1.5, z0, z1, 'oak z', 0.28, 3)
        else:
            s.box(a, c, f + 0.1, f + 2.0, z0, z1, 'cashmere', 0.15, 3)
    return s


def meeting_chair():
    s = Shape('Meeting chair')
    W, D, H = S.MEETING_CHAIR
    # the side line of seat and back; the pad is bent along it
    line = fillet([(0, -30, 46.4), (0, 15, 43.6), (0, 19, 45.2), (0, 31.5, 97.5)], 9, 14)
    line = [p.copy() for i, p in enumerate(line) if i == 0 or (p - line[i - 1]).length > 1e-4]
    run = [0]
    for a, b in zip(line, line[1:]):
        run.append(run[-1] + (b - a).length)
    L = run[-1]
    soft = 3.0

    def on(t):
        t = min(max(t, 0), L)
        i = next((k for k in range(1, len(run)) if run[k] >= t), len(run) - 1)
        q = (t - run[i - 1]) / (run[i] - run[i - 1])
        return line[i - 1].lerp(line[i], q)

    def bend(x, y, z):
        t = y + L / 2
        p = on(t)
        g = (on(t + soft) - on(t - soft)).normalized()
        taper = 1 - 0.10 * max(0, (t - 50) / (L - 50)) ** 2
        return (x * taper, p.y - g.z * z - 2.2 * max(0, (t - 46) / (L - 46)) * (x / 22) ** 2, p.z + g.y * z)
    seams = [0.02 + 0.16 * i for i in range(6)]

    def dent(u, v):
        return sum(1.0 * math.exp(-((v - q) / 0.011) ** 2) for q in seams) * (1 if abs(u) < 0.97 else 0)
    s.cushion(W, L, 6.2, 'brown fabric', bend, (24, 150), 6, 0.16, crown=0.5, dent=dent, under=0.8, radius=6, piping=(0.3, 'brown seam'))
    # one long chrome tube
    r = 1.25
    half = [(18.6, 15, 41.0), (18.6, -23, 42.2), (20.6, -29.6, r), (20.6, 21, r)]
    path = half + [(-x, y, z) for x, y, z in reversed(half)]
    s.tube(fillet(path, 6.5, 10), r, 'chrome', 20)
    s.rod((-18.6, 10, 41.1), (18.6, 10, 41.1), 0.95, 'chrome')
    s.rod((-18.6, -17, 41.9), (18.6, -17, 41.9), 0.95, 'chrome')
    for k in (-1, 1):
        for y in (-22, 13):
            s.box(k * 20.6 - 1.45, k * 20.6 + 1.45, y - 2.2, y + 2.2, 0, 1.5, 'rubber', 0.4)
    return s.fit(W, D, H)


def tv():
    """65 inch. It hangs, so its lowest point is at zero; the wall is at +depth / 2."""
    s = Shape('TV')
    W, D, H = S.TV
    pw, ph = S.TV_PICTURE
    f, b = -D / 2, D / 2
    s.prism(rounded_rect(W, H, 0.6, 4, 0, H / 2), f, f + 1.3, 'black smooth', 0.12, plane='xz')
    s.prism(rounded_rect(W * 0.8, H * 0.6, 4, 6, 0, H * 0.4), f + 1.2, f + 4.2, 'black plastic', 1.3, 4, 'xz')
    s.box(-30, 30, b - 1.4, b, H * 0.25, H * 0.65, 'black metal', 0.2)
    z = H - ph - 0.5
    s.quad((-pw / 2, f - 0.02, z), (pw / 2, f - 0.02, z), (pw / 2, f - 0.02, z + ph), (-pw / 2, f - 0.02, z + ph), 'screen tv')
    s.box(-3, 3, f + 0.1, f + 1.0, 0, 0.7, 'black smooth', 0.1)
    return s


# ============================================================ kitchen
def kitchen_units():
    """name: (left, right) in the coordinates of the kitchen."""
    x, out = -S.KITCHEN[0] / 2, {}
    for name, w in S.KITCHEN_UNITS:
        out[name] = (x, x + w)
        x += w
    return out


def kitchen():
    s = Shape('Kitchen')
    W, D, H = S.KITCHEN
    f, b, P, T = -D / 2, D / 2, S.KITCHEN_PLINTH, S.KITCHEN_TOP
    u, z1 = H - T, H - T - 4.2                           # underside of the worktop, upper edge of the fronts
    body, face = f + 4.0, f + 2.0
    units = kitchen_units()
    if abs(sum(w for _, w in S.KITCHEN_UNITS) - W) > 0.01:
        raise ValueError('the kitchen units do not add up to the kitchen')
    s.box(-W / 2 + 0.5, W / 2 - 0.5, f + 7, b - 3, 0, P, 'fango dark', 0.05)
    s0, s1 = units['sink']
    sx, sy, sw, sd = (s0 + s1) / 2, -1.0, 48, 37         # the bowl
    for name, (a, c) in units.items():
        s.box(a, c, body, b, P, 66 if name == 'sink' else z1 - 0.2, 'fango', 0.05)
        if name != 'sink':
            s.box(a, c, body + 3.5, b, z1 - 0.3, u, 'fango', 0)
    s.box(-W / 2, W / 2, body + 2.5, body + 3.6, z1 - 3, u, 'fango dark', 0)
    s.box(s0, s1, body, body + 2.6, 60, z1 - 0.2, 'fango', 0.05)
    s.prism([(body - 0.4, z1 - 0.2), (body + 2.6, z1 - 0.2), (body + 2.6, u), (body + 2.2, u), (body + 2.2, z1 + 0.2), (body - 0.4, z1 + 0.2)],
            -W / 2, W / 2, 'fango dark', 0.03, 1, 'yz')      # grip channel under the worktop

    def front(a, c, za, zb):
        s.box(a + 0.15, c - 0.15, face, body - 0.1, za, zb, 'tortora', 0.12, 3)
    front(*units['dishwasher'], P + 0.4, z1)
    front(s0, sx, P + 0.4, z1)
    front(sx, s1, P + 0.4, z1)
    h0, h1 = units['hob']
    middle = P + 0.4 + (z1 - P) * 0.5
    front(h0, h1, P + 0.4, middle - 0.15)
    front(h0, h1, middle + 0.15, z1)
    # built-in oven with a drawer below
    a, c = units['oven']
    front(a, c, P + 0.4, 21.6)
    oy = face + 0.2
    s.box(a + 0.2, c - 0.2, oy + 0.5, body, 21.9, z1 + 0.3, 'dark inside', 0)
    s.box(a + 0.2, c - 0.2, oy, body - 0.2, z1 - 10.2, z1 + 0.2, 'black glass', 0.12, 3)
    s.box(a + 0.2, c - 0.2, oy - 0.1, body - 0.2, 22.0, z1 - 10.6, 'black glass', 0.15, 3)
    mx = (a + c) / 2
    s.prism(rounded_rect(44, 27, 1.5, 6, mx, 42), oy - 0.12, oy, 'black smooth', 0, plane='xz')
    s.prism(rounded_rect(43, 26, 1.2, 6, mx, 42), oy - 0.14, oy, 'black glass', 0, plane='xz')
    s.rod((mx - 24, oy - 1.55, z1 - 14.2), (mx + 24, oy - 1.55, z1 - 14.2), 0.62, 'steel')
    for k in (-20, 20):
        s.rod((mx + k, oy, z1 - 14.2), (mx + k, oy - 1.6, z1 - 14.2), 0.45, 'steel')
    kz = z1 - 5
    for k in (-20, 20):
        s.rod((mx + k, oy + 0.1, kz), (mx + k, oy - 1.5, kz), 2.0, 'steel', edge=0.25, seg=36)
        s.box(mx + k - 0.12, mx + k + 0.12, oy - 1.56, oy - 1.4, kz + 0.5, kz + 1.8, 'dark inside', 0)
        for i in range(9):
            q = math.radians(-120 + i * 30)
            px, pz = mx + k + 2.7 * math.sin(q), kz + 2.7 * math.cos(q)
            s.box(px - 0.09, px + 0.09, oy - 0.02, oy + 0.1, pz - 0.09, pz + 0.09, 'print', 0)
    s.quad((mx - 5, oy - 0.02, kz - 1.8), (mx + 5, oy - 0.02, kz - 1.8), (mx + 5, oy - 0.02, kz + 1.95), (mx - 5, oy - 0.02, kz + 1.95), 'screen oven')
    # worktop with a hole for the sink
    x0, x1, y0, y1 = sx - sw / 2, sx + sw / 2, sy - sd / 2, sy + sd / 2
    w = W / 2
    s.cells([(-w, x0, f, b, u, H), (x1, w, f, b, u, H), (x0, x1, f, y0, u, H), (x0, x1, y1, b, u, H)], 'worktop', 0.18, 2)
    ring = lambda dw, r, z: [(x, y, z) for x, y in rounded_rect(sw + dw, sd + dw, r, 8, sx, sy)]
    steps = [(3.0, 3.4, H + 0.02), (3.0, 3.4, H + 0.14), (2.8, 3.3, H + 0.22), (-1.4, 3.6, H + 0.22), (-2.0, 3.6, H + 0.0),
             (-2.6, 4.2, H - 4), (-3.4, 5, H - 16), (-4.6, 5, H - 18.2), (-8, 5, H - 19.2), (-30, 3, H - 19.6)]
    s.loft([ring(*q) for q in steps], 'steel', cap=True)
    s.cyl(4.4, H - 19.65, H - 19.35, 'chrome', sx, sy, 36)
    s.cyl(3.3, H - 19.5, H - 19.3, 'dark inside', sx, sy, 32)
    for i in range(3):
        s.box(sx - 3.2, sx + 3.2, sy - 0.25 + (i - 1) * 1.7, sy + 0.25 + (i - 1) * 1.7, H - 19.4, H - 19.2, 'chrome', 0.05, 1)
    # glass-ceramic hob
    hx = (h0 + h1) / 2
    s.box(hx - 40, hx + 40, -27, 25, H, H + 0.5, 'black glass', 0.2, 3)
    z = H + 0.52
    for x, y, r in ((-25, 11, 9), (-25, -10, 10.5), (25, 11, 10.5), (25, -10, 9), (0, 3, 13.5)):
        for q in (r, r - 0.55):
            s.lathe([(q, z), (q - 0.16, z)], 'print', 64, hx + x, y)
        s.box(hx + x - 0.9, hx + x + 0.9, y - 0.07, y + 0.07, z - 0.01, z + 0.005, 'print', 0)
        s.box(hx + x - 0.07, hx + x + 0.07, y - 0.9, y + 0.9, z - 0.01, z + 0.005, 'print', 0)
    for i in range(9):
        x = hx - 12 + i * 3
        s.lathe([(0.75, z), (0.62, z)], 'print', 24, x, -23.6)
        s.box(x - 0.35, x + 0.35, -23.66, -23.54, z - 0.01, z + 0.005, 'print', 0)
        if i % 2:
            s.box(x - 0.06, x + 0.06, -23.95, -23.25, z - 0.01, z + 0.005, 'print', 0)
    return s


def tap():
    """Stands on the worktop; zero is the middle of its foot."""
    s = Shape('Tap')
    s.lathe([(0, 0), (2.7, 0), (2.7, 0.5), (2.5, 0.8), (2.2, 0.9), (2.2, 9.5), (2.0, 9.9), (0, 9.9)], 'chrome', 48)
    arc = [(0, -9 + 9 * math.cos(q), 27 + 9 * math.sin(q)) for q in [PI * i / 28 for i in range(29)]]
    s.tube([(0, 0, 9.5), (0, 0, 18)] + arc + [(0, -18, 23.5)], 1.15, 'chrome', 24)
    s.rod((0, -18, 24.5), (0, -18, 17.5), 1.5, 'chrome', seg=32)
    s.rod((0, -18, 17.6), (0, -18, 17.2), 1.15, 'dark inside', seg=24)
    s.rod((1.8, 0, 6.4), (4.6, 0, 6.4), 1.35, 'chrome', seg=32)
    s.rod((3.9, 0, 6.6), (6.4, 0, 14.6), 0.5, 'chrome', r1=0.4)
    return s


def hood():
    """The zero point is the floor below the middle; the wall is at +y."""
    s = Shape('Extractor hood')
    W, D, z = S.HOOD_WIDTH, 48, S.HOOD_BOTTOM
    b = S.KITCHEN[1] / 2
    f, y = b - D, b - D / 2
    ring = lambda w, d, r, h: [(px, py, h) for px, py in rounded_rect(w, d, r, 4, 0, b - d / 2)]
    s.loft([ring(W, D, 0.4, z + 0.3), ring(W, D, 0.4, z + 5.5)], 'steel')
    s.loft([ring(W, D, 0.4, z + 5.5), ring(30, 27, 0.4, z + 22)], 'steel')
    s.loft([ring(29, 26, 0.4, z + 21.5), ring(29, 26, 0.4, 222)], 'steel z')
    s.loft([ring(27.6, 25.3, 0.4, 221), ring(27.6, 25.3, 0.4, S.CEILING - 0.1)], 'steel z')
    s.cells([(-W / 2, W / 2, f, f + 3, z, z + 0.6), (-W / 2, W / 2, b - 5, b, z, z + 0.6),
             (-W / 2, -W / 2 + 4, f + 3, b - 5, z, z + 0.6), (W / 2 - 4, W / 2, f + 3, b - 5, z, z + 0.6)], 'steel', 0.12)
    for k in (-1, 1):                                    # grease filters
        a, c = sorted((k * 0.5, k * 40.8))
        s.box(a, c, f + 9, b - 5.2, z + 0.5, z + 1.2, 'aluminium', 0.1)
        for i in range(20):
            x = a + 1.6 + i * 1.94
            s.box(x, x + 0.8, f + 10.5, b - 6.7, z + 0.4, z + 0.6, 'dark inside', 0)
        s.cyl(3.0, z + 0.3, z + 1.3, 'chrome', k * 27, f + 6, 32)
        s.cyl(2.5, z + 0.2, z + 0.5, 'led white', k * 27, f + 6, 32)
    s.box(-W / 2 + 4, W / 2 - 4, f + 3, f + 9, z + 0.8, z + 1.3, 'steel', 0)
    for i in range(5):
        s.rod((-6 + i * 3, f + 0.1, z + 2.9), (-6 + i * 3, f - 0.25, z + 2.9), 0.75, 'chrome', seg=24)
    return s


def fridge():
    s = Shape('Fridge')
    W, D, H = S.FRIDGE
    w, f, b = W / 2, -D / 2, D / 2
    door = f + 3.4
    s.box(-w, w, door + 5.6, b, 3, H, 'fridge black', 0.4, 3)
    s.box(-w + 0.8, w - 0.8, door + 4.8, door + 5.8, 7, H - 1, 'dark inside', 0)
    s.box(-w + 1, w - 1, door + 4, door + 6, 1.2, 6.2, 'black plastic', 0.2)
    for i in range(26):
        s.box(-w + 6 + i * 3.06, -w + 8.2 + i * 3.06, door + 3.9, door + 4.1, 2.6, 4.8, 'dark inside', 0)
    for x in (-w + 7, w - 7):
        for y in (door + 9, b - 7):
            s.cyl(2.2, 0, 3.2, 'black plastic', x, y, 24)
    split = -7                                           # the freezer on the left is narrower
    for x0, x1 in ((-w, split - 0.25), (split + 0.25, w)):
        s.box(x0, x1, door, door + 5, 6.6, H - 0.4, 'fridge black', 0.7, 4)
        hx = x1 - 3.6 if x0 == -w else x0 + 3.6
        s.box(hx - 1.1, hx + 1.1, f, f + 1.5, 52, 142, 'steel z', 0.45, 3)
        for z in (56, 138):
            s.box(hx - 0.8, hx + 0.8, f + 1, door + 0.3, z - 1.4, z + 1.4, 'steel z', 0.2)
    for x in (-w + 5, w - 5):
        s.box(x - 4, x + 4, door + 1.2, door + 9, H - 0.5, H, 'black plastic', 0.2)
    px = (-w + split) / 2 - 2                            # small touch panel
    s.prism(rounded_rect(9, 17, 1, 5, px, 128), door - 0.12, door + 0.1, 'black glass', 0.05, plane='xz')
    for i in range(4):
        s.box(px - 0.9, px + 0.9, door - 0.15, door, 122 + i * 3.6, 122.2 + i * 3.6, 'led white', 0)
    return s


# ============================================================ bar
def bar_table():
    s = Shape('Bar table')
    W, D, H = S.BAR_TABLE
    w, d, t, q = W / 2, D / 2, 2.6, 2.0
    s.box(-w, w, -d, d, H - t, H, 'graphite', 0.22, 3)
    x, y = w - 4, d - 4
    for i in (-1, 1):
        for j in (-1, 1):
            s.box(i * x - q, i * x + q, j * y - q, j * y + q, 0.8, H - t, 'black metal', 0.3, 3)
            s.cyl(1.6, 0, 1, 'rubber', i * x, j * y, 20)
        s.box(-x + q, x - q, i * y - 1.5, i * y + 1.5, H - t - 4, H - t, 'black metal', 0.25)
        s.box(i * x - 1.5, i * x + 1.5, -y + q, y - q, H - t - 4, H - t, 'black metal', 0.25)
        s.box(i * x - 1.5, i * x + 1.5, -y + q, y - q, 21, 24, 'black metal', 0.25)
        s.box(-x + q, x - q, i * y - 1.5, i * y + 1.5, 21, 24, 'black metal', 0.25)
    return s


def bar_stool():
    s = Shape('Bar stool')
    W, D, H = S.BAR_STOOL
    seat = S.BAR_STOOL_SEAT
    at = lambda i, j, z: Vector((i * (24.0 - 8.5 * z / 62), j * (24.4 - 9.0 * z / 62), z))
    for i in (-1, 1):
        for j in (-1, 1):
            s.rod(at(i, j, 0.3), at(i, j, 61.5), 1.0, 'black metal', r1=1.35)
            s.cyl(1.35, 0, 1.0, 'rubber', *at(i, j, 0)[:2], 20)
    p = at(1, 1, 27)
    s.tube([(x, y, 27) for x, y in rounded_rect(2 * p.x, 2 * p.y, 4, 7)], 0.95, 'black metal', 14, closed=True)
    s.box(-16.5, 16.5, -15.5, 15.5, 59.8, 61.6, 'black metal', 0.4)
    s.cushion(45, 44, 9.5, 'vintage', lambda x, y, z: (x, y - 1.2, seat - 5.0 + z), (28, 28), 5, 0.32, crown=0.6, piping=(0.32, 'vintage seam'))
    R, half = 22.6, math.radians(104)
    L = 2 * half * R

    def wrap(x, y, z):
        a = x / R
        k = abs(a) / half
        low, high = 63.0, H - 0.2 - 13.5 * k ** 2.2
        zz = low + (high - low) * (y / 32 + 0.5)
        r = R - z + 1.8 * (zz - low) / 33                # opens a little to the top
        return (r * math.sin(a), 0.5 + r * math.cos(a), zz)

    def dent(u, v):
        return sum(0.9 * math.exp(-((u - (i - 4.5) / 5.4) / 0.012) ** 2) for i in range(10)) * (1 if abs(v) < 0.93 else 0)
    s.cushion(L, 32, 4.6, 'vintage', wrap, (150, 22), 6, 0.10, crown=0.5, under=0.8, dent=dent, seams='u', radius=6, piping=(0.32, 'vintage seam'))
    return s.fit(W, D, H)


# ============================================================ plants
def rubber_plant():
    """A rubber fig: three stems with big shiny leaves."""
    s, rnd = Shape('Rubber plant'), random.Random(7)
    s.lathe([(0, 0), (14.5, 0), (15.2, 0.6), (19.6, 34), (19.8, 35.6), (19.2, 36), (18.4, 35.6), (17.8, 31), (0, 31)], 'pot white', 64)
    s.surface(lambda u, v: (17.9 * u * math.cos(2 * PI * v), 17.9 * u * math.sin(2 * PI * v),
                            32 + 0.7 * math.sin(9 * u + 5 * v) * (1 - u)), 10, 40, 'soil')

    def leaf(length, wide, droop):
        def fn(u, v):
            q = (0.5 - u) * 2
            half = wide / 2 * (math.sin(PI * min(1, v * 0.97 + 0.03) ** 0.86) ** 0.72 if v < 1 else 0.0)
            if v > 0.93:
                half *= 1 - 0.55 * (v - 0.93) / 0.07
            y = q * half
            return (length * (v - 0.10 * droop * v * v), y, -length * 0.42 * droop * v * v + 0.30 * abs(y) + 0.35 * math.sin(v * 9 + q * 2) * abs(q))
        s.surface(fn, 10, 16, 'rubber leaf', 0.09, 'leaf back')
    for k, (ax, ay, tx, ty, top) in enumerate(((-4, 1, -9, 7, 152), (4, 3, 13, 5, 122), (1, -5, 2, -14, 98))):
        path = smooth_path([(ax, ay, 30), (ax * 1.4, ay * 1.3, 52), (tx * 0.55, ty * 0.6, (30 + top) / 2 + 6), (tx, ty, top)], 10)
        n = len(path)
        s.tube(path, [1.5 - 0.95 * i / (n - 1) for i in range(n)], 'bark', 14)
        count = (top - 44) // 4.3
        for i in range(int(count)):
            q = i / (count - 1)
            p = path[int((0.22 + 0.76 * q) * (n - 1))]
            az = i * 137.5 + k * 60 + rnd.uniform(-14, 14)
            up = 14 + 50 * q ** 1.5 + rnd.uniform(-7, 7)
            size = (30 - 10 * q ** 2) * rnd.uniform(0.9, 1.08)
            with s.at(move(*p), turn(az), turn(-up, 'Y')):
                s.tube([(0, 0, 0), (2, 0, 0.5), (4.4, 0, 0.35)], [0.42, 0.32, 0.3], 'stem', 8)
                with s.at(move(4.0, 0, 0.35), turn(rnd.uniform(-16, 16), 'X')):
                    leaf(size, size * rnd.uniform(0.50, 0.58), rnd.uniform(0.5, 1.15) * (1 - 0.5 * q))
        end, way = path[-1], (path[-1] - path[-2]).normalized()
        s.rod(end, end + way * 9, 0.6, 'young leaf', r1=0.08, seg=12, edge=0.02)
    return s.fit(*S.RUBBER_PLANT, limit=0.4)


def snake_plant():
    """Stiff upright leaves with dark bands and a yellow edge."""
    s, rnd = Shape('Snake plant'), random.Random(11)
    s.lathe([(0, 0), (12.4, 0), (13.4, 0.6), (14.6, 4), (15.7, 9), (16.4, 14), (16.8, 19), (17, 24), (17, 27), (16.8, 28.2), (16.1, 28.2), (15.6, 26), (15.2, 23.6), (0, 23.6)], 'pot dark', 64)
    s.surface(lambda u, v: (15.3 * u * math.cos(2 * PI * v), 15.3 * u * math.sin(2 * PI * v),
                            24.8 + 0.6 * math.sin(8 * u + 4 * v) * (1 - u)), 10, 40, 'soil')
    for i in range(19):
        r = 1.5 + 9.0 * math.sqrt(i / 19)
        az = i * 137.5 + rnd.uniform(-15, 15)
        L = (68 - 24 * (i / 19) ** 1.3) * rnd.uniform(0.92, 1.05)
        wide = rnd.uniform(5.6, 7.2)
        lean, twist, face = 3 + 13 * i / 19, rnd.uniform(-70, 70), rnd.uniform(-60, 60)

        def fn(u, v, L=L, wide=wide, lean=lean, twist=twist, face=face):
            q = (u - 0.5) * 2
            half = wide / 2 * (0.62 + 0.38 * math.sin(min(1, v * 1.9) * PI / 2)) * (1 - max(0, (v - 0.55) / 0.45) ** 2.1)
            a = math.radians(face + twist * v)
            x, y = q * half, 1.5 * (q * q - 0.4) * half / 3.2 + 0.25 * math.sin(v * 14) * q
            out = L * math.sin(math.radians(lean)) * v ** 1.5
            return (out + x * math.sin(a) + y * math.cos(a), x * math.cos(a) - y * math.sin(a), L * v * math.cos(math.radians(lean * v)))
        with s.at(turn(az), move(r, 0, 24.2)):
            s.surface(fn, 8, 34, 'snake leaf', 0.45)
    return s.fit(*S.SNAKE_PLANT, limit=0.4)


# ============================================================ list of all pieces
MODELS = {
    'desk 140': lambda: desk(140), 'desk 120': lambda: desk(120), 'office chair': office_chair,
    'meeting table': meeting_table, 'meeting chair': meeting_chair, 'sideboard': sideboard, 'tv': tv,
    'kitchen': kitchen, 'hood': hood, 'tap': tap, 'fridge': fridge, 'bar table': bar_table,
    'bar stool': bar_stool, 'rubber plant': rubber_plant, 'snake plant': snake_plant,
}


def mesh(name):
    """The mesh of a piece. Two chairs share one mesh, so it is made only once."""
    return bpy.data.meshes.get('Piece ' + name) or _make(name)


def _make(name):
    me = MODELS[name]().mesh()
    me.name = 'Piece ' + name
    return me


def tap_place():
    """Where the tap stands on the kitchen, in cm."""
    a, b = kitchen_units()['sink']
    return (a + b) / 2, 22.5, S.KITCHEN[2]


def hood_place():
    a, b = kitchen_units()['hob']
    return (a + b) / 2, 0, 0


# ============================================================ on the walls, already there
def radiator(long):
    """Aluminium sections side by side, like on the plan. The wall is at +y."""
    s = Shape('Radiator')
    deep, z0, z1 = S.RADIATOR
    f, n = -deep / 2, round(long / 8.3)
    p = long / n
    for z in (z0 + 4.5, z1 - 4.5):
        s.rod((-long / 2 + 0.6, -1, z), (long / 2 - 0.6, -1, z), 1.9, 'white metal', seg=20)
    for i in range(n):
        x = -long / 2 + (i + 0.5) * p
        w = p / 2 - 0.35
        s.box(x - w, x + w, f, f + 1.3, z0 + 1, z1 - 3.4, 'white metal', 0.55, 3)
        s.box(x - w, x + w, f + 0.5, -f - 2.4, z1 - 6.5, z1, 'white metal', 1.3, 4)              # round top
        s.box(x - 1.1, x + 1.1, f + 1, -f - 2.6, z0 + 1.5, z1 - 5, 'white metal', 0.3)
        s.box(x - w + 0.5, x + w - 0.5, -f - 3.4, -f - 2.4, z0 + 1, z1 - 5, 'white metal', 0.4)
    for k in (-1, 1):
        x = k * (long / 2 - 2.4)
        s.rod((x, 0, 0), (x, 0, z0 + 4), 0.8, 'white metal', seg=16)
        s.box(x - 1.3, x + 1.3, -1.3, -f, z1 - 14, z1 - 12.5, 'white metal', 0.2)                # holder on the wall
    x = long / 2 - 2.4
    s.rod((x, 0, 4.2), (x, f + 0.4, 4.2), 1.5, 'white plastic', seg=24)                          # valve
    return s


def air_conditioner(long):
    """The inside unit near the ceiling. The zero point is its lower edge, the wall is at +y."""
    s = Shape('Air conditioner')
    d, h, _ = S.AIR_CONDITIONER
    b, w = d / 2, long / 2
    side = [(q.x, q.y) for q in fillet([(b, 0.8, 0), (b, h, 0), (-b + 3.5, h, 0), (-b, h - 5, 0), (-b, 8.5, 0), (-b + 6, 0.8, 0)], 3.4, 8, True)]
    s.prism(side, -w, w, 'white plastic', 0.8, 3, plane='yz')
    a, c = (-b + 0.05, 8.0), (-b + 5.6, 1.2)                                                     # slot and flap for the air
    s.prism([(a[0] - 0.15, a[1] + 0.35), (c[0] - 0.15, c[1] - 0.05), (c[0] + 0.5, c[1] + 0.6), (a[0] + 0.5, a[1] + 0.9)],
            -w + 4, w - 4, 'dark inside', 0, plane='yz')
    s.prism([(a[0] - 0.75, a[1] - 0.1), (c[0] - 0.75, c[1] - 0.1), (c[0] - 0.2, c[1] + 0.25), (a[0] - 0.2, a[1] + 0.25)],
            -w + 4.4, w - 4.4, 'white plastic', 0.1, plane='yz')
    for i in range(16):                                                                          # air comes in at the top
        y = -b + 5 + i * 0.95
        s.box(-w + 4, w - 4, y, y + 0.45, h - 0.1, h + 0.05, 'dark inside', 0)
    s.box(w - 9, w - 7.6, -b - 0.06, -b + 0.2, 12, 12.35, 'led white', 0)
    return s


for _long in {r[3] for r in S.RADIATORS}:
    MODELS[f'radiator {_long}'] = lambda long=_long: radiator(long)
for _long in {r[3] for r in S.AIR_CONDITIONERS}:
    MODELS[f'air conditioner {_long}'] = lambda long=_long: air_conditioner(long)
