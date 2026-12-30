"""Deterministic synthetic scenes: coloured shapes on a flat background.

No images are downloaded and nothing is random at run time: a seed fully
determines the scene, so the benchmark can be repeated exactly.
"""

import random

W, H = 480, 360

PALETTE = [
    ("paper", (238, 234, 226)),
    ("red", (206, 74, 58)),
    ("teal", (44, 138, 128)),
    ("blue", (52, 92, 168)),
    ("ochre", (214, 158, 62)),
    ("plum", (122, 74, 128)),
    ("ink", (34, 40, 48)),
]

BACKGROUND = PALETTE[0][1]
COLORS = PALETTE[1:]
SHAPES = ("circle", "rect", "triangle")


def _inside_circle(x, y, cx, cy, r):
    return (x - cx) ** 2 + (y - cy) ** 2 <= r * r


def _inside_tri(x, y, cx, cy, r):
    """Isosceles triangle pointing up, inscribed in the circle of radius r."""
    ax, ay = cx, cy - r
    bx, by = cx - r * 0.87, cy + r * 0.6
    dx, dy = cx + r * 0.87, cy + r * 0.6

    def side(px_, py_, qx, qy):
        return (qx - px_) * (y - py_) - (qy - py_) * (x - px_)

    s1 = side(ax, ay, bx, by)
    s2 = side(bx, by, dx, dy)
    s3 = side(dx, dy, ax, ay)
    return (s1 >= 0 and s2 >= 0 and s3 >= 0) or (s1 <= 0 and s2 <= 0 and s3 <= 0)


def make(seed, noise=10, overlap=0.35, dim=1.0):
    """Return (pixels, truth). pixels is a bytearray of RGB triples, row major.

    noise: maximum per-channel sensor noise, in 0-255 steps.
    overlap: chance a shape is pushed into its neighbour's slot, so regions can
    touch or cover each other. That is what makes the benchmark non-trivial.
    """
    rnd = random.Random(seed)
    px = bytearray(BACKGROUND * (W * H))
    truth = []

    cols, rows = 3, 2
    cw, ch = W // cols, H // rows
    slots = [(c, r) for r in range(rows) for c in range(cols)]
    rnd.shuffle(slots)
    count = rnd.randint(3, 5)

    for c, r in slots[:count]:
        shape = rnd.choice(SHAPES)
        name, colour = rnd.choice(COLORS)
        rad = rnd.randint(28, min(cw, ch) // 2 - 12)
        cx = c * cw + cw // 2 + rnd.randint(-14, 14)
        cy = r * ch + ch // 2 + rnd.randint(-10, 10)
        if rnd.random() < overlap:
            cx += rnd.choice((-1, 1)) * rnd.randint(30, cw // 2)
            cy += rnd.choice((-1, 1)) * rnd.randint(20, ch // 3)
        x0, y0 = max(0, cx - rad), max(0, cy - rad)
        x1, y1 = min(W - 1, cx + rad), min(H - 1, cy + rad)
        minx, miny, maxx, maxy = W, H, -1, -1
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if shape == "circle":
                    hit = _inside_circle(x, y, cx, cy, rad)
                elif shape == "rect":
                    hit = abs(x - cx) <= rad * 0.82 and abs(y - cy) <= rad * 0.82
                else:
                    hit = _inside_tri(x, y, cx, cy, rad)
                if hit:
                    i = (y * W + x) * 3
                    px[i:i + 3] = bytes(colour)
                    minx, miny = min(minx, x), min(miny, y)
                    maxx, maxy = max(maxx, x), max(maxy, y)
        if maxx > 0:
            truth.append({
                "label": shape,
                "colour": name,
                "box": [minx, miny, maxx - minx + 1, maxy - miny + 1],
            })
    if dim != 1.0:
        for i in range(len(px)):
            px[i] = int(px[i] * dim)
    if noise:
        for i in range(0, len(px), 3):
            n = rnd.randint(-noise, noise)
            px[i] = max(0, min(255, px[i] + n))
            px[i + 1] = max(0, min(255, px[i + 1] + rnd.randint(-noise, noise)))
            px[i + 2] = max(0, min(255, px[i + 2] + rnd.randint(-noise, noise)))
    return px, truth


def png(pixels, width=W, height=H):
    """Encode RGB bytes as a PNG without any third-party library."""
    import struct
    import zlib

    raw = bytearray()
    stride = width * 3
    for y in range(height):
        raw.append(0)
        raw.extend(pixels[y * stride:(y + 1) * stride])

    def chunk(tag, body):
        return (struct.pack(">I", len(body)) + tag + body
                + struct.pack(">I", zlib.crc32(tag + body) & 0xFFFFFFFF))

    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 6)) + chunk(b"IEND", b""))
