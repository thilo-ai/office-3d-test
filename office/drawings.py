"""Draws drawings/office.pdf: the whole plan with sizes, then one page for each room with its furniture.

Blender -b --factory-startup -P office/drawings.py

Every line comes from sizes.py, plan.py and layout.py, the same files that build the 3D model. Every written
number is measured on the drawn lines. Where it has a name in sizes.py, it must be equal to that size, else
the drawing stops with an error. The small pictures are made from the model.
"""
import math
import os
import re
import sys
import tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import bpy
from mathutils import Vector
from office import furniture as F, layout as L, plan as P, real, sizes as S
from office.pdf import Page, text_width, write

INK, SOFT, FAINT = (0.13, 0.14, 0.16), (0.42, 0.45, 0.49), (0.72, 0.74, 0.77)
WALL, WHITE, BLUE = (0.25, 0.27, 0.30), (1, 1, 1), (0.10, 0.36, 0.62)
GLASS = (0.80, 0.90, 0.95)
FILL = {'desk': (0.97, 0.97, 0.97), 'chair': (0.84, 0.86, 0.88), 'dark': (0.36, 0.38, 0.41), 'oak': (0.94, 0.86, 0.73),
        'brown': (0.80, 0.66, 0.54), 'stone': (0.80, 0.77, 0.73), 'leaf': (0.70, 0.83, 0.68), 'steel': (0.90, 0.92, 0.93)}


# ---- sizes: is it measured? --------------------------------------------------
def _comments():
    out = {}
    with open(S.__file__) as f:
        for line in f:
            m = re.match(r'(\w+) = [^#]*# (.*)', line)
            if m:
                out[m[1]] = m[2]
    return out


COMMENT = _comments()


def sure(name):
    """False for sizes that nobody measured or ordered: from the design drawing, read off the plan, or assumed."""
    kind = re.search(r'ORDER|TAPE|DESIGN|DRAWN|ASSUMED|CHOSEN', COMMENT.get(name, ''))
    return bool(kind) and kind[0] in ('ORDER', 'TAPE', 'CHOSEN')


def number(v, certain=True):
    n = f'{v:.1f}'.removesuffix('.0')
    return n if certain else f'({n})'


def three(name):
    """Width x depth x height of a piece."""
    w, d, h = getattr(S, name)
    if not sure(name):
        return f'({number(w)} × {number(d)} × {number(h)})'
    return f"{number(w)} × {number(d)} × {number(h, 'height is ASSUMED' not in COMMENT[name])}"


# ---- plan on paper -------------------------------------------------------------
class View:
    """A part of the plan (cm) on the page (mm), at a true scale."""
    def __init__(self, page, scale, middle, area):
        self.p, self.k = page, 10 / scale
        x0, x1, y0, y1 = self.area = area
        self.ox, self.oy = middle[0] - (x0 + x1) / 2 * self.k, middle[1] + (y0 + y1) / 2 * self.k

    def X(self, x):
        return self.ox + x * self.k

    def Y(self, y):
        return self.oy - y * self.k

    def poly(self, points, **k):
        self.p.path([(self.X(x), self.Y(y)) for x, y in points], **k)

    def rect(self, x0, x1, y0, y1, **k):
        self.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], **k)

    def text(self, x, y, words, size, down=0, **k):
        self.p.text(self.X(x), self.Y(y) - size * 0.35 - down, words, size, 'center', **k)

    def chain(self, along, level, points, names=None, edge=None, size=2.6, color=INK):
        """A row of sizes. along: 'x' or 'y'. level: where the line is, mm on the page. points: plan cm.
        names: for each part the size it must be equal to, as (name, index), None, or '' for no number.
        '~' means: worked out with a size that is not measured, so the number gets brackets.
        edge: page mm where thin helping lines start."""
        p, flat = self.p, along == 'x'
        at = [self.X(q) if flat else self.Y(q) for q in points]
        xy = (lambda a, l: (a, l)) if flat else (lambda a, l: (l, a))
        p.line(xy(at[0], level), xy(at[-1], level), color=color)
        for a in at:
            if edge is not None:
                p.line(xy(a, edge), xy(a, level + (1.2 if level > edge else -1.2)), color=FAINT, width=0.09)
            p.line((xy(a, level)[0] - 0.8, xy(a, level)[1] - 0.8), (xy(a, level)[0] + 0.8, xy(a, level)[1] + 0.8), color=color, width=0.28)
        raised = False
        for i, (a, b) in enumerate(zip(points, points[1:])):
            name = names[i] if names else None
            value, certain = abs(b - a), True
            if name == '':
                continue
            if name == '~':
                certain = False
            elif name:
                name, part = name if isinstance(name, tuple) else (name, None)
                want = getattr(S, name) if part is None else getattr(S, name)[part]
                if abs(value - want) > 0.01:
                    raise ValueError(f'{name} is {want} in sizes.py, but drawn with {value}')
                certain = sure(name)
            words = number(value, certain)
            raised = text_width(words, size) > value * self.k - 1.8 and not raised      # too narrow: one line higher
            off = 0.9 + raised * size * 0.95
            m = (at[i] + at[i + 1]) / 2
            if flat:
                p.text(m, level + off, words, size, 'center', color=color)
            else:
                p.text(level - off, m, words, size, 'center', 90, color=color)


