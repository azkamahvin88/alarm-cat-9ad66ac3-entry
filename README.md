# World's Worst Alarm Clock: Wake the Cat

A wordless comedy illustration: a frantic twin-bell alarm clock has given up
on ringing and is trampoline-bouncing on the huge round belly of an orange
tabby cat, who remains blissfully asleep and dreaming about a fish.

## Run

```sh
python3 main.py
```

Writes a single 1024x1024 PNG to `/output/entry.png`. Set `OUTPUT_PATH` to
override the destination (used for local testing):

```sh
OUTPUT_PATH=/tmp/entry.png python3 main.py
```

Pure Python standard library only — the PNG encoder and the raster drawing
helpers (ellipses, polygons, thick lines, arcs, stars) are implemented in
`main.py` itself; no Pillow or other dependencies. The scene is rendered at
2x and box-downsampled for smooth edges.

There is no text of any kind in the image: the clock face carries tick marks
instead of numerals, and sleep is shown with closed eyes, a crescent moon and
a dream bubble instead of letters. See `STUDY.md` for the concept study
behind the scene.
