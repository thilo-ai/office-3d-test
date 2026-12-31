"""Where each piece of furniture stands. Plan coordinates in cm like in plan.py: x east, y SOUTH.

turned 0 means that the front of the piece looks to the south, 90 east, 180 north, -90 west.
"""
import math
from dataclasses import dataclass
from . import catalogue as C, furniture as F, materials as M, plan as P, sizes as S


@dataclass
class Item:
    piece: str
    room: str
    group: str                   # pieces of one group come together; 'table/north' belongs to 'table'
    x: float
    y: float
    turned: float = 0
    z: float = 0


ITEMS = []


def add(*a, **k):
    ITEMS.append(Item(*a, **k))
    return ITEMS[-1]


def beside(base, piece, right, back, turned=0, z=0, group=None):
    """A piece placed as seen from another one: 'right' and 'back' for someone who looks at its front."""
    a = math.radians(base.turned)
    return add(piece, base.room, group or base.group, base.x + right * math.cos(a) - back * math.sin(a),
               base.y - right * math.sin(a) - back * math.cos(a), base.turned + turned, z)


# ---- big office: six small desks, two rows of three, face to face -----------
# In the middle between the terrace door and the short wall, and between the north and the south wall.
DESK = S.DESK_WIDTHS[1], S.DESK_TOP_DEPTH + S.DESK_EXTENSION
_x, _y = S.SHORT_WALL_FROM_WEST / 2, (P.big_n + P.south) / 2
_turns = (9, -14, 6, -7, 12, -10)                            # nobody leaves a chair perfectly straight
for _row, (_side, _turned) in enumerate(((-1, 180), (1, 0))):
    for _i in range(3):
        _n = _row * 3 + _i
        _desk = add('desk 120', 'big', f'desk {_n + 1}', _x + (_i - 1) * (DESK[0] + S.DESK_GAP),
                    _y + _side * (DESK[1] + S.DESK_GAP) / 2, _turned)
        beside(_desk, 'office chair', 0, -(DESK[1] / 2 + S.CHAIR_FROM_DESK), 180 + _turns[_n])

# ---- kitchen part: kitchen at the vent block, fridge at the short wall, bar table in between -----
_kw, _kd, _kh = S.KITCHEN
_kitchen = add('kitchen', 'kitchen', 'kitchen', P.kitchen - _kd / 2, P.south - S.VENT_BLOCK[1] - _kw / 2, -90)
beside(_kitchen, 'tap', *F.tap_place()[:2], z=_kh)
beside(_kitchen, 'hood', *F.hood_place()[:2])
add('fridge', 'kitchen', 'fridge', S.SHORT_WALL_FROM_WEST + S.SHORT_WALL[0] + S.FRIDGE_FROM_SHORT_WALL + S.FRIDGE[0] / 2,
    P.south - 1 - S.FRIDGE[1] / 2, 180)
_bar = add('bar table', 'kitchen', 'bar', S.BAR_TABLE_AT[0], P.big_n + S.BAR_TABLE_AT[1], 90)
for _i, (_side, _along) in enumerate(((-1, -1), (-1, 1), (1, -1), (1, 1))):
    beside(_bar, 'bar stool', _along * S.BAR_STOOL_STEP / 2, _side * S.BAR_STOOL_FROM_MIDDLE,
           (180 if _side < 0 else 0) + (4, -6, -5, 7)[_i], group='bar/stools')

# ---- small office: two large desks face to face, their ends at the long outer wall ----------------
LARGE = S.DESK_WIDTHS[0], DESK[1]


def large_desk(room, n, x, y, turned, chair):
    beside(add('desk 140', room, f'desk {n}', x, y, turned), 'office chair', 0, -(LARGE[1] / 2 + S.CHAIR_FROM_DESK), 180 + chair)


for _n, _side in ((7, -1), (8, 1)):
    large_desk('small', _n, S.SMALL_OFFICE_DESKS_AT + _side * (LARGE[1] + S.DESK_GAP) / 2,
               S.DESK_FROM_WALL + LARGE[0] / 2, _side * 90, _side * -8)

# ---- office for three: one desk at the hallway wall beside the door, two at the meeting room wall --
large_desk('three', 9, P.three_w + S.DESK_FROM_WALL + LARGE[1] / 2,
           S.THREE_DEPTH - S.THREE_DOOR - S.DESK_FROM_DOOR - LARGE[0] / 2, 90, 9)
for _n in (0, 1):
    large_desk('three', 10 + _n, P.east - S.DESKS_FROM_WINDOW - LARGE[0] / 2 - (1 - _n) * (LARGE[0] + S.DESK_GAP),
               S.THREE_DEPTH - S.DESK_FROM_WALL - LARGE[1] / 2, 180, (-10, 7)[_n])

