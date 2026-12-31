"""Turns the sizes into walls, openings, doors and windows. Plain Python, no Blender.

Plan coordinates in cm: x to the east, y to the SOUTH, z up. The zero point is the north-west inner
corner of the small office. A wall thickness that is only approximate takes up the small differences
between the measured rooms, so the rooms themselves keep their written sizes.
"""
from dataclasses import dataclass, field
from . import sizes as S


@dataclass
class Opening:
    a0: float                 # along the wall: x for a wall that runs east-west, else y
    a1: float
    z0: float
    z1: float


@dataclass
class Wall:
    name: str
    x0: float
    x1: float
    y0: float
    y1: float
    openings: list = field(default_factory=list)
    top: float = S.CEILING

    @property
    def along_x(self):
        return self.x1 - self.x0 >= self.y1 - self.y0


@dataclass
class Door:
    name: str
    wall: Wall
    opening: Opening
    frame: float              # width of the frame on each side
    hinge: str                # 'low' or 'high' end of the opening
    swing: int                # -1 opens to the north or west, +1 to the south or east
    is_open: bool = True


@dataclass
class Window:
    name: str
    wall: Wall
    opening: Opening
    panes: int = 2


# ---- lines -----------------------------------------------------------------
# north to south
big_n = S.SMALL_DEPTH + S.INNER_WALL                       # north face of the big office
south = big_n + S.BIG_DEPTH                                # inner face of the south wall
meet_n = south - S.MEETING_DEPTH
hall_s = S.THREE_DEPTH                                     # south side of the hallway
hall_n = hall_s - S.HALLWAY_WIDTH
stub_s = south - S.VENT_BLOCK[1] - S.KITCHEN_WALL
tv_n = south - S.TV_WALL                                   # north end of the TV wall
bath2_n = tv_n + S.INNER_WALL
store_s = meet_n + S.STORAGE_DEPTH
wc_n = S.SMALL_DEPTH - S.WC_DEPTH
# west to east
wc_w = S.SMALL_WIDTH + S.INNER_WALL
wc_e = wc_w + S.WC_WIDTH
hall_w = sum(S.BIG_NORTH_WALL)                             # east face of the WC wall
kitchen = S.BIG_WIDTH
bath_w = kitchen + S.INNER_WALL
bath_e = bath_w + S.BATH_WIDTH
three_w = bath_e + S.INNER_WALL
east = three_w + S.THREE_WIDTH
meet_w = east - S.MEETING_WIDTH
stub_w = kitchen - S.KITCHEN_STUB
store_e = bath_w + S.STORAGE_WIDTH
terr_e = -S.WEST_WALL
terr_w = terr_e - S.TERRACE_DEPTH
out_w = terr_w - S.TERRACE_PIER[0]
out_e = east + S.EAST_WALL

walls, doors, windows = [], [], []


def wall(name, x0, x1, y0, y1, *openings, **kw):
    w = Wall(name, x0, x1, y0, y1, list(openings), **kw)
    walls.append(w)
    return w


def gap(start, width, z0=0, z1=S.DOOR_TOP):
    return Opening(start, start + width, z0, z1)


# ---- outer walls -----------------------------------------------------------
o_entrance = gap(hall_w + S.ENTRANCE_DOOR[0], S.ENTRANCE_DOOR[1])
o_small = gap(S.SMALL_TERRACE_DOOR[0], S.SMALL_TERRACE_DOOR[1], 0, S.SMALL_TERRACE_DOOR_TOP)
o_big = gap(big_n + S.BIG_TERRACE_DOOR[0], S.BIG_TERRACE_DOOR[1], 0, S.BIG_TERRACE_DOOR_TOP)
_top = S.WINDOW_SILL + S.WINDOW_HEIGHT
o_three = gap(S.THREE_WINDOW[0], S.THREE_WINDOW[1], S.WINDOW_SILL, _top)
o_meet = gap(meet_n + S.MEETING_WINDOW[0], S.MEETING_WINDOW[1], S.WINDOW_SILL, _top)

w_north = wall('North wall', out_w, out_e, -S.LONG_WALL, 0, o_entrance)
w_east = wall('East wall', east, out_e, 0, south, o_three, o_meet)
w_south = wall('South wall', out_w, out_e, south, south + S.LONG_WALL)
w_west = wall('West wall', terr_e, 0, 0, south, o_small, o_big)

# ---- small office, WC ------------------------------------------------------
o_small_door = gap(S.BIG_NORTH_WALL[0], S.BIG_NORTH_WALL[1])
o_wc = gap(S.SMALL_DEPTH - S.WC_DOOR[1] - S.WC_DOOR[0], S.WC_DOOR[0])
w_small_big = wall('Wall small office - big office', 0, hall_w, S.SMALL_DEPTH, big_n, o_small_door)
wall('Wall small office - WC', S.SMALL_WIDTH, wc_w, 0, S.SMALL_DEPTH)
wall('WC shaft', wc_w, wc_e, wc_n - S.THIN_WALL, wc_n)
w_wc = wall('Wall WC - hallway', wc_e, hall_w, 0, S.SMALL_DEPTH, o_wc)

