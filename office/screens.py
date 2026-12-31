"""Pictures for the displays, drawn by this code: our own source, our own plan. All text is English."""
import importlib
import inspect
import os
import tempfile
import blf
import bpy
import imbuf
import numpy as np
from . import plan as P, sizes as S

FONTS = bpy.utils.system_resource('DATAFILES', path='fonts')
INK, SOFT, PAPER = (0.13, 0.15, 0.18), (0.45, 0.48, 0.52), (0.965, 0.965, 0.955)
WARM, BLUE, GREEN = (0.73, 0.53, 0.33), (0.20, 0.42, 0.66), (0.30, 0.56, 0.42)


class Canvas:
    """x to the right and y DOWN from the upper left corner, in pixels."""

    def __init__(self, w, h, color):
        self.w, self.h, self.px, self.words = w, h, np.ones((h, w, 4), np.float32), []
        self.px[..., :3] = color

    def rect(self, x, y, w, h, color):
        x0, x1, y0, y1 = (int(round(q)) for q in (x, x + w, y, y + h))
        self.px[max(0, y0):max(0, y1), max(0, x0):max(0, x1), :3] = color

    def text(self, x, y, words, size, color=INK, mono=False):
        self.words.append((x, y, words, size, color, mono))

    def image(self, name):
        path = os.path.join(tempfile.mkdtemp(), 'picture.png')
        raw = bpy.data.images.new('Screen raw', self.w, self.h)
        raw.pixels.foreach_set(self.px[::-1].ravel())
        raw.filepath_raw, raw.file_format = path, 'PNG'
        raw.save()
        bpy.data.images.remove(raw)
        buf = imbuf.load(path)
        ids = {True: blf.load(os.path.join(FONTS, 'DejaVuSansMono.woff2')),
               False: blf.load(os.path.join(FONTS, 'Inter.woff2'))}
        for x, y, words, size, color, mono in self.words:
            f = ids[mono]
            blf.size(f, size)
            blf.color(f, *color, 1)
            blf.position(f, x, self.h - y, 0)
            with blf.bind_imbuf(f, buf):
                blf.draw_buffer(f, words)
        imbuf.write(buf, filepath=path)
        im = bpy.data.images.load(path)
        im.name = 'Screen ' + name
        im.pack()
        return im


def draw_plan(c, x, y, scale, wall=INK, floor=(0.90, 0.88, 0.84), names=0):
    """The real floor plan, from the same code that builds the walls."""
    at = lambda px, py: (x + (px - P.out_w) * scale, y + (py + S.LONG_WALL) * scale)
    x0, y0 = at(P.terr_e, -S.LONG_WALL)
    c.rect(x0, y0, (P.out_e - P.terr_e) * scale, (P.south + 2 * S.LONG_WALL) * scale, floor)
    for w in P.walls:
        a, b = at(w.x0, w.y0)
        c.rect(a, b, max(2, (w.x1 - w.x0) * scale), max(2, (w.y1 - w.y0) * scale), wall)
        for o in w.openings:
            a, b = at(o.a0, w.y0) if w.along_x else at(w.x0, o.a0)
            size = (o.a1 - o.a0) * scale
            t = ((w.y1 - w.y0) if w.along_x else (w.x1 - w.x0)) * scale
            glass = o.z0 > 0 or w is P.w_west
            c.rect(a, b, *((size, t + 1) if w.along_x else (t + 1, size)), (0.62, 0.76, 0.85) if glass else floor)
    if names:
        for n, (a0, a1, b0, b1) in P.rooms.items():
            if n in ('WC', 'Storage'):
                continue
            a, b = at((a0 + a1) / 2, (b0 + b1) / 2)
            c.text(a - len(n) * names * 0.27, b, n, names)
            area = f'{S.AREAS[n]} m²'
            c.text(a - len(area) * names * 0.22, b + names * 1.25, area, names * 0.8, SOFT)


FILES = ('plan', 'layout', 'furniture', 'build', 'materials', 'shapes')     # what the monitors show