def walls(v):
    """The building: walls, openings, windows, doors, glass wall."""
    for w in P.walls:                                            # the pieces between the openings
        at, end = (w.x0, w.x1) if w.along_x else (w.y0, w.y1)
        for start, stop in [(o.a0, o.a1) for o in sorted(w.openings, key=lambda o: o.a0)] + [(end, end)]:
            if start - at > 0.01:
                v.rect(*((at, start, w.y0, w.y1) if w.along_x else (w.x0, w.x1, at, start)), fill=WALL, stroke=WALL, width=0.03)
            at = stop
    r = P.railing
    v.rect(r.x0, r.x1, r.y0, r.y1, fill=WHITE, stroke=INK)
    for n in P.windows:
        w, o = n.wall, n.opening
        v.rect(w.x0, w.x1, o.a0, o.a1, fill=WHITE, stroke=INK)
        m, h = (w.x0 + w.x1) / 2, S.WINDOW_FRAME_DEPTH / 2
        v.rect(m - h, m + h, o.a0, o.a1, fill=GLASS, stroke=INK)
        for i in range(1, n.panes):
            y = o.a0 + (o.a1 - o.a0) * i / n.panes
            v.rect(m - h, m + h, y - S.WINDOW_FRAME / 2, y + S.WINDOW_FRAME / 2, fill=INK)
    for d in P.doors:
        w, o, f = d.wall, d.opening, d.frame
        lo, hi = (w.y0, w.y1) if w.along_x else (w.x0, w.x1)
        put = (lambda a, c: (a, c)) if w.along_x else (lambda a, c: (c, a))
        for a in (o.a0, o.a1 - f):
            v.poly([put(a, lo), put(a + f, lo), put(a + f, hi), put(a, hi)], fill=WHITE, stroke=INK)
        way = 1 if d.hinge == 'low' else -1
        hinge, face, long = (o.a0 + f if way > 0 else o.a1 - f), (hi if d.swing > 0 else lo), o.a1 - o.a0 - 2 * f
        t = S.DOOR_LEAF * way
        v.poly([put(hinge, face), put(hinge + t, face), put(hinge + t, face + d.swing * long), put(hinge, face + d.swing * long)],
               fill=WHITE, stroke=INK)
        arc = [put(hinge + way * long * math.cos(q * math.pi / 40), face + d.swing * long * math.sin(q * math.pi / 40)) for q in range(21)]
        v.poly(arc, stroke=SOFT, close=False, width=0.1)
    # oak slats behind the TV
    wide, deep, space, back = S.SLATS
    n = int((P.south - P.tv_n + space) // (wide + space))
    step = (P.south - P.tv_n - wide) / (n - 1)
    v.rect(P.meet_w, P.meet_w + back, P.tv_n, P.south, fill=INK)
    for i in range(n):
        v.rect(P.meet_w + back, P.meet_w + back + deep, P.tv_n + i * step, P.tv_n + i * step + wide, fill=FILL['oak'], stroke=INK, width=0.06)
    # glass wall: frame, glass, and the sliding door on the kitchen side
    f, o, x = S.GLASS_FRAME[1] / 2, P.glass_door, P.glass_x
    v.rect(x - f, x + f, o.a1, P.glass_s, fill=GLASS, stroke=INK)
    posts = [P.glass_n, *(o.a1 + (P.glass_s - S.GLASS_FRAME[0] - o.a1) * i / S.GLASS_PANES for i in range(S.GLASS_PANES + 1))]
    for y in posts:
        v.rect(x - f, x + f, y, y + S.GLASS_FRAME[0], fill=INK)
    a = (o.a0 + o.a1 - S.GLASS_DOOR_LEAF) / 2 + S.GLASS_DOOR * S.GLASS_DOOR_OPEN
    v.rect(x + f + 1, x + f + 5, a, a + S.GLASS_DOOR_LEAF, fill=GLASS, stroke=INK, width=0.2)
    v.poly([(x, o.a0), (x, o.a1)], stroke=SOFT, close=False, dash=(1, 0.8))


# ---- furniture from above --------------------------------------------------------
class Pen:
    """Draws a piece in its own coordinates, like in furniture.py: its front looks to -y."""
    def __init__(self, view, item, off=(0, 0), turned=0):
        self.v, self.i, self.off, self.t = view, item, off, turned

    def at(self, x, y):
        a = math.radians(self.t)
        x, y = self.off[0] + x * math.cos(a) - y * math.sin(a), self.off[1] + x * math.sin(a) + y * math.cos(a)
        a = math.radians(self.i.turned)
        return self.i.x + x * math.cos(a) - y * math.sin(a), self.i.y - x * math.sin(a) - y * math.cos(a)

    def moved(self, x, y, turned=0):
        return Pen(self.v, self.i, (x, y), turned)

    def shape(self, points, fill=None, width=0.15, close=True, color=INK):
        self.v.poly([self.at(*q) for q in points], fill=FILL.get(fill, fill), stroke=color, width=width, close=close)

    def box(self, x0, x1, y0, y1, fill=None, r=0, **k):
        r = min(r, (x1 - x0) / 2, (y1 - y0) / 2)
        if not r:
            return self.shape([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fill, **k)
        self.shape([(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)))
                    for cx, cy, s in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270))
                    for a in range(s, s + 91, 15)], fill, **k)

    def ring(self, x, y, r, fill=None, **k):
        self.shape([(x + r * math.cos(i * math.tau / 32), y + r * math.sin(i * math.tau / 32)) for i in range(32)], fill, **k)