# ---- meeting room: sideboard in the corner by the window, TV opposite the window --------------------
_side_n = P.south - S.SIDEBOARD[1]                           # front of the sideboard
_table = add('meeting table', 'meeting', 'table', (P.meet_w + P.east) / 2,
             (P.meet_n + _side_n) / 2 - S.MEETING_TABLE_UP, 0)
for _i in (-1, 0, 1):
    beside(_table, 'meeting chair', _i * S.MEETING_CHAIR_STEP, S.MEETING_CHAIR_SIDE, 0, group='table/north')
for _i in (-1, 0, 1):
    beside(_table, 'meeting chair', _i * S.MEETING_CHAIR_STEP, -S.MEETING_CHAIR_SIDE, 180, group='table/south')
beside(_table, 'meeting chair', -S.MEETING_CHAIR_END, 0, 90, group='table/ends')
beside(_table, 'meeting chair', S.MEETING_CHAIR_END, 0, -90, group='table/ends')
_slats = S.SLATS[1] + S.SLATS[3]                             # thickness of the slats behind the TV
add('tv', 'meeting', 'tv', P.meet_w + _slats + S.TV[1] / 2, (P.tv_n + _side_n) / 2, 90, S.TV_BOTTOM)
add('sideboard', 'meeting', 'sideboard', P.east - S.SIDEBOARD_FROM_WINDOW_WALL - S.SIDEBOARD[0] / 2,
    P.south - S.SIDEBOARD[1] / 2, 180)

# ---- plants: only in corners where nobody walks, and not in front of a radiator ---------------------
PLANTS = {'rubber plant': S.RUBBER_PLANT[0], 'snake plant': S.SNAKE_PLANT[0]}


def plant(piece, room, wall_x, side_x, wall_y, side_y, turned=0):
    """In the corner of two walls. side: +1 when the room is to the east or south of the wall, else -1."""
    off = PLANTS[piece] / 2 + S.PLANT_FROM_WALL
    add(piece, room, 'plant', wall_x + side_x * off, wall_y + side_y * off, turned)


plant('snake plant', 'big', S.SHORT_WALL_FROM_WEST, -1, P.south, -1)
plant('rubber plant', 'small', S.SMALL_WIDTH, -1, 0, 1)
plant('rubber plant', 'three', P.east, -1, 0, 1, 90)
plant('snake plant', 'meeting', P.meet_w + _slats, 1, P.south, -1, 90)

# ---- radiators and air conditioners, where the plan shows them --------------------------------------
_ROOMS = {'big': 'Big office', 'small': 'Small office', 'three': 'Office for three'}


def on_wall(piece, room, side, start, long, deep, z=0):
    """A piece flat on a wall. start: from the west or north end of the room."""
    x0, x1, y0, y1 = P.rooms[_ROOMS[room]]
    along, off = start + long / 2, deep / 2
    x, y, turned = {'north': (x0 + along, y0 + off, 0), 'south': (x0 + along, y1 - off, 180), 'east': (x1 - off, y0 + along, -90)}[side]
    add(piece, room, piece.rsplit(' ', 1)[0] + ' ' + side, x, y, turned, z)


for _room, _wall, _start, _long in S.RADIATORS:
    on_wall(f'radiator {_long}', _room, _wall, _start, _long, S.RADIATOR[0])
for _room, _wall, _start, _long in S.AIR_CONDITIONERS:
    on_wall(f'air conditioner {_long}', _room, _wall, _start, _long, S.AIR_CONDITIONER[0], S.CEILING - S.AIR_CONDITIONER[2] - S.AIR_CONDITIONER[1])

# ---- how to look at the rooms ----------------------------------------------
LENS = 85


def above(x, y, far, side=0, steep=68):
    """Eye and target in metres, for a look down into a room over the wall in front of it."""
    a, up = math.radians(side), math.radians(steep)
    return ((x + far * math.sin(a) * math.cos(up), y - far * math.cos(a) * math.cos(up), 0.4 + far * math.sin(up)),
            (x, y, 0.4))


VIEWS = [('big', *above(3.3, -4.2, 11.4, -8)), ('kitchen', *above(6.35, -4.35, 10.4, -152, 60)),
         ('small', *above(2.35, -1.05, 8.6, -8, 68)), ('three', *above(13.2, -1.5, 9.8, 162, 67)),
         ('meeting', *above(13.4, -4.65, 9.8, 156, 62))]
