# Caught Red-Handed: The Guilty Cat — "IT WAS THE DOG."

![make.fun](https://img.shields.io/badge/make.fun-entry-orange)
![python](https://img.shields.io/badge/python-stdlib--only-blue)
![license](https://img.shields.io/badge/license-MIT-green)

Original program-drawn image: a big orange tabby frozen beside a
toppled red coffee mug, one paw still raised over the spill, sweat
drops flying, coffee pawprints convicting him — while the caption
insists "IT WAS THE DOG." (1 mug down, 4 pawprints, 0 dogs here).

Drawn entirely in code: hand-written stdlib-only rasterizer
(scanline fills, ellipses, polygons, stamped capsules, stroke font)
on a 2x supersampled canvas, box-downsampled to 1024x1024, with a
hand-written PNG encoder (zlib/struct only). No PIL, no assets, no
network, no RNG. Run `python3 main.py`; it writes
`$MAKEFUN_OUTPUT_DIR/entry.png` (or `/output/entry.png`).
