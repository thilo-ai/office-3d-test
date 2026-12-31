"""Materials, all made from code: colour, roughness and small patterns. No pictures from outside."""
import bpy

HEX = {
    'cashmere': 'CFC5B6', 'tortora': 'B4A696', 'fango': '6A5D51', 'fango dark': '4A413A',
    'white': 'F1F1EF', 'stage': 'D0CECA', 'label': '34322F',
}


def rgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(q / 12.92 if q <= 0.04045 else ((q + 0.055) / 1.055) ** 2.4 for q in c) + (1,)


class Nodes:
    def __init__(self, name):
        self.m = bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.t = self.m.node_tree
        self.b = self.t.nodes['Principled BSDF']

    def new(self, kind, inputs=None, **props):
        n = self.t.nodes.new('ShaderNode' + kind)
        for k, v in props.items():
            setattr(n, k, v)
        for k, v in (inputs or {}).items():
            self.set(n.inputs[k], v)
        return n

    def set(self, socket, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.t.links.new(v, socket)
        else:
            socket.default_value = v

    def p(self, **kw):
        names = {'color': 'Base Color', 'rough': 'Roughness', 'metal': 'Metallic', 'coat': 'Coat Weight',
                 'coat_rough': 'Coat Roughness', 'normal': 'Normal', 'sheen': 'Sheen Weight',
                 'sheen_rough': 'Sheen Roughness', 'glow': 'Emission Color', 'power': 'Emission Strength',
                 'ior': 'IOR', 'spec': 'Specular IOR Level', 'aniso': 'Anisotropic'}
        for k, v in kw.items():
            self.set(self.b.inputs[names[k]], v)
        return self

    def coord(self, scale=(1, 1, 1), kind='Object'):
        return self.new('Mapping', {'Vector': self.new('TexCoord').outputs[kind], 'Scale': scale}).outputs[0]

    def noise(self, vec, scale, detail=3, rough=0.5, distort=0.0):
        return self.new('TexNoise', {'Vector': vec, 'Scale': scale, 'Detail': detail, 'Roughness': rough,
                                     'Distortion': distort}).outputs[0]

    def ramp(self, fac, *stops):
        n = self.new('ValToRGB', {'Fac': fac})
        e = n.color_ramp.elements
        while len(e) < len(stops):
            e.new(0.5)
        for q, (pos, col) in zip(e, stops):
            q.position, q.color = pos, col if isinstance(col, tuple) else rgb(col)
        return n.outputs[0]

    def bump(self, height, strength, distance=0.0005):
        return self.new('Bump', {'Height': height, 'Strength': strength, 'Distance': distance}).outputs[0]


def plain(name, color, rough=0.5, grain=0.0, **kw):
    n = Nodes(name)
    n.p(color=rgb(HEX.get(color, color)), rough=rough, **kw)
    if grain:                                        # powder coat or moulded plastic
        n.p(normal=n.bump(n.noise(n.coord(), 1400, 2), grain, 0.0002))
    n.m.diffuse_color = rgb(HEX.get(color, color))
    return n.m


def oak(name, axis, deep=1.0):
    """Oak with the grain along one axis."""
    n = Nodes(name)
    long = {'x': (0.9, 9, 9), 'y': (9, 0.9, 9), 'z': (9, 9, 0.9)}[axis]
    fine = {'x': (6, 260, 260), 'y': (260, 6, 260), 'z': (260, 260, 6)}[axis]
    wide = n.noise(n.coord(long), 3.2, 5, 0.55, 1.1)
    pores = n.noise(n.coord(fine), 1.6, 3, 0.6)
    base = n.ramp(wide, (0.25, 'A88A66'), (0.45, 'BFA27D'), (0.6, 'CAB08C'), (0.78, 'B59772'))
    dark = n.ramp(pores, (0.32, (0.52, 0.42, 0.34, 1)), (0.52, (1, 1, 1, 1)))
    mix = n.new('Mix', data_type='RGBA', blend_type='MULTIPLY')
    n.set(mix.inputs['Factor'], 0.5)
    n.set(mix.inputs[6], base)
    n.set(mix.inputs[7], dark)
    shade = n.new('Mix', data_type='RGBA', blend_type='MULTIPLY')
    n.set(shade.inputs['Factor'], 1.0)
    n.set(shade.inputs[6], mix.outputs[2])
    n.set(shade.inputs[7], (deep, deep * 0.97, deep * 0.93, 1))
    n.p(color=shade.outputs[2], rough=0.48, normal=n.bump(pores, 0.22, 0.0003))
    n.m.diffuse_color = rgb('BFA27D')
    return n.m


def fabric(name, dark, light, scale=520, strength=0.55, sheen=0.25):
    """Woven cloth: small threads that catch the light, and a slow change of the colour."""
    n = Nodes(name)
    v = n.coord()
    thread = n.new('TexVoronoi', {'Vector': v, 'Scale': scale}).outputs['Distance']
    slow = n.new('MapRange', {'Value': n.noise(v, 18, 3, 0.6), 'To Min': 0.42, 'To Max': 0.58}).outputs[0]
    add = n.new('Math', {0: thread, 1: slow}, operation='ADD').outputs[0]
    n.p(color=n.ramp(add, (0.50, light), (1.0, dark)), rough=0.92, sheen=sheen, sheen_rough=0.45,
        normal=n.bump(thread, -strength, 0.0014))
    n.m.diffuse_color = rgb(light)
    return n.m


def suede(name, dark, mid, light):
    """Worn "vintage" cloth: cloudy colour, short pile."""
    n = Nodes(name)
    v = n.coord()
    cloud = n.noise(v, 11, 7, 0.68, 0.6)
    pile = n.noise(v, 900, 2)
    n.p(color=n.ramp(cloud, (0.32, dark), (0.5, mid), (0.7, light)), rough=0.8, sheen=0.35, sheen_rough=0.4,
        normal=n.bump(pile, 0.35, 0.0005))
    n.m.diffuse_color = rgb(mid)
    return n.m


def brushed(name, color, axis, rough=0.3, metal=1.0):
    n = Nodes(name)
    s = {'x': (4, 700, 700), 'y': (700, 4, 700), 'z': (700, 700, 4)}[axis]
    g = n.noise(n.coord(s), 1, 3)
    r = n.new('MapRange', {'Value': g, 'To Min': rough - 0.08, 'To Max': rough + 0.12}).outputs[0]
    n.p(color=rgb(color), metal=metal, rough=r, normal=n.bump(g, 0.06, 0.0001))
    n.m.diffuse_color = rgb(color)
    return n.m


def speckled(name, base, dots, rough=0.45):
    """Stone-like worktop or graphite top."""
    n = Nodes(name)
    v = n.coord()
    a, b = n.noise(v, 260, 3, 0.7), n.noise(v, 5, 4)
    add = n.new('Math', {0: a, 1: n.new('Math', {0: b, 1: 0.25}, operation='MULTIPLY').outputs[0]}, operation='ADD')
    n.p(color=n.ramp(add.outputs[0], (0.5, base), (0.78, dots)), rough=rough, normal=n.bump(a, 0.05, 0.0002))
    n.m.diffuse_color = rgb(base)
    return n.m


def glow(name, color, power):
    n = Nodes(name)
    n.p(color=(0, 0, 0, 1), glow=rgb(color), power=power)
    n.m.diffuse_color = rgb(color)
    return n.m


def screen(name, kind):
    """A switched-on display behind smooth glass."""
    from . import screens
    n = Nodes(name)
    tex = n.new('TexImage', {'Vector': n.new('TexCoord').outputs['UV']}, image=screens.picture(kind))
    n.p(color=(0.004, 0.004, 0.005, 1), rough=0.16, spec=0.3, glow=tex.outputs[0], power=0.95)
    return n.m


def leaf(name, kind):
    """u goes across the leaf, v from the stem to the tip."""
    n = Nodes(name)
    sep = n.new('SeparateXYZ', {'Vector': n.new('TexCoord').outputs['UV']})
    u, v = sep.outputs[0], sep.outputs[1]
    calc = lambda op, a, b=0.0: n.new('Math', {0: a, 1: b}, operation=op).outputs[0]
    off = calc('ABSOLUTE', calc('SUBTRACT', u, 0.5))          # 0 on the middle rib, 0.5 on the edge
    if kind == 'rubber':
        rib = n.ramp(off, (0.0, 'B9C08A'), (0.018, '6F8A4C'), (0.035, '23441F'), (0.5, '1B3A1B'))
        wave = n.new('TexWave', {'Vector': n.new('CombineXYZ', {0: calc('SUBTRACT', v, calc('MULTIPLY', off, 0.35))}).outputs[0],
                                 'Scale': 7.0, 'Distortion': 0.0}).outputs[1]
        veins = n.ramp(wave, (0.0, (1, 1, 1, 1)), (0.86, (1, 1, 1, 1)), (1.0, (1.5, 1.55, 1.3, 1)))
        mix = n.new('Mix', data_type='RGBA', blend_type='MULTIPLY')
        n.set(mix.inputs['Factor'], 1.0)
        n.set(mix.inputs[6], rib)
        n.set(mix.inputs[7], veins)
        n.p(color=mix.outputs[2], rough=0.27, coat=0.35, coat_rough=0.15, normal=n.bump(wave, 0.25, 0.0006))
    else:                                                     # snake plant: dark bands, yellow edge
        warp = n.noise(n.coord((3, 16, 1), 'UV'), 2.2, 4, 0.6, 0.8)
        bands = n.ramp(warp, (0.38, '1E3B27'), (0.5, '4E7350'), (0.6, '8FA582'), (0.68, '34573B'))
        edge = n.ramp(off, (0.0, (0, 0, 0, 1)), (0.40, (0, 0, 0, 1)), (0.425, (1, 1, 1, 1)))
        mix = n.new('Mix', data_type='RGBA')
        n.set(mix.inputs['Factor'], edge)
        n.set(mix.inputs[6], bands)
        n.set(mix.inputs[7], rgb('CDBE62'))
        n.p(color=mix.outputs[2], rough=0.38)
    n.m.diffuse_color = rgb('2E5230')
    return n.m


def bark(name):
    n = Nodes(name)
    g = n.noise(n.coord((60, 60, 14)), 1.5, 5, 0.65)
    n.p(color=n.ramp(g, (0.3, '4A3B2C'), (0.6, '7D6A52'), (0.75, '94836A')), rough=0.9, normal=n.bump(g, 0.6, 0.002))
    return n.m


def soil(name):
    n = Nodes(name)
    g = n.noise(n.coord(), 90, 5, 0.7)
    n.p(color=n.ramp(g, (0.35, '1D1510'), (0.65, '46362A')), rough=1.0, normal=n.bump(g, 1.0, 0.006))
    return n.m


MAKE = {
    'white top': lambda k: plain(k, 'F0F0EE', 0.42, 0.05),
    'white metal': lambda k: plain(k, 'ECECEA', 0.45, 0.18),
    'white plastic': lambda k: plain(k, 'E9E9E6', 0.4),
    'seam': lambda k: plain(k, '8C8B88', 0.8),
    'black plastic': lambda k: plain(k, '2A2A2C', 0.48, 0.25),
    'black smooth': lambda k: plain(k, '202022', 0.28),
    'black metal': lambda k: plain(k, '29292B', 0.4, 0.25, metal=0.3),
    'black glass': lambda k: plain(k, '0C0C0E', 0.05, coat=1.0, coat_rough=0.02),
    'rubber': lambda k: plain(k, '222223', 0.85),
    'grey plastic': lambda k: plain(k, '6E7073', 0.5, 0.2),
    'mesh grey': lambda k: plain(k, '7B7E82', 0.75),
    'chrome': lambda k: plain(k, 'E2E3E5', 0.07, metal=1.0),
    'steel': lambda k: brushed(k, 'D0D1D2', 'x', 0.27),
    'steel z': lambda k: brushed(k, 'D0D1D2', 'z', 0.27),
    'aluminium': lambda k: plain(k, 'B4B6B9', 0.36, 0.05, metal=0.9),
    'touchpad': lambda k: plain(k, '9A9C9F', 0.3, metal=0.7),
    'key': lambda k: plain(k, '1D1E20', 0.55),
    'print': lambda k: plain(k, 'B9BBBE', 0.6),
    'fridge black': lambda k: brushed(k, '4F4F51', 'z', 0.34, 0.9),
    'graphite': lambda k: speckled(k, '3A3C40', '63666B', 0.45),
    'worktop': lambda k: speckled(k, '51483F', '85796C', 0.42),
    'cashmere': lambda k: plain(k, 'cashmere', 0.62, 0.04),
    'cashmere dark': lambda k: plain(k, '8F8678', 0.7),
    'tortora': lambda k: plain(k, 'tortora', 0.55, 0.04),
    'fango': lambda k: plain(k, 'fango', 0.6, 0.04),
    'fango dark': lambda k: plain(k, 'fango dark', 0.7),
    'dark inside': lambda k: plain(k, '0B0A0A', 0.9),
    'oak x': lambda k: oak(k, 'x'),
    'oak y': lambda k: oak(k, 'y'),
    'oak z': lambda k: oak(k, 'z'),
    'oak shade': lambda k: oak(k, 'z', 0.42),
    'black fabric': lambda k: fabric(k, '1C1C1F', '434449', 420, 0.6, 0.2),
    'brown fabric': lambda k: fabric(k, '4C321F', '785138', 520, 0.8, 0.04),
    'brown seam': lambda k: plain(k, '3A291E', 0.9),
    'vintage': lambda k: suede(k, '4A3222', '6C4830', '86604A'),
    'vintage seam': lambda k: plain(k, '4B2B19', 0.85),
    'led warm': lambda k: glow(k, 'FFCF94', 7.0),
    'led white': lambda k: glow(k, 'FFF3E2', 6.0),
    'led red': lambda k: glow(k, 'FF4A3A', 2.0),
    'rubber leaf': lambda k: leaf(k, 'rubber'),
    'leaf back': lambda k: plain(k, '5E7A4B', 0.55),
    'young leaf': lambda k: plain(k, '9A5038', 0.4),
    'snake leaf': lambda k: leaf(k, 'snake'),
    'stem': lambda k: plain(k, '6B8048', 0.5),
    'bark': bark,
    'soil': soil,
    'pot white': lambda k: plain(k, 'E4DFD6', 0.55, 0.3),
    'pot dark': lambda k: speckled(k, '3B3A39', '6B6966', 0.7),
    'screen code': lambda k: screen(k, 'code'),
    'screen plan': lambda k: screen(k, 'plan'),
    **{f'screen code {i}': lambda k: screen(k, k.removeprefix('screen ')) for i in range(1, 7)},
    'screen laptop': lambda k: screen(k, 'laptop'),
    'screen tv': lambda k: screen(k, 'tv'),
    'screen oven': lambda k: screen(k, 'oven'),
    'screen desk': lambda k: screen(k, 'desk'),
    'stage': lambda k: plain(k, 'stage', 0.75),
    'stage wall': lambda k: plain(k, 'E3E1DC', 0.8),
    'label': lambda k: plain(k, 'label', 0.8),
}


def get(name):
    return bpy.data.materials.get(name) or MAKE[name](name)