# ---- bathroom 1, hallway, office for three ---------------------------------
o_bath1 = gap(bath_w + S.BATH_1_DOOR[0], S.BATH_1_DOOR[1])
o_three_door = gap(S.THREE_DEPTH - S.THREE_DOOR, S.THREE_DOOR)
o_passage = gap(store_e + S.INNER_WALL + S.PASSAGE_DOOR[0], S.PASSAGE_DOOR[1])
_sw, _sd = S.BATH_1_SHAFT
wall('Wall hallway - bathroom 1, west', kitchen, bath_w, 0, S.BATH_1_DEPTH)
w_bath1 = wall('Wall hallway - bathroom 1', stub_w, bath_e, S.BATH_1_DEPTH, hall_n, o_bath1)
wall('Bathroom 1 shaft, front', bath_w, bath_w + _sw, _sd - S.INNER_WALL, _sd)
wall('Bathroom 1 shaft, side', bath_w + _sw - S.INNER_WALL, bath_w + _sw, 0, _sd - S.INNER_WALL)
w_three = wall('Wall hallway - office for three', bath_e, three_w, 0, S.THREE_DEPTH, o_three_door)
w_mid = wall('Wall office for three - meeting room', store_e, east, hall_s, meet_n, o_passage)

# ---- kitchen, storage, bathroom 2, meeting room ----------------------------
o_bath2 = gap(bath_w + S.BATH_2_DOOR[0], S.BATH_2_DOOR[1])
o_meeting = gap(meet_n, tv_n - meet_n)
wall('Kitchen stub', stub_w, bath_w, stub_s - S.INNER_WALL, stub_s)
wall('Kitchen wall', kitchen, bath_w, stub_s, south)
wall('Vent block', kitchen - S.VENT_BLOCK[0], kitchen, south - S.VENT_BLOCK[1], south)
wall('Short wall', S.SHORT_WALL_FROM_WEST, S.SHORT_WALL_FROM_WEST + S.SHORT_WALL[0],
     south - S.SHORT_WALL[1], south)
wall('Storage, side', store_e, store_e + S.INNER_WALL, meet_n, tv_n)
wall('Storage, back', bath_w, store_e, store_s, store_s + S.INNER_WALL)
w_bath2 = wall('Wall bathroom 2', bath_w, bath_e, tv_n, bath2_n, o_bath2)
w_tv = wall('TV wall', bath_e, meet_w, meet_n, south, o_meeting)

# ---- terrace ---------------------------------------------------------------
_pw, _pl = S.TERRACE_PIER
_cw, _cl = S.TERRACE_COLUMN
_rail = terr_w - _pw / 2                                   # middle line of the railing
wall('Terrace pier', out_w, terr_w, south - _pl, south)
wall('Terrace column', _rail, _rail + _cw, S.TERRACE_COLUMN_FROM_NORTH, S.TERRACE_COLUMN_FROM_NORTH + _cl)
railing = Wall('Terrace railing', _rail - S.RAILING, _rail, 0, south - _pl, top=S.RAILING_HEIGHT)

# ---- doors and windows -----------------------------------------------------
_measured = (S.BIG_NORTH_WALL[1] - S.DOOR_CLEAR) / 2
_measured3 = (S.THREE_DOOR - S.DOOR_CLEAR) / 2
doors += [
    Door('Entrance door', w_north, o_entrance, S.DOOR_FRAME, 'high', +1, is_open=False),
    Door('Door small office', w_small_big, o_small_door, _measured, 'high', -1),
    Door('Door WC', w_wc, o_wc, S.DOOR_FRAME, 'low', -1),
    Door('Door bathroom 1', w_bath1, o_bath1, S.DOOR_FRAME, 'low', -1),
    Door('Door office for three', w_three, o_three_door, _measured3, 'high', +1),
    Door('Door passage', w_mid, o_passage, S.DOOR_FRAME, 'low', +1),
    Door('Door bathroom 2', w_bath2, o_bath2, S.DOOR_FRAME, 'low', +1),
]
windows += [
    Window('Terrace door small office', w_west, o_small),
    Window('Terrace door big office', w_west, o_big),
    Window('Window office for three', w_east, o_three),
    Window('Window meeting room', w_east, o_meet),
]

# ---- glass wall: a frame in the middle line of the short wall ----------------
glass_x = S.SHORT_WALL_FROM_WEST + S.SHORT_WALL[0] / 2
glass_n, glass_s = big_n, south - S.SHORT_WALL[1]
glass_door = Opening(glass_n + S.GLASS_FRAME[0], glass_n + S.GLASS_FRAME[0] + S.GLASS_DOOR, 0, S.DOOR_TOP)

# ---- floors and rooms ------------------------------------------------------
inner_floor = (terr_e, out_e, -S.LONG_WALL, south + S.LONG_WALL)
terrace_floor = (out_w, terr_e, -S.LONG_WALL, south + S.LONG_WALL)
rooms = {                                                  # x0, x1, y0, y1 of the clear space
    'Small office': (0, S.SMALL_WIDTH, 0, S.SMALL_DEPTH),
    'Big office': (0, kitchen, big_n, south),
    'Office for three': (three_w, east, 0, S.THREE_DEPTH),
    'Meeting room': (meet_w, east, meet_n, south),
    'WC': (wc_w, wc_e, wc_n, S.SMALL_DEPTH),
    'Bathroom 1': (bath_w, bath_e, 0, S.BATH_1_DEPTH),
    'Bathroom 2': (bath_w, bath_e, bath2_n, south),
    'Storage': (bath_w, store_e, meet_n, store_s),
}
