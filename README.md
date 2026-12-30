# Smart-Vision

A small vision pipeline you can look inside: it segments a frame into coloured regions, names each region a circle, rectangle or triangle, and scores itself against the scene's own ground truth.

Drag the divider across the frame to wipe between the raw image and what the detector found. Change the scene, then dim the lights and watch the numbers fall.

## How to run

```
python3 app.py
```

Then open http://127.0.0.1:8097. Python 3.8 or newer, standard library only: no NumPy, no OpenCV, no model download, no API key. The two Almarai-style Arabic files are in `fonts/`; the page also falls back to the system font if they are missing.

`python3 bench.py` regenerates `results.json`. `python3 -m unittest` runs the tests.

## How it works

1. **Colour quantising.** Every pixel is snapped to the nearest of seven palette colours (paper plus six shape colours), cached on a 16-level-per-channel grid so the lookup is done once per cell instead of once per pixel.
2. **Flood fill.** Equal-coloured neighbours are grouped into regions. Anything under 320 pixels is dropped as noise.
3. **Shape naming.** The share of the bounding box the region fills decides the name: 0.92 and above is a rectangle, 0.62 to 0.92 a circle, below that a triangle. A circle fills about 0.785 of its box, a rectangle 1.0, an upright triangle about 0.5.

Scenes are generated, not photographed: `scenes.py` places three to five shapes on a 480x360 canvas from a seed, adds up to +-10 of per-channel sensor noise, and pushes a third of the shapes into a neighbour's slot so regions can touch. The PNG encoder is written out by hand so the repo needs no image library.

## Measured

Forty scenes, 149 shapes, a detection counted correct at IoU 0.5 or better. From `results.json`:

| condition | shapes matched | precision | recall | shape named right | mean ms | p95 ms |
| --- | --- | --- | --- | --- | --- | --- |
| daylight | 149 / 149 | 1.00 | 1.00 | 0.99 | 81 | 90 |
| dim, 55% brightness | 143 / 149 | 0.77 | 0.96 | 0.87 | 193 | 195 |

Dimming the same forty scenes costs 43 false positives and 6 misses. That is the honest shape of this pipeline: the colour step is the first thing to break, and once two palette entries blur together the flood fill merges shapes that should have been separate.

## Limitations

- The scenes are synthetic. Nothing here has been run on a photograph, and it would not work on one without a real background model.
- Shapes are assumed to be a single flat colour, not textured or shaded.
- Two shapes of the same colour that touch become one region, so one of them is always lost.
- The shape naming is a fill-ratio guess, not a classifier. A wide, squat triangle reads as a circle.
- Pure Python: about 80 ms for a 480x360 frame on a laptop, which is fine for a demo and far too slow for video.
- No tracking between frames, no confidence scores, no bounding-box regression.

## In plain language

If someone asks what this is: it is a program that looks at a picture and says "there is a red circle here, a blue rectangle there". It does that by rounding every colour to a small set of known colours, grouping pixels that match and touch, then guessing the shape from how much of its box it fills. On clean, evenly lit pictures it is right every time. Turn the light down and it starts inventing shapes that are not there, which is exactly what the demo shows.

## Files

- `scenes.py` the scene generator and a hand-written PNG encoder
- `detect.py` colour quantising, flood fill, shape naming
- `bench.py` the forty-scene benchmark, writes `results.json`
- `app.py` the standard-library server
- `static/` the page: frame viewer with the drag divider, scene stepper, lights toggle, score panel, benchmark strip
- `test_detect.py` unit tests

English is the default; the ع button switches the whole page to Arabic and flips it right to left.