def draw_desk(p, w, d, _):
    b = d / 2
    p.box(-w / 2, w / 2, -b, b, 'desk', 0.5, width=0.22)
    seam = -b + S.DESK_TOP_DEPTH
    p.shape([(-w / 2, seam), (w / 2, seam)], close=False, width=0.08, color=SOFT)
    rw, rd, _h = S.RISER
    ry = b - 3.6 - rd / 2
    p.box(-rw / 2, rw / 2, ry - rd / 2, ry + rd / 2, WHITE, width=0.1)
    for k in (-1, 1):
        p.moved(k * 31.4, ry + 1.5, -k * 14).box(-S.MONITOR[0] / 2, S.MONITOR[0] / 2, -6, -1.8, 'dark', width=0.1)
    lw, ld, _h = S.LAPTOP
    p.box(-lw / 2, lw / 2, -9.5 - ld, -9.5, 'steel', 1.2, width=0.12)
    p.box(-lw / 2 + 3, lw / 2 - 3, -9.5 - 14.5, -9.5 - 3, 'chair', width=0.06)


def draw_office_chair(p, w, d, _):
    p.box(-w / 2, -w / 2 + 9, -16, 12, 'chair', 4)
    p.box(w / 2 - 9, w / 2, -16, 12, 'chair', 4)
    p.box(-25, 25, -d / 2 + 4, 20, 'chair', 9)
    p.shape([(23 * math.sin(math.radians(a)) * 1.05, 6 + 25 * math.cos(math.radians(a))) for a in range(-75, 76, 10)]
            + [(18 * math.sin(math.radians(a)) * 1.1, 4 + 21 * math.cos(math.radians(a))) for a in range(75, -76, -10)], 'dark')


def draw_meeting_chair(p, w, d, _):
    p.box(-w / 2, w / 2, -d / 2, d / 2 - 8, 'brown', 5)
    p.box(-w / 2, w / 2, d / 2 - 12, d / 2, 'brown', 4)


def draw_stool(p, w, d, _):
    r = w / 2
    arc = [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a in range(-20, 201, 10)]
    p.ring(0, -2, r - 3, 'brown')
    p.shape(arc + [(x * 0.78, y * 0.78) for x, y in reversed(arc)], 'brown')


def draw_table(fill):
    return lambda p, w, d, _: p.box(-w / 2, w / 2, -d / 2, d / 2, fill, 1, width=0.22)


def draw_kitchen(p, w, d, _):
    f, units = -d / 2, F.kitchen_units()
    p.box(-w / 2, w / 2, f, d / 2, 'stone', width=0.22)
    for a, b in units.values():
        p.shape([(b, f), (b, d / 2)], close=False, width=0.08, color=SOFT)
    a, b = units['sink']
    m = (a + b) / 2
    p.box(m - 24, m + 24, -19.5, 17.5, 'steel', 4)
    p.ring(m, -1, 4)
    a, b = units['hob']
    m = (a + b) / 2
    p.box(m - 40, m + 40, -27, 25, 'dark', 1)
    for x, y, r in ((-25, 11, 9), (-25, -10, 10.5), (25, 11, 10.5), (25, -10, 9), (0, 3, 13.5)):
        p.ring(m + x, y, r, color=WHITE, width=0.1)


def draw_fridge(p, w, d, _):
    p.box(-w / 2, w / 2, -d / 2, d / 2, 'dark', 1, width=0.22)
    p.shape([(-w / 2, -d / 2 + 6), (w / 2, -d / 2 + 6)], close=False, color=WHITE, width=0.1)
    p.shape([(0, -d / 2), (0, -d / 2 + 6)], close=False, color=WHITE, width=0.1)


def draw_sideboard(p, w, d, _):
    p.box(-w / 2, w / 2, -d / 2, d / 2, 'stone', width=0.22)
    p.shape([(-w / 2, -d / 2 + 2.5), (w / 2, -d / 2 + 2.5)], close=False, width=0.08, color=SOFT)


def draw_radiator(p, w, d, _):
    p.box(-w / 2, w / 2, -d / 2, d / 2, 'chair', width=0.18)
    n = round(w / 8.3)
    for i in range(1, n):
        x = -w / 2 + w * i / n
        p.shape([(x, -d / 2), (x, d / 2)], close=False, width=0.08)


def draw_air_conditioner(p, w, d, _):
    p.v.poly([p.at(*q) for q in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))], stroke=INK, width=0.18, dash=(1.4, 1))


def tiles(v):
    for x0, x1, y0, y1 in real.tile_rows():
        v.rect(x0, x1, y0, y1, fill=(0.95, 0.95, 0.94), stroke=FAINT, width=0.1)


def draw_plant(p, w, d, _):
    long = w > 60
    n = 11 if long else 9
    for i in range(n):
        a, r = i * math.tau / n, w / 2
        q = p.moved(0, 0, math.degrees(a))
        wide = 0.17 if long else 0.12
        q.shape([(r * t, r * wide * math.sin(math.pi * t ** 0.8)) for t in (0, .2, .4, .6, .8, 1)]
                + [(r * t, -r * wide * math.sin(math.pi * t ** 0.8)) for t in (.8, .6, .4, .2)], 'leaf', width=0.1)
    p.ring(0, 0, w * 0.1, 'leaf', width=0.1)


