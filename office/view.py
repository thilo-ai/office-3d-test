"""Moves the 3D view of the open window. It never reads where the view is now, people may turn it."""
import math
import time
import bpy
from mathutils import Vector

last = None                      # where our own code left the view
FRAME = 0.01                     # pause between two pictures of a movement, so the window draws as often as it can


def clock(seconds):
    """Goes from 0 to 1 in this time, by the real clock. A slow picture skips ahead, it never slows a movement.

    for k in clock(2.0):
        ...put things where they are at k...
        yield FRAME
    """
    start = time.time()
    k = 0.0
    while k < 1:
        k = min(1.0, (time.time() - start) / seconds)
        yield k


def space():
    areas = [a for a in bpy.context.window_manager.windows[0].screen.areas if a.type == 'VIEW_3D']
    return max(areas, key=lambda a: a.width * a.height).spaces.active


def plain_look():
    """Real light on plain colours, no grid and no helpers. The light itself is in build.light()."""
    sp = space()
    sh = sp.shading
    sh.type = 'MATERIAL'
    sh.use_scene_lights = sh.use_scene_world = True
    ov = sp.overlay
    ov.show_floor = ov.show_axis_x = ov.show_axis_y = ov.show_relationship_lines = False
    ov.show_outline_selected = ov.show_object_origins = ov.show_extras = ov.show_text = False
    sp.lens = 50


def put(eye, target):
    global last
    eye, target = Vector(eye), Vector(target)
    r = space().region_3d
    r.view_perspective = 'PERSP'
    r.view_rotation = (target - eye).to_track_quat('-Z', 'Y')     # keeps the horizon level
    r.view_location = target
    r.view_distance = (eye - target).length
    last = (eye, target)


def _around(v):
    """Distance, side angle and height angle of the eye as seen from the target."""
    return v.length, math.atan2(v.x, -v.y), math.asin(v.z / v.length)


def move(eye, target, seconds=2.0, start=None, lens=None):
    """Generator: a smooth way from the last place to the new one. The eye travels around the target in a
    curve, so the picture never flips over when the new place is on the other side. lens: change to this one on the way."""
    lens0 = space().lens if lens else None
    e0, t0 = start or last or (Vector(eye), Vector(target))
    e0, t0, e1, t1 = map(Vector, (e0, t0, eye, target))
    a, b = _around(e0 - t0), _around(e1 - t1)
    turn = (b[1] - a[1] + math.pi) % (2 * math.pi) - math.pi     # the short way around
    for k in clock(seconds):
        k = k * k * (3 - 2 * k)
        far, side, up = a[0] + (b[0] - a[0]) * k, a[1] + turn * k, a[2] + (b[2] - a[2]) * k
        middle = t0.lerp(t1, k)
        if lens:
            space().lens = lens0 + (lens - lens0) * k
        put(middle + far * Vector((math.sin(side) * math.cos(up), -math.cos(side) * math.cos(up), math.sin(up))), middle)
        yield FRAME
