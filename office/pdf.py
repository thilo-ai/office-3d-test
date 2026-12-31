"""Writes a PDF with lines, areas, text and pictures. Plain Python, nothing to install.

All places are millimetres on the paper, x to the right and y UP from the lower left corner.
"""
import math
import zlib

MM = 72 / 25.4
# widths of the letters 32 to 126 of Helvetica, in thousandths of the letter size
_W = [278, 278, 355, 556, 556, 889, 667, 191, 333, 333, 389, 584, 278, 333, 278, 278] + [556] * 10 + [
    278, 278, 584, 584, 584, 556, 1015, 667, 667, 722, 722, 667, 611, 778, 722, 278, 500, 667, 556, 833, 722, 778,
    667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 278, 278, 278, 469, 556, 333, 556, 556, 500, 556, 556,
    278, 556, 556, 222, 222, 500, 222, 833, 556, 556, 556, 556, 333, 500, 278, 556, 500, 722, 500, 500, 500, 334,
    260, 334, 584]
WIDTH = {chr(32 + i): w for i, w in enumerate(_W)} | {'×': 584, '²': 333, '–': 556}


def text_width(words, size):
    return sum(WIDTH[c] for c in words) * size / 1000


class Page:
    def __init__(self, w=420, h=297):
        self.w, self.h, self.ops, self.images = w, h, [], {}

    def _put(self, *a):
        self.ops.append(' '.join(f'{v:.3f}'.rstrip('0').rstrip('.') if isinstance(v, float) else str(v) for v in a))

    def path(self, points, fill=None, stroke=None, width=0.13, close=True, dash=None):
        self._put('q')
        if fill is not None:
            self._put(*map(float, fill), 'rg')
        if stroke is not None:
            self._put(*map(float, stroke), 'RG', width * MM, 'w 1 j 1 J')
        if dash:
            self._put('[', *(d * MM for d in dash), '] 0 d')
        for i, (x, y) in enumerate(points):
            self._put(x * MM, y * MM, 'l' if i else 'm')
        if close:
            self._put('h')
        self._put('B' if fill is not None and stroke is not None else 'f' if fill is not None else 'S')
        self._put('Q')

    def line(self, *points, color=(0, 0, 0), width=0.13, dash=None):
        self.path(points, None, color, width, False, dash)

    def rect(self, x0, y0, x1, y1, **k):
        self.path([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], **k)

    def circle(self, x, y, r, n=40, **k):
        self.path([(x + r * math.cos(i * math.tau / n), y + r * math.sin(i * math.tau / n)) for i in range(n)], **k)

    def text(self, x, y, words, size=3, align='left', angle=0, color=(0, 0, 0), bold=False):
        a = math.radians(angle)
        back = {'left': 0, 'center': 0.5, 'right': 1}[align] * text_width(words, size)
        x, y = x - back * math.cos(a), y - back * math.sin(a)
        safe = words.replace('\\', r'\\').replace('(', r'\(').replace(')', r'\)')
        self._put('BT', '/F2' if bold else '/F1', size * MM, 'Tf', *map(float, color), 'rg', math.cos(a), math.sin(a),
                  -math.sin(a), math.cos(a), x * MM, y * MM, f'Tm ({safe}) Tj ET')

    def image(self, jpeg, x, y, w, h):
        """jpeg: (bytes, width, height)"""
        name = f'I{len(self.images)}'
        self.images[name] = jpeg
        self._put('q', w * MM, 0, 0, h * MM, x * MM, y * MM, f'cm /{name} Do Q')

    def clip(self, x0, y0, x1, y1):
        self._put('q', x0 * MM, y0 * MM, (x1 - x0) * MM, (y1 - y0) * MM, 're W n')

    def end_clip(self):
        self._put('Q')


def write(path, pages, title):
    objects = []

    def add(body, stream=None):
        if stream is not None:
            body = body[:-2] + f'/Length {len(stream)}>>'
        objects.append(body.encode() + (b'\nstream\n' + stream + b'\nendstream' if stream is not None else b''))
        return len(objects)

    catalog, tree = add(''), add('')
    fonts = [add(f'<</Type/Font/Subtype/Type1/BaseFont/{n}/Encoding/WinAnsiEncoding>>') for n in ('Helvetica', 'Helvetica-Bold')]
    kids = []
    for p in pages:
        pics = {n: add(f'<</Type/XObject/Subtype/Image/Width {w}/Height {h}/ColorSpace/DeviceRGB/BitsPerComponent 8'
                       '/Filter/DCTDecode>>', data) for n, (data, w, h) in p.images.items()}
        content = add('<</Filter/FlateDecode>>', zlib.compress('\n'.join(p.ops).encode('cp1252'), 9))
        names = ''.join(f'/{n} {i} 0 R' for n, i in pics.items())
        kids.append(add(f'<</Type/Page/Parent {tree} 0 R/MediaBox[0 0 {p.w * MM:.2f} {p.h * MM:.2f}]/Contents {content} 0 R'
                        f'/Resources<</Font<</F1 {fonts[0]} 0 R/F2 {fonts[1]} 0 R>>/XObject<<{names}>>>>>>'))
    objects[catalog - 1] = f'<</Type/Catalog/Pages {tree} 0 R>>'.encode()
    objects[tree - 1] = f"<</Type/Pages/Count {len(kids)}/Kids[{' '.join(f'{k} 0 R' for k in kids)}]>>".encode()
    info = add(f'<</Title({title})>>')
    out, places = bytearray(b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n'), []
    for i, body in enumerate(objects):
        places.append(len(out))
        out += f'{i + 1} 0 obj\n'.encode() + body + b'\nendobj\n'
    start = len(out)
    out += f'xref\n0 {len(objects) + 1}\n0000000000 65535 f \n'.encode()
    out += b''.join(f'{p:010d} 00000 n \n'.encode() for p in places)
    out += f'trailer\n<</Size {len(objects) + 1}/Root {catalog} 0 R/Info {info} 0 R>>\nstartxref\n{start}\n%%EOF\n'.encode()
    with open(path, 'wb') as f:
        f.write(out)