# piece: (name in the list, size as text, width, depth, how to draw it)
_deskh = number(S.DESK_HEIGHT, sure('DESK_HEIGHT'))
PIECES = {
    'desk 120': ('Desk, small', f'{L.DESK[0]} × {L.DESK[1]} × {_deskh}', *L.DESK, draw_desk),
    'desk 140': ('Desk, large', f'{L.LARGE[0]} × {L.LARGE[1]} × {_deskh}', *L.LARGE, draw_desk),
    'office chair': ('Office chair', three('OFFICE_CHAIR'), *S.OFFICE_CHAIR[:2], draw_office_chair),
    'kitchen': ('Kitchen', three('KITCHEN'), *S.KITCHEN[:2], draw_kitchen),
    'hood': ('Hood, above the hob', f'width {S.HOOD_WIDTH}', 0, 0, None),
    'tap': ('Tap', '', 0, 0, lambda p, *_: p.box(-1.2, 1.2, -16, 1.2, 'steel', 1.2, width=0.12)),
    'fridge': ('Fridge', three('FRIDGE'), *S.FRIDGE[:2], draw_fridge),
    'bar table': ('Bar table', three('BAR_TABLE'), *S.BAR_TABLE[:2], draw_table((0.70, 0.72, 0.74))),
    'bar stool': ('Bar stool', three('BAR_STOOL'), *S.BAR_STOOL[:2], draw_stool),
    'meeting table': ('Meeting table', three('MEETING_TABLE'), *S.MEETING_TABLE[:2], draw_table('oak')),
    'meeting chair': ('Meeting chair', three('MEETING_CHAIR'), *S.MEETING_CHAIR[:2], draw_meeting_chair),
    'sideboard': ('Sideboard', three('SIDEBOARD'), *S.SIDEBOARD[:2], draw_sideboard),
    'tv': ('TV on the wall, 65 inch', three('TV'), *S.TV[:2], draw_table('dark')),
    'rubber plant': ('Rubber plant', three('RUBBER_PLANT'), *S.RUBBER_PLANT[:2], draw_plant),
    'snake plant': ('Snake plant', three('SNAKE_PLANT'), *S.SNAKE_PLANT[:2], draw_plant),
}
for _r in S.RADIATORS:                                           # not measured, so all in brackets
    PIECES[f'radiator {_r[3]}'] = ('Radiator', f'({_r[3]} × {S.RADIATOR[0]} × {S.RADIATOR[2] - S.RADIATOR[1]})', _r[3], S.RADIATOR[0], draw_radiator)
for _r in S.AIR_CONDITIONERS:
    PIECES[f'air conditioner {_r[3]}'] = ('Air conditioner', f'({_r[3]} × {S.AIR_CONDITIONER[0]} × {S.AIR_CONDITIONER[1]})', _r[3], S.AIR_CONDITIONER[0], draw_air_conditioner)
UNDER = ('office chair', 'meeting chair', 'bar stool')           # partly under a table, so they are drawn first


def furniture(v, items):
    for i in sorted(items, key=lambda i: (i.z, i.piece not in UNDER)):
        name, size, w, d, how = PIECES[i.piece]
        if how:
            how(Pen(v, i), w, d, i)


# ---- pages -------------------------------------------------------------------------
PAGES = 6


def sheet(title, scale, n):
    p = Page()
    p.text(12, 279, title, 7.5, bold=True, color=INK)
    p.line((12, 17), (408, 17), color=INK, width=0.25)
    p.text(12, 10.5, f'Scale 1:{scale} on A3, printed at 100 %. All sizes in centimetres. North is up.'.replace(' %', '%'), 3, color=INK)
    p.text(408, 10.5, f'{n} / {PAGES}', 3, 'right', color=INK)
    k = 1000 / scale                                            # one metre, for a print at another size
    x = 330
    for i in range(2):
        p.rect(x + i * k / 2, 10.5, x + (i + 1) * k / 2, 12, fill=INK if i == 0 else WHITE, stroke=INK)
    p.text(x + k + 2, 10.5, '1 m', 3, color=INK)
    return p


BRACKETS = ('Sizes in brackets are not measured: from the design', 'drawing, read off the plan, or a usual value.')


def area(name):
    x0, x1, y0, y1 = P.rooms[name]
    a = (x1 - x0) * (y1 - y0)
    if name == 'Bathroom 1':
        a -= S.BATH_1_SHAFT[0] * S.BATH_1_SHAFT[1]
    return a / 1e4


def big_parts():
    """The big office on both sides of the glass wall, m2."""
    f = S.GLASS_FRAME[1] / 2
    strip = P.glass_s - P.glass_n
    west = S.SHORT_WALL_FROM_WEST * S.BIG_DEPTH + (P.glass_x - f - S.SHORT_WALL_FROM_WEST) * strip
    e = S.SHORT_WALL_FROM_WEST + S.SHORT_WALL[0]
    east = (P.kitchen - e) * S.BIG_DEPTH + (e - P.glass_x - f) * strip - S.VENT_BLOCK[0] * S.VENT_BLOCK[1]
    return west / 1e4, east / 1e4