WHOLE = above(6.75, -3.05, 24.5, -2, 80)
PLANT_VIEWS = {'big': above(3.9, -4.9, 7.5, -150, 62), 'small': VIEWS[2][1:], 'three': above(13.6, -1.3, 8.6, -14, 66)}
GLASS_VIEW = above(4.35, -4.0, 12.0, 34, 58)


def groups(room):
    names = list(dict.fromkeys(i.group for i in ITEMS if i.room == room))
    return [[i for i in ITEMS if i.room == room and i.group == n] for n in names]


def put(item):
    if item.piece == 'sideboard':
        C.niche_light(item.x, -item.y, item.turned)
    ob = C.place(item.piece, item.x, -item.y, item.z, item.turned)
    if item.piece.startswith('desk'):                            # every desk shows other files on its monitors
        n = [i for i in ITEMS if i.piece.startswith('desk')].index(item)
        for slot in ob.material_slots:
            for k, name in enumerate(('screen code', 'screen plan')):
                if slot.material.name == name:
                    slot.link = 'OBJECT'
                    slot.material = M.get(f'screen code {(2 * n + k) % 6 + 1}')
    return ob


# ---- check -----------------------------------------------------------------
FOOTPRINT = {'desk 120': DESK, 'desk 140': LARGE, 'office chair': S.OFFICE_CHAIR[:2], 'kitchen': S.KITCHEN[:2],
             'fridge': S.FRIDGE[:2], 'bar table': S.BAR_TABLE[:2], 'bar stool': S.BAR_STOOL[:2],
             'meeting table': S.MEETING_TABLE[:2], 'meeting chair': S.MEETING_CHAIR[:2], 'sideboard': S.SIDEBOARD[:2],
             **{k: (v, v) for k, v in PLANTS.items()}, **{f'radiator {r[3]}': (r[3], S.RADIATOR[0]) for r in S.RADIATORS}}


def box(item):
    """The space a piece needs on the floor: x0, x1, y0, y1. A slightly turned chair counts as straight."""
    w, d = FOOTPRINT[item.piece]
    if round(item.turned / 90) % 2:
        w, d = d, w
    return item.x - w / 2, item.x + w / 2, item.y - d / 2, item.y + d / 2


def check():
    """Finds pieces that stand in a wall, in an open door or in each other."""
    hit = lambda a, b, e=0.05: a[0] < b[1] - e and b[0] < a[1] - e and a[2] < b[3] - e and b[2] < a[3] - e
    blocked = []
    for w in P.walls:
        at = w.x0 if w.along_x else w.y0
        for start, end in [(o.a0, o.a1) for o in sorted(w.openings, key=lambda o: o.a0)] + [(w.x1 if w.along_x else w.y1, 0)]:
            blocked.append((w.name, (at, start, w.y0, w.y1) if w.along_x else (w.x0, w.x1, at, start)))
            at = end
    for d in P.doors:
        w, o = d.wall, d.opening
        leaf = o.a1 - o.a0 - 2 * d.frame
        lo, hi = (w.y0, w.y1) if w.along_x else (w.x0, w.x1)
        p, q = (hi, hi + leaf) if d.swing > 0 else (lo - leaf, lo)
        blocked.append((d.name, (o.a0, o.a1, p, q) if w.along_x else (p, q, o.a0, o.a1)))
    f = S.GLASS_FRAME[1] / 2
    blocked.append(('Glass wall', (P.glass_x - f, P.glass_x + f, P.glass_door.a1, P.glass_s)))
    blocked.append(('Way through the sliding door', (P.glass_x - 60, P.glass_x + 60, P.glass_door.a0, P.glass_door.a1)))
    leaf = P.glass_x + S.GLASS_FRAME[1] / 2, P.glass_x + S.GLASS_FRAME[1] / 2 + 8
    blocked.append(('Sliding door, wide open', (*leaf, P.glass_door.a0, P.glass_door.a1 + S.GLASS_DOOR_LEAF)))
    bad, floor = [], [i for i in ITEMS if i.piece in FOOTPRINT]    # the others hang or stand on something
    for k, i in enumerate(floor):
        bad += [f'{i.piece} at {i.x:.0f}, {i.y:.0f} stands in: {n}' for n, b in blocked if hit(box(i), b)]
        for j in floor[k + 1:]:
            if hit(box(i), box(j)) and i.group.split('/')[0] != j.group.split('/')[0]:   # a chair is partly under its table
                bad.append(f'{i.piece} at {i.x:.0f}, {i.y:.0f} touches {j.piece} at {j.x:.0f}, {j.y:.0f}')
    return bad


def everything():
    """The whole office with its furniture at once, for pictures without a window. Gives back the pieces, like ITEMS."""
    from . import build as B, real
    B.everything()
    list(B.glass_wall())
    real.details()
    return [put(i) for i in ITEMS]
