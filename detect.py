"""Segment a scene into coloured regions and name each one's shape.

The pipeline is deliberately simple and readable: quantise each pixel to the
nearest palette colour, flood fill equal-coloured regions, drop anything small,
then decide circle, rectangle or triangle from how much of the bounding box the
region fills. No model, no download, standard library only.
"""

from collections import deque

import scenes

MIN_AREA = 320
PALETTE = scenes.PALETTE
BACKGROUND = scenes.BACKGROUND


_LUT = {}


def _nearest(pixel, palette=PALETTE):
    """Nearest palette colour, cached on a 16-level-per-channel grid.

    The cache is the whole reason this runs at a hundred milliseconds instead of
    a second: the palette is tiny, so a coarse lookup is exact enough and each
    cell is only ever computed once.
    """
    key = ((pixel[0] >> 4) << 8) | ((pixel[1] >> 4) << 4) | (pixel[2] >> 4)
    hit = _LUT.get(key)
    if hit is not None:
        return hit
    centre = ((key >> 8) * 17, ((key >> 4) & 15) * 17, (key & 15) * 17)
    best, best_d = 0, 1 << 30
    for i, (_, colour) in enumerate(palette):
        dd = ((centre[0] - colour[0]) ** 2 + (centre[1] - colour[1]) ** 2
              + (centre[2] - colour[2]) ** 2)
        if dd < best_d:
            best, best_d = i, dd
    _LUT[key] = best
    return best


def segment(pixels, width=scenes.W, height=scenes.H):
    """Return a list of regions: box, pixel count, palette index."""
    classes = [0] * (width * height)
    for i in range(width * height):
        j = i * 3
        classes[i] = _nearest((pixels[j], pixels[j + 1], pixels[j + 2]), PALETTE)

    seen = bytearray(width * height)
    regions = []
    for start in range(width * height):
        if seen[start] or classes[start] == 0:
            continue
        label = classes[start]
        queue = deque([start])
        seen[start] = 1
        area = 0
        minx, miny, maxx, maxy = width, height, -1, -1
        while queue:
            idx = queue.popleft()
            y, x = divmod(idx, width)
            area += 1
            if x < minx: minx = x
            if y < miny: miny = y
            if x > maxx: maxx = x
            if y > maxy: maxy = y
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= nx < width and 0 <= ny < height:
                    n = ny * width + nx
                    if not seen[n] and classes[n] == label:
                        seen[n] = 1
                        queue.append(n)
        if area >= MIN_AREA:
            regions.append({
                "box": [minx, miny, maxx - minx + 1, maxy - miny + 1],
                "area": area,
                "colour": PALETTE[label][0],
            })
    return regions


def name_shape(region):
    """Fill ratio of the bounding box separates the three shapes we draw."""
    _, _, w, h = region["box"]
    ratio = region["area"] / float(max(1, w * h))
    if ratio >= 0.92:
        return "rect"
    if ratio >= 0.62:
        return "circle"
    return "triangle"


def detect(pixels, width=scenes.W, height=scenes.H):
    out = []
    for r in segment(pixels, width, height):
        out.append({"label": name_shape(r), "colour": r["colour"],
                    "box": r["box"], "fill": round(r["area"] / float(r["box"][2] * r["box"][3]), 3)})
    return out