def whole_page(pictures):
    p = sheet('Office, whole plan', 50, 1)
    v = View(p, 50, (213, 193), (P.out_w, P.out_e, -S.LONG_WALL, P.south + S.LONG_WALL))
    tiles(v)
    furniture(v, [i for i in L.ITEMS if i.piece.startswith(('radiator', 'air conditioner'))])
    walls(v)
    top, low = v.Y(-S.LONG_WALL), v.Y(P.south + S.LONG_WALL)
    left, right = v.X(P.out_w), v.X(P.out_e)
    # outside, all around
    v.chain('x', top + 5, [0, S.SMALL_WIDTH, P.wc_w, P.wc_e, P.hall_w, P.kitchen, P.bath_w, P.bath_e, P.three_w, P.east],
            ['SMALL_WIDTH', '', 'WC_WIDTH', '', '~', '', 'BATH_WIDTH', '', 'THREE_WIDTH'], top + 0.5, 3)
    e = S.SHORT_WALL_FROM_WEST + S.SHORT_WALL[0]
    v.chain('x', low - 7, [P.terr_w, P.terr_e, 0, S.SHORT_WALL_FROM_WEST, e, P.kitchen, P.bath_w, P.bath_e, P.meet_w, P.east],
            ['TERRACE_DEPTH', '', 'SHORT_WALL_FROM_WEST', ('SHORT_WALL', 0), '~', '', 'BATH_WIDTH', '', 'MEETING_WIDTH'], low - 0.5, 3)
    v.chain('x', low - 13.5, [0, P.kitchen], ['BIG_WIDTH'], low - 0.5, 3)
    v.chain('y', left - 5, [0, S.SMALL_DEPTH, P.big_n, P.south], ['SMALL_DEPTH', '', 'BIG_DEPTH'], left - 0.5, 3)
    v.chain('y', right + 12, [0, S.THREE_DEPTH, P.meet_n, P.south], ['THREE_DEPTH', '', 'MEETING_DEPTH'], right + 0.5, 3)
    a, b = P.o_three, P.o_meet
    v.chain('y', right + 5.5, [0, a.a0, a.a1, S.THREE_DEPTH, P.meet_n, b.a0, b.a1, P.south],
            [('THREE_WINDOW', 0), ('THREE_WINDOW', 1), None, '', ('MEETING_WINDOW', 0), ('MEETING_WINDOW', 1), None], right + 0.5)
    # inside
    a, b = P.o_small, P.o_big
    v.chain('y', v.X(P.terr_e) - 3.5, [0, a.a0, a.a1, S.SMALL_DEPTH, P.big_n, b.a0, b.a1, P.south],
            [*(('SMALL_TERRACE_DOOR', i) for i in range(3)), '', *(('BIG_TERRACE_DOOR', i) for i in range(3))])
    o = P.o_small_door
    v.chain('x', v.Y(P.big_n + 24), [0, o.a0, o.a1, P.hall_w], [('BIG_NORTH_WALL', i) for i in range(3)])
    o = P.glass_door
    v.chain('y', v.X(P.glass_x - 12), [o.a0, o.a1], ['GLASS_DOOR'])
    v.chain('y', v.X(P.glass_x + 56), [P.glass_n, P.glass_s, P.south], [None, ('SHORT_WALL', 1)])
    v.chain('y', v.X(P.kitchen - 14), [P.stub_s, P.south - S.VENT_BLOCK[1]], ['KITCHEN_WALL'])
    v.chain('y', v.X(P.kitchen - S.VENT_BLOCK[0] - 6), [P.south - S.VENT_BLOCK[1], P.south], [('VENT_BLOCK', 1)])
    v.chain('x', v.Y(P.south - S.VENT_BLOCK[1] - 6), [P.kitchen - S.VENT_BLOCK[0], P.kitchen], [('VENT_BLOCK', 0)])
    v.chain('x', v.Y(P.stub_s - S.INNER_WALL - 8), [P.stub_w, P.kitchen], ['KITCHEN_STUB'])
    v.chain('y', v.X(P.kitchen + 40), [P.hall_n, P.hall_s], ['HALLWAY_WIDTH'])
    v.chain('y', v.X(P.wc_w + 16), [P.wc_n, S.SMALL_DEPTH], ['WC_DEPTH'])
    v.chain('y', v.X(P.bath_e - 12), [0, S.BATH_1_DEPTH], ['BATH_1_DEPTH'])
    v.chain('y', v.X(P.bath_e - 12), [P.bath2_n, P.south])
    v.chain('y', v.X(P.store_e - 10), [P.meet_n, P.store_s], ['STORAGE_DEPTH'])
    v.chain('x', v.Y(P.store_s - 14), [P.bath_w, P.store_e], ['STORAGE_WIDTH'])
    v.chain('y', v.X(P.three_w + 20), [P.o_three_door.a0, P.o_three_door.a1], ['THREE_DOOR'])
    v.chain('y', v.X(P.meet_w + 22), [P.meet_n, P.tv_n, P.south], [None, 'TV_WALL'])
    # names
    west, east = big_parts()
    for x, y, name, m2 in ((S.SMALL_WIDTH / 2, 100, 'Small office', area('Small office')), (S.SHORT_WALL_FROM_WEST / 2, 420, 'Big office', west),
                           (655, 440, 'Kitchen part', east), (P.three_w + 235, 130, 'Office for three', area('Office for three')),
                           (P.meet_w + 235, 450, 'Meeting room', area('Meeting room')), (P.bath_w + 170, 70, 'Bathroom 1', area('Bathroom 1')),
                           (P.bath_w + 110, 540, 'Bathroom 2', area('Bathroom 2')), (P.wc_w + 72, 70, 'WC', area('WC')),
                           (P.bath_w + 55, P.meet_n + 32, 'Storage', None), ((P.hall_w + P.kitchen) / 2, 135, 'Hallway', None)):
        small = name in ('WC', 'Storage')
        v.text(x, y, name, 2.8 if small else 3.8, bold=True, color=INK)
        if m2:
            v.text(x, y, f'{m2:.1f} m²', 2.6 if small else 3.2, 4.6, color=SOFT)
    p.text(v.X(P.terr_w + 60), v.Y(P.south - 150), 'Terrace', 3.8, 'center', 90, INK, True)
    # picture, heights, how to read it
    w, h = pictures['whole'][1:]
    p.image(pictures['whole'], 12, 22, 78 * w / h, 78)
    x, y = 12 + 78 * w / h + 12, 95
    p.text(x, y, 'Heights', 4, bold=True, color=INK)
    rows = (('Ceiling, every room', number(S.CEILING)), ('Both windows, above the floor', number(S.WINDOW_SILL)),
            ('Both windows, height', number(S.WINDOW_HEIGHT)), ('Terrace door, small office', f'about {S.SMALL_TERRACE_DOOR_TOP}'),
            ('Terrace door, big office', f'about {S.BIG_TERRACE_DOOR_TOP}'), ('Inner doors, wall opening', number(S.DOOR_TOP, sure('DOOR_TOP'))),
            ('Sliding door, opening', f'{number(S.GLASS_DOOR)} × {number(P.glass_door.z1)}'))
    for i, (a, b) in enumerate(rows):
        p.text(x, y - 7 - i * 5, a, 3, color=INK)
        p.text(x + 78, y - 7 - i * 5, b, 3, 'right', color=INK)
    p.text(x + 100, y, 'How to read the sizes', 4, bold=True, color=INK)
    beside = [f'{number(sum(q))} instead of {number(depth)}' for q, depth in ((S.THREE_WINDOW, S.THREE_DEPTH), (S.MEETING_WINDOW, S.MEETING_DEPTH))
              if sum(q) != depth]                               # the last piece of wall takes up the difference
    more = ('', 'Along the window walls the measured parts add up to', ' and '.join(beside) + '. The wall south of',
            'the window takes up the difference.') if beside else ()
    for i, line in enumerate((*BRACKETS, '', 'Wall thickness is only approximate. The glass wall is new.',
                              'Areas are calculated from the drawn rooms.', *more, '',
                              'Grey on the walls: radiators. Dashed: air conditioners. Light grey: tiles.')):
        p.text(x + 100, y - 7 - i * 5, line, 3, color=INK)
    return p


