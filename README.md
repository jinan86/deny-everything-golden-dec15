# Deny Everything: The Golden Retriever Sofa Cushion Contest

[![make.fun · u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![rank](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/jinan86/deny-everything-golden-dec15/rank.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![reward](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/jinan86/deny-everything-golden-dec15/reward.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)

A proud golden retriever sits bolt upright in the exact centre of an
exploded sofa cushion — torn coral flaps folded outward, burst stitching,
a scalloped mound of white stuffing spilling onto the rug, feathers still
airborne (one stuck on his head, one on his nose) — wearing a calm,
side-eyed, smugly innocent expression. His official statement, in a speech
bubble: **"IT EXPLODED ON ITS OWN."** A crooked bone portrait on the wall
felt the blast too.

## How it works

`main.py` is pure Python standard library — no network, no external
assets, no image libraries. It renders the cartoon procedurally with a
small scanline rasterizer (ellipses, polygons, thick polylines, arcs and a
hand-drawn stroke font for the caption) at 2x resolution, box-downscales
for anti-aliasing, and encodes the PNG with `zlib` + `struct`. The output
is deterministic: repeated runs are byte-identical.

## Run

```sh
python3 main.py
```

Writes a single 1024x1024 PNG (under 1 MiB) to `/output/entry.png`, or to
`$MAKEFUN_OUTPUT_DIR/entry.png` when that environment variable is set.
Dimensions and size are validated before writing.

## License

MIT — see [LICENSE](LICENSE).