def code(number=1):
    """An editor with one of our own files."""
    module = importlib.import_module('.' + FILES[number - 1], __package__)
    here = FILES[number - 1] + '.py'
    c = Canvas(1920, 1080, (0.095, 0.105, 0.125))
    c.rect(0, 0, 1920, 44, (0.14, 0.15, 0.18))
    c.rect(0, 0, 330, 1080, (0.12, 0.13, 0.155))
    c.rect(330, 0, 220, 44, (0.095, 0.105, 0.125))
    c.rect(330, 0, 220, 3, WARM)
    c.text(356, 30, here, 20, (0.88, 0.88, 0.86))
    c.text(580, 30, 'sizes.py', 20, (0.5, 0.53, 0.57))
    c.text(28, 32, 'OFFICE 3D', 17, (0.55, 0.58, 0.62))
    for i, n in enumerate(('build.py', 'catalogue.py', 'check.py', 'furniture.py', 'materials.py', 'plan.py',
                           'screens.py', 'shapes.py', 'show.py', 'sizes.py', 'view.py')):
        if n == here:
            c.rect(0, 70 + i * 36, 330, 36, (0.17, 0.19, 0.225))
        c.text(44, 95 + i * 36, n, 20, (0.74, 0.76, 0.78))
    source = inspect.getsource(module).split('\n')
    first = next(i for i, q in enumerate(source) if i > 40 and q.startswith(('# ----', 'def ')))
    for i, line in enumerate(source[first:first + 33]):
        y = 84 + i * 30
        c.text(348, y, f'{first + i + 1:4d}', 19, (0.34, 0.37, 0.41), True)
        body, _, note = line.partition('#')
        color = (0.80, 0.83, 0.86)
        if body.startswith(('def ', 'class ', 'for ', 'if ')):
            color = (0.80, 0.62, 0.85)
        elif ' = ' in body:
            name, _, rest = body.partition(' = ')
            c.text(430, y, name, 20, (0.56, 0.76, 0.93), True)
            c.text(430 + (len(name) + 1) * 12.04, y, '= ' + rest[:105], 20, (0.90, 0.80, 0.62), True)
            body = ''
        if body:
            c.text(430, y, body[:118], 20, color, True)
        if note:
            c.text(430 + len(line.partition('#')[0]) * 12.04, y, '#' + note[:90], 20, (0.45, 0.60, 0.48), True)
    c.rect(0, 1052, 1920, 28, (0.24, 0.33, 0.40))
    c.text(20, 1072, 'main     28 checks passed', 16, (0.92, 0.94, 0.95))
    return c


def plan():
    c = Canvas(1920, 1080, PAPER)
    c.rect(0, 0, 1920, 70, (0.17, 0.19, 0.22))
    c.text(40, 45, 'Office plan', 28, (0.95, 0.95, 0.93))
    c.text(1560, 44, 'scale 1:50  ·  sizes in cm', 20, (0.70, 0.73, 0.76))
    draw_plan(c, 70, 150, 0.985, names=26)
    c.rect(70, 880, 1780, 2, (0.80, 0.79, 0.76))
    for i, (n, a) in enumerate((('Ceiling', f'{S.CEILING} cm'), ('Rooms', str(len(P.rooms))), ('Doors', str(len(P.doors))),
                                ('Walls', str(len(P.walls))), ('Desks', '11'))):
        c.text(80 + i * 350, 935, n, 22, SOFT)
        c.text(80 + i * 350, 990, a, 42)
    return c


def laptop():
    c = Canvas(1440, 900, (0.945, 0.945, 0.935))
    c.rect(0, 0, 1440, 56, (0.985, 0.985, 0.98))
    c.text(30, 37, 'Week plan', 24)
    c.text(1200, 37, 'Moving in', 19, SOFT)
    days = ('Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday')
    for i, d in enumerate(days):
        x = 80 + i * 268
        c.rect(x, 80, 258, 790, (0.985, 0.985, 0.98))
        c.text(x + 16, 114, d, 21)
    for h in range(9):
        c.text(22, 170 + h * 80, f'{9 + h:02d}:00', 16, SOFT)
        c.rect(80, 164 + h * 80, 1330, 1, (0.87, 0.87, 0.86))
    for day, start, length, name, color in ((0, 0, 1, 'Stand-up', BLUE), (0, 2, 2, 'Desk assembly', WARM), (1, 1, 2, 'Kitchen', GREEN),
                                            (1, 5, 1, 'Review', BLUE), (2, 0, 1, 'Stand-up', BLUE), (2, 3, 2, 'Network', SOFT),
                                            (3, 1, 3, 'Meeting room', WARM), (3, 6, 1, 'Plants', GREEN), (4, 0, 1, 'Stand-up', BLUE),
                                            (4, 4, 3, 'Demo', WARM)):
        x, y = 88 + day * 268, 168 + start * 80
        c.rect(x, y, 242, length * 80 - 8, tuple(0.72 + 0.28 * q for q in color))
        c.rect(x, y, 6, length * 80 - 8, color)
        c.text(x + 20, y + 32, name, 20)
    return c


def tv():
    c = Canvas(1920, 1080, (0.105, 0.115, 0.13))
    c.text(110, 150, 'Welcome to our new office', 74, (0.96, 0.95, 0.92))
    c.text(112, 215, 'One plan, one model, made from code', 32, (0.66, 0.68, 0.70))
    c.rect(112, 250, 120, 6, WARM)
    draw_plan(c, 110, 330, 0.965, wall=(0.90, 0.88, 0.84), floor=(0.20, 0.215, 0.24))
    return c


def oven():
    c = Canvas(256, 96, (0.01, 0.01, 0.012))
    c.text(42, 70, '12:30', 62, (0.95, 0.97, 1.0))
    return c


def desk():
    c = Canvas(256, 128, (0.01, 0.01, 0.012))
    c.text(30, 92, f'{S.DESK_HEIGHT}.0', 78, (0.95, 0.97, 1.0))
    return c


def picture(kind):
    if kind.startswith('code '):
        return bpy.data.images.get('Screen ' + kind) or code(int(kind[5:])).image(kind)
    return bpy.data.images.get('Screen ' + kind) or \
        {'code': code, 'plan': plan, 'laptop': laptop, 'tv': tv, 'oven': oven, 'desk': desk}[kind]().image(kind)