def room_page(n, title, room, rect, m2, pictures, sizes, notes=()):
    """One room at 1:20 with its furniture. sizes(view, box, edge) draws the rows of sizes."""
    p = sheet(title, 20, n)
    x0, x1, y0, y1 = rect
    cut = (x0 - 22, x1 + 22, y0 - 32, y1 + 32)
    v = View(p, 20, (158, 146), cut)
    items = [i for i in L.ITEMS if i.room == room]
    edge = v.X(cut[0]), v.X(cut[1]), v.Y(cut[3]), v.Y(cut[2])       # left, right, bottom, top on the page
    p.clip(edge[0], edge[2], edge[1], edge[3])
    if room == 'kitchen':
        tiles(v)
    furniture(v, items)
    walls(v)
    p.end_clip()

    def boxes(piece):
        return sorted(L.box(i) for i in items if i.piece == piece)
    sizes(v, boxes, edge)
    # list on the right, with the same numbers as on the plan
    x, right, y = 304, 408, 268
    w, h = pictures[room][1:]
    high = (right - x) * h / w
    p.image(pictures[room], x, y - high, right - x, high)
    y -= high + 9
    p.text(x, y, f'{m2:.1f} m²,  ceiling {number(S.CEILING)}', 3.6, color=INK)
    y -= 10
    p.text(x, y, 'Furniture', 4, bold=True, color=INK)
    p.text(right, y, 'width × depth × height', 2.8, 'right', color=SOFT)
    p.line((x, y - 2.2), (right, y - 2.2), color=INK)
    y -= 7.5
    for k, piece in enumerate(dict.fromkeys(i.piece for i in items), 1):
        name, size, *_ = PIECES[piece]
        mine = [i for i in items if i.piece == piece]
        p.circle(x + 2.2, y + 1, 2.2, fill=BLUE)
        p.text(x + 2.2, y, str(k), 2.8, 'center', color=WHITE)
        p.text(x + 7.5, y, f'{len(mine)} ×', 3, color=INK)
        p.text(x + 15, y, name, 3, color=INK)
        p.text(right, y, size, 3, 'right', color=INK)
        for i in mine:
            a, b = v.X(i.x), v.Y(i.y)
            if piece in ('desk 120', 'desk 140'):                # on the free end of the desk, beside the laptop
                a, b = (lambda q: (v.X(q[0]), v.Y(q[1])))(Pen(v, i).at(L.LARGE[0] / 2 - 33, -26))
            if piece == 'kitchen':                               # on the worktop above the dishwasher
                a, b = (lambda q: (v.X(q[0]), v.Y(q[1])))(Pen(v, i).at(sum(F.kitchen_units()['dishwasher']) / 2, 0))
            if piece == 'tv':
                a += 5
            if piece == 'tap':
                b += 5.5
            if piece == 'hood':
                a -= 11
            p.circle(a, b, 2.0, fill=BLUE, stroke=WHITE)
            p.text(a, b - 0.9, str(k), 2.6, 'center', color=WHITE)
        y -= 6
    y -= 3
    for line in (*notes, '', *BRACKETS):
        p.text(x, y, line, 3, color=INK if line in notes else SOFT)
        y -= 4.6
    if y < 20:
        raise ValueError(f'the list on the page {title} is too long')
    return p


