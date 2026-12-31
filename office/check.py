"""Measures the finished model with rays, like with a laser meter, and compares it with the plan.

Blender -b --factory-startup -P office/check.py
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
from mathutils import Vector
from office import build as B, plan as P, sizes as S

WAY = {'E': (1, 0, 0), 'W': (-1, 0, 0), 'N': (0, 1, 0), 'S': (0, -1, 0), 'U': (0, 0, 1), 'D': (0, 0, -1)}


def ray(x, y, z, way):
    hit, at, *_ = bpy.context.scene.ray_cast(bpy.context.evaluated_depsgraph_get(),
                                             Vector((x, -y, z)) * 0.01, Vector(WAY[way]))
    return (at - Vector((x, -y, z)) * 0.01).length * 100 if hit else float('inf')


def clear(x, y, z, ways):
    return sum(ray(x, y, z, w) for w in ways)


def main():
    B.everything()
    bpy.data.objects['Ceiling'].hide_viewport = False
    for ob in bpy.data.collections['Doors'].objects:         # measure the walls, not the doors
        ob.hide_viewport = True
    for ob in bpy.data.collections['Windows'].objects:
        ob.hide_viewport = True
    bpy.context.view_layer.update()
    mid3, midm = P.three_w + 200, P.meet_w + 200
    rows = [
        ('Small office width', clear(200, 20, 100, 'EW'), S.SMALL_WIDTH),
        ('Small office depth', clear(200, 100, 100, 'NS'), S.SMALL_DEPTH),
        ('Small office height', clear(200, 100, 100, 'UD'), S.CEILING),
        ('Terrace door small office', clear(-10, 100, 100, 'NS'), S.SMALL_TERRACE_DOOR[1]),
        ('Big office width', clear(300, 500, 100, 'E') + 300, S.BIG_WIDTH),
        ('Big office depth', clear(200, 400, 100, 'NS'), S.BIG_DEPTH),
        ('West wall to the short wall', clear(200, 590, 100, 'EW'), S.SHORT_WALL_FROM_WEST),
        ('Short wall length', P.south - (400 + ray(489, 400, 100, 'S')), S.SHORT_WALL[1]),
        ('Terrace door big office', clear(-10, 400, 100, 'NS'), S.BIG_TERRACE_DOOR[1]),
        ('Door small - big office', clear(360, 214, 100, 'EW'), S.BIG_NORTH_WALL[1]),
        ('West wall to this door', 360 - ray(360, 214, 100, 'W'), S.BIG_NORTH_WALL[0]),
        ('Kitchen wall to the vent block', clear(800, 400, 100, 'NS'), S.KITCHEN_WALL),
        ('Vent block depth', P.south - (500 + ray(780, 500, 100, 'S')), S.VENT_BLOCK[1]),
        ('Office for three width', clear(mid3, 20, 100, 'EW'), S.THREE_WIDTH),
        ('Office for three depth', clear(mid3, 100, 100, 'NS'), S.THREE_DEPTH),
        ('Office for three window', clear(P.east + 10, 100, 100, 'NS'), S.THREE_WINDOW[1]),
        ('Window height', clear(P.east + 10, 100, 100, 'UD'), S.WINDOW_HEIGHT),
        ('Office for three door', clear(P.bath_e + 6, 230, 100, 'NS'), S.THREE_DOOR),
        ('Meeting room width', clear(midm, 590, 100, 'EW'), S.MEETING_WIDTH),
        ('Meeting room depth', clear(midm, 450, 100, 'NS'), S.MEETING_DEPTH),
        ('Meeting room window', clear(P.east + 10, 450, 100, 'NS'), S.MEETING_WINDOW[1]),
        ('TV wall', P.south - (350 + ray(P.bath_e + 7, 350, 100, 'S')), S.TV_WALL),
        ('Bathroom 1 width', clear(1000, 100, 100, 'EW'), S.BATH_WIDTH),
        ('Bathroom 1 depth', clear(1050, 100, 100, 'NS'), S.BATH_1_DEPTH),
        ('Bathroom 2 width', clear(1000, 550, 100, 'EW'), S.BATH_WIDTH),
        ('WC width', clear(550, 60, 100, 'EW'), S.WC_WIDTH),
        ('Hallway width', clear(1085, 230, 100, 'NS'), S.HALLWAY_WIDTH),
        ('Terrace depth', clear(-100, 580, 100, 'EW'), S.TERRACE_DEPTH),
    ]
    bad = 0
    for name, got, want in rows:
        ok = abs(got - want) < 0.05
        bad += not ok
        print(f"{'ok ' if ok else 'BAD'} {name:34}{got:8.1f}  plan {want}")
    cut = {'Big office': (S.VENT_BLOCK[0] * S.VENT_BLOCK[1] + S.SHORT_WALL[0] * S.SHORT_WALL[1]) / 1e4,
           'Bathroom 1': S.BATH_1_SHAFT[0] * S.BATH_1_SHAFT[1] / 1e4}
    for name, (x0, x1, y0, y1) in P.rooms.items():
        print(f'    {name:18}{(x1 - x0) * (y1 - y0) / 1e4 - cut.get(name, 0):6.2f} m2  plan {S.AREAS[name]}')
    print('Bathroom 2 depth', round(clear(1085, 550, 100, 'NS'), 1), '| all good' if not bad else f'| {bad} BAD')


if __name__ == '__main__':
    main()
