"""A walk through the office at eye level: entrance, kitchen, glass door, along the desks and back, meeting room, and a look
back at the TV.

Blender -b --factory-startup -P office/walk.py -- <folder> [width] [samples] [pictures per second] [first] [last]
calculates the film, one picture after another: <folder>/0000.jpg, ... Pictures that are there already are left out.
The same path moves the view of the open window, see show.walk().
"""
import math
import os
import sys
import time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from office import layout as L, plan as P, sizes as S

LENS, SHIFT = 20, -0.07              # wide like in the pictures; the camera stays level and looks a little down
STEP = 0.02                          # seconds between two places of the finished path
SOFT = 0.42, 0.65                    # seconds: how round the corners of the way are, how softly the head turns

_door = (P.glass_door.a0 + P.glass_door.a1) / 2                      # middle of the glass door
_aisle = P.big_n + 38                                                # between the chairs and the small office
_hall = (P.hall_n + P.hall_s) / 2 + 4
_pass = (P.o_passage.a0 + P.o_passage.a1) / 2
_table = next(i for i in L.ITEMS if i.piece == 'meeting table')
_tv = next(i for i in L.ITEMS if i.piece == 'tv')
_in = (P.meet_n + P.tv_n) / 2                                        # middle of the entrance of the meeting room

DESKS = 1.15, 6350, 10               # light of a place like in pictures.py: exposure, kelvin, tint
HALL = 2.0, 5500, 8
MEETING = 1.6, 6350, 13
# where we walk, where we look (cm on the plan), extra seconds to get there, light
KEYS = [
    ((P.hall_w + 66, 42), (P.hall_w + 55, 560), 0, HALL),
    ((P.hall_w + 66, 42), (P.hall_w + 55, 560), 0.5, HALL),
    ((P.hall_w + 52, 175), (P.hall_w + 40, 560), 0, HALL),           # the kitchen in front of us
    ((P.hall_w - 5, _door - 6), (330, 420), 0.5, HALL),
    ((P.glass_x, _door), (150, 390), 0, (1.6, 5900, 9)),             # through the glass door
    ((330, _aisle), (60, 400), 0, DESKS),
    ((100, _aisle), (-60, 420), 0, DESKS),
    ((66, _aisle + 8), (S.LOGO_AT[0] + 10, P.south), 2.0, DESKS),    # around, over the desks to the logo
    ((96, _aisle), (500, 420), 1.6, DESKS),
    ((330, _aisle), (760, 380), 0, DESKS),
    ((P.glass_x, _door), (860, _hall + 30), 0, (1.6, 5900, 9)),
    ((P.hall_w + 40, _hall), (P.three_w, _hall), 0, HALL),
    ((_pass - 45, _hall), (P.three_w + 60, _hall + 12), 0, HALL),
    ((_pass, (P.hall_s + P.meet_n) / 2 - 8), (_pass + 130, 420), 0.9, HALL),
    ((_pass + 40, _in - 6), (_table.x, _table.y - 10), 0.2, (1.8, 6000, 11)),
    ((P.meet_w + 34, _in - 12), (_table.x + 60, _table.y + 8), 0, MEETING),
    ((P.meet_w + 40, _in - 14), (_table.x + 90, _table.y + 14), 0.6, MEETING),
    ((P.meet_w + 122, _in - 24), (P.meet_w + 30, _tv.y - 9), 2.65, MEETING),          # around, back to the TV and the slats
    ((P.meet_w + 122, _in - 24), (P.meet_w + 30, _tv.y - 9), 2.4, MEETING),
]
DOOR = 235, 95                       # the glass door begins to open when we are this far away, and is open at this distance


def _soften(values, seconds):
    """Rounds the corners of a line: every value becomes the average of its neighbours in time."""
    n = int(3 * seconds / STEP)
    weights = [math.exp(-(i * STEP / seconds) ** 2 / 2) for i in range(-n, n + 1)]
    whole, last = sum(weights), len(values) - 1
    return [sum(w * values[min(last, max(0, i + k))] for k, w in enumerate(weights, -n)) / whole for i in range(len(values))]