DESK_NOTE = ('On every desk: two 27-inch monitors on a white riser', 'and a 15-inch laptop. The desks move up and down.')

AIR_NOTE = ('Dashed: air conditioner, near the ceiling.',)


def rows(v, edge, top=None, bottom=None, left=None, right=None):
    """Rows of sizes outside the four sides of the room. Each side: list of (points, names), the nearest first."""
    for side, along, e, way in ((top, 'x', edge[3], 1), (bottom, 'x', edge[2], -1), (left, 'y', edge[0], -1), (right, 'y', edge[1], 1)):
        for k, (points, names) in enumerate(side or ()):
            shift = 5 if way > 0 and along == 'x' or way < 0 and along == 'y' else 7.5   # the numbers stand on the outer or inner side
            v.chain(along, e + way * (shift + k * 7), points, names, e + way * 0.8)


def flat(boxes, a, b):
    return [q for box in boxes for q in (box[a], box[b])]


def big_sizes(v, box, edge):
    d, c, face = box('desk 120'), box('office chair'), P.glass_x - S.GLASS_FRAME[1] / 2
    north, back = [q for q in d if q[2] == min(r[2] for r in d)], max(q[3] for q in c)
    south = next(q for q in d if q not in north)
    rows(v, edge, top=[([0, *flat(north, 0, 1), face], None)],
         bottom=[([0, S.SHORT_WALL_FROM_WEST], ['SHORT_WALL_FROM_WEST'])],
         left=[([P.big_n, north[0][2], north[0][3], south[2], south[3], P.south], None), ([P.big_n, P.south], ['BIG_DEPTH'])])
    x = (north[0][1] + north[1][0]) / 2
    v.chain('y', v.X(x), [P.big_n, min(q[2] for q in c)])
    v.chain('y', v.X(x), [back, P.south])


def kitchen_sizes(v, box, edge):
    k, f, t, s = box('kitchen')[0], box('fridge')[0], box('bar table')[0], box('bar stool')
    face, e = P.glass_x + S.GLASS_FRAME[1] / 2, S.SHORT_WALL_FROM_WEST + S.SHORT_WALL[0]
    units = [k[2]]
    for _, w in S.KITCHEN_UNITS:
        units.append(units[-1] + w)
    rows(v, edge, top=[([face, s[0][0], t[0], t[1], s[-1][1], k[0], P.kitchen], [None, None, ('BAR_TABLE', 1), None, '~', ('KITCHEN', 1)])],
         bottom=[([e, f[0], f[1], P.kitchen - S.VENT_BLOCK[0], P.kitchen], [None, ('FRIDGE', 0), '~', ('VENT_BLOCK', 0)])],
         left=[([P.big_n, t[2], t[3], f[2], f[3], P.south], [None, ('BAR_TABLE', 0), None, ('FRIDGE', 1), None]), ([P.big_n, P.south], ['BIG_DEPTH'])],
         right=[([P.stub_s, *units, P.south], [None] * 5 + [('VENT_BLOCK', 1)]), ([k[2], k[3]], [('KITCHEN', 0)])])


def small_sizes(v, box, edge):
    d, c = box('desk 140'), box('office chair')
    rows(v, edge, top=[([0, c[0][0], *flat(d, 0, 1), c[1][1], S.SMALL_WIDTH], None), ([0, S.SMALL_WIDTH], ['SMALL_WIDTH'])],
         left=[([0, d[0][2], d[0][3], S.SMALL_DEPTH], None)], right=[([0, S.SMALL_DEPTH], ['SMALL_DEPTH'])])


def three_sizes(v, box, edge):
    d, c, t = box('desk 140'), box('office chair'), box('rubber plant')[0]
    o = P.o_three_door
    rows(v, edge, top=[([P.three_w, d[0][0], d[0][1], c[0][1], t[0], P.east], None), ([P.three_w, P.east], ['THREE_WIDTH'])],
         bottom=[([P.three_w, *flat(d[1:], 0, 1), P.east], None)],
         left=[([0, d[0][2], d[0][3], o.a0, o.a1], [None, None, None, 'THREE_DOOR'])],
         right=[([0, c[1][2], d[1][2], d[1][3], S.THREE_DEPTH], None), ([0, S.THREE_DEPTH], ['THREE_DEPTH'])])


