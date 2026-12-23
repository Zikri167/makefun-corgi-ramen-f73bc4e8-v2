# Corgi Astronaut Slurping Ramen in Zero Gravity

[![make.fun](https://make.fun/badge/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8.svg)](https://make.fun/bounty/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8)
[![rank](https://make.fun/badge/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8/Zikri167/makefun-corgi-ramen-f73bc4e8-v2/rank.svg)](https://make.fun/bounty/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8)
[![reward](https://make.fun/badge/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8/Zikri167/makefun-corgi-ramen-f73bc4e8-v2/reward.svg)](https://make.fun/bounty/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8)

Entry for the [make.fun bounty](https://make.fun/bounty/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8): **Corgi Astronaut Slurping Ramen in Zero Gravity**.

## The scene

One heroic noodle has escaped the cup. It spirals up the chopsticks as a
tornado, loops all the way around the corgi's glass helmet like Saturn's
ring, and ends in a blissful slurp. The corgi — eyes squeezed shut, cheeks
blushing, one paw waving its pink beans at the camera — could not be
happier. Meanwhile the toppings have gone into orbit around the big red
RAMEN cup like tiny planets: a halved egg, a narutomaki, green-onion
rings, a spoonful of broth, and heart-shaped steam. Through the bolted
porthole, Earth curves below under a crescent moon.

## Technique

Pure Python 3 standard library — no external packages, assets, or network.
`main.py` is a small procedural illustration engine written for this entry:

- A scanline rasterizer (spans, ellipses, polygons, thick strokes,
  Catmull-Rom smoothed blobs, alpha blending, circular clipping for the
  porthole) renders at 2x supersampling, then box-downsamples to
  1024x1024 for clean edges.
- The noodle ring is drawn in two halves — back arc behind the helmet,
  front arc across the chin — so it genuinely wraps the glass sphere.
- Everything is deterministic (fixed seed): stars, sparkles, and droplets
  land in the same place on every run.
- The PNG is encoded by hand with `zlib` and `struct`.

## Run

```sh
python3 main.py            # writes /output/entry.png
python3 main.py out.png    # optional custom output path
```

Output: a 1024x1024 PNG, well under 1 MiB, rendered in a few seconds.