def _path():
    """Rows of x, y, heading, exposure, kelvin, tint, one every STEP seconds. Heading: 0 east, 90 north."""
    away = [math.dist(a[0], b[0]) for a, b in zip(KEYS, KEYS[1:])]
    speed = sum(away) / (S.WALK_SECONDS - sum(k[2] for k in KEYS))
    times, rows = [0.0], []
    for (at, look, extra, light), far in zip(KEYS, [0] + away):
        if rows:
            times.append(times[-1] + far / speed + extra)
        turn = math.degrees(math.atan2(at[1] - look[1], look[0] - at[0]))
        if rows:
            turn = rows[-1][2] + (turn - rows[-1][2] + 180) % 360 - 180          # the short way around
        rows.append((*at, turn, *light))
    line, k = [], 0
    for i in range(round(S.WALK_SECONDS / STEP) + 1):
        while k < len(times) - 2 and i * STEP > times[k + 1]:
            k += 1
        part = min(1, (i * STEP - times[k]) / (times[k + 1] - times[k]))
        line.append([a + (b - a) * part for a, b in zip(rows[k], rows[k + 1])])
    columns = list(zip(*line))
    return list(zip(*(_soften(c, SOFT[0] if n < 2 else SOFT[1]) for n, c in enumerate(columns)))), speed


PATH, SPEED = _path()
_through = min(range(len(PATH) // 2), key=lambda i: abs(PATH[i][0] - P.glass_x))    # the first time in the glass door


def at(seconds):
    """Where we are at this moment: x, y, heading, exposure, kelvin, tint."""
    q = min(max(seconds / STEP, 0), len(PATH) - 1.001)
    i = int(q)
    return [a + (b - a) * (q - i) for a, b in zip(PATH[i], PATH[i + 1])]


def door(seconds):
    """How far the glass door is open, 0 to 1. It stays open for the way back."""
    if seconds / STEP >= _through:
        return 1.0
    x, y = at(seconds)[:2]
    k = (DOOR[0] - math.dist((x, y), (P.glass_x, _door))) / (DOOR[0] - DOOR[1])
    k = min(1, max(0, k))
    return k * k * (3 - 2 * k)


def slide(leaf, seconds):
    leaf.location.y = leaf['closed'] - S.GLASS_DOOR / 100 * door(seconds)


def eye_target(seconds, down=0.13):
    """For the view of the window, in metres."""
    x, y, turn = at(seconds)[:3]
    a, eye = math.radians(turn), (x / 100, -y / 100, S.EYE_HEIGHT / 100)
    return eye, (eye[0] + math.cos(a), eye[1] + math.sin(a), eye[2] - down)


def scene(width, samples):
    """The office with daylight and park, ready for film()."""
    import bpy
    from office import park, pictures, real
    L.everything()
    real.carpet().hide_render = True
    real.daylight()
    park.plant_park()
    pictures.setup(width, samples)
    s = bpy.context.scene
    s.render.use_persistent_data = True                      # the office stays on the graphics chip between two pictures
    for ob in bpy.data.collections['Ceiling'].objects:
        ob.hide_render = False
    s.camera.data.lens, s.camera.data.shift_y = LENS, SHIFT
    s.view_settings.use_white_balance = True


def picture(seconds, path, seed=0):
    import bpy
    s, v = bpy.context.scene, bpy.context.scene.view_settings
    x, y, turn, v.exposure, v.white_balance_temperature, v.white_balance_tint = at(seconds)
    s.camera.location = x / 100, -y / 100, S.EYE_HEIGHT / 100
    s.camera.rotation_euler = math.radians(90), 0, math.radians(turn - 90)
    slide(bpy.data.objects['Sliding door'], seconds)
    s.cycles.seed = seed
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)


def main():
    folder, *rest = sys.argv[sys.argv.index('--') + 1:]
    rest = [int(q) for q in rest]
    width, samples, rate, first, last = rest + [640, 32, 30, 0, 10 ** 6][len(rest):]
    os.makedirs(folder, exist_ok=True)
    scene(width, samples)
    for n in range(first, min(last, S.WALK_SECONDS * rate - 1) + 1):
        path = os.path.join(folder, f'{n:04d}.jpg')
        if not os.path.exists(path):
            t = time.time()
            picture(n / rate, path + '.part.jpg', n)
            os.replace(path + '.part.jpg', path)             # only whole pictures get their name
            print('FRAME', n, round(time.time() - t, 2), 's', flush=True)


if __name__ == '__main__':
    main()