def meeting_sizes(v, box, edge):
    t, c, s, q = box('meeting table')[0], box('meeting chair'), box('sideboard')[0], box('snake plant')[0]
    n, b = min(r[2] for r in c), max(r[3] for r in c)
    rows(v, edge, top=[([P.meet_w, c[0][0], t[0], t[1], c[-1][1], P.east], [None, None, ('MEETING_TABLE', 0), None, None]),
                       ([P.meet_w, P.east], ['MEETING_WIDTH'])],
         bottom=[([P.meet_w, q[1], s[0], s[1], P.east], [None, None, ('SIDEBOARD', 0), None])],
         left=[([P.meet_n, n, t[2], t[3], b, P.south], [None, None, ('MEETING_TABLE', 1), None, None])],
         right=[([P.meet_n, s[2], P.south], [None, ('SIDEBOARD', 1)]), ([P.meet_n, P.south], ['MEETING_DEPTH'])])
    v.chain('y', v.X(s[0] + 12), [b, s[2]])
    v.chain('y', v.X(P.meet_w + 62), [P.meet_n, P.tv_n, P.south], [None, 'TV_WALL'])


def pages(pictures, only=None):
    west, east = big_parts()
    f = S.GLASS_FRAME[1] / 2
    units = ', '.join(n for n, _ in S.KITCHEN_UNITS)
    rooms = (
        ('Big office', 'big', (0, P.glass_x + f, P.big_n, P.south), west, big_sizes, DESK_NOTE + AIR_NOTE),
        ('Kitchen part', 'kitchen', (P.glass_x - f, P.kitchen, P.big_n, P.south), east, kitchen_sizes,
         (f'Kitchen from the hallway end: {units}.', 'No wall cabinets.', f'Tiles up to ({S.KITCHEN_TILES[0]}) from the kitchen wall.')),
        ('Small office', 'small', P.rooms['Small office'], area('Small office'), small_sizes, DESK_NOTE + AIR_NOTE),
        ('Office for three', 'three', P.rooms['Office for three'], area('Office for three'), three_sizes, DESK_NOTE + AIR_NOTE),
        ('Meeting room', 'meeting', P.rooms['Meeting room'], area('Meeting room'), meeting_sizes,
         (f'The lower edge of the TV is {number(S.TV_BOTTOM, sure("TV_BOTTOM"))} above the floor.',
          f'The table can be made longer, up to {S.MEETING_TABLE_OPEN}.',
          f'Oak slats behind the TV, floor to ceiling, {number(S.SLATS[1] + S.SLATS[3])} deep.')),
    )
    out = [] if only else [whole_page(pictures)]
    for n, (title, room, rect, m2, sizes, notes) in enumerate(rooms, 2):
        if only in (None, room):
            out.append(room_page(n, title, room, rect, m2, pictures, sizes, notes))
    return out


def camera():
    """A camera for small pictures of the model. The logo stays out of the drawings."""
    for ob in bpy.data.objects:
        if ob.name.startswith('Logo'):
            ob.hide_render = True
    s = bpy.context.scene
    cam = bpy.data.cameras.new('Drawings')
    cam.sensor_width, cam.lens = 36, 42.5
    s.camera = bpy.data.objects.new('Drawings', cam)
    s.collection.objects.link(s.camera)
    r = s.render
    r.engine, s.eevee.taa_render_samples = 'BLENDER_EEVEE', 32
    r.resolution_x, r.resolution_y = 1240, 680
    r.image_settings.file_format, r.image_settings.quality = 'JPEG', 88
    for name in dir(r):                                          # no dates or names inside the pictures
        if name.startswith('use_stamp'):
            setattr(r, name, False)


def shot(folder, eye, target):
    """One picture of the model: (jpeg, width, height)."""
    s = bpy.context.scene
    eye, target = Vector(eye), Vector(target)
    s.camera.location, s.camera.rotation_euler = eye, (target - eye).to_track_quat('-Z', 'Y').to_euler()
    s.render.filepath = os.path.join(folder, 'shot.jpg')
    bpy.ops.render.render(write_still=True)
    with open(s.render.filepath, 'rb') as f:
        return f.read(), s.render.resolution_x, s.render.resolution_y


def film(path, room, group, dx, dy, steps=16):
    """A PDF with the page of one room again and again, while a group of furniture comes from dx, dy (cm on the
    plan) beside its place. The last page is the same as in office.pdf. For show.side_by_side()."""
    view = next(v[1:] for v in L.VIEWS if v[0] == room)
    obs = L.everything()
    camera()
    moved = [(i, ob, i.x, i.y, ob.location.copy()) for i, ob in zip(L.ITEMS, obs) if i.room == room and i.group == group]
    out = []
    with tempfile.TemporaryDirectory() as folder:
        for n in range(steps):
            k = 1 - n / (steps - 1)
            for i, ob, x, y, at in moved:
                i.x, i.y = x + dx * k, y + dy * k
                ob.location = at.x + dx * k / 100, at.y - dy * k / 100, at.z
            out += pages({room: shot(folder, *view)}, room)
    write(path, out, 'Film')


def main():
    bad = L.check()
    if bad:
        raise ValueError(bad)
    L.everything()
    camera()
    with tempfile.TemporaryDirectory() as folder:
        pictures = {name: shot(folder, eye, target) for name, eye, target in (*L.VIEWS, ('whole', *L.WHOLE))}
    path = os.path.join(ROOT, 'drawings', 'office.pdf')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    write(path, pages(pictures), 'Office, plan and rooms')
    print('SAVED', path, os.path.getsize(path) // 1024, 'KB')


if __name__ == '__main__':
    main()
