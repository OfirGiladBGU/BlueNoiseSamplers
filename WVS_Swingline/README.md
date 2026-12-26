# WVS on the GPU (Swingline)

Weighted Voronoi Stippling (Secord, NPAR 2002) computed entirely on the GPU with OpenGL, based on
[Swingline](https://github.com/mkeeter/Swingline) by Matthew Keeter.

Each Lloyd iteration draws the Voronoi diagram as one cone per point (depth test, at the image resolution) and
computes the weighted centroid of every cell in two shader passes. The number of iterations is fixed (`-i`);
there is no convergence test.

| Folder | Content |
|---|---|
| [`code/`](code/) | The original Swingline, unmodified (GPL-2.0-or-later). Needs a window, GLFW and libepoxy. |
| [`headless/`](headless/) | Our modified version: runs without a display, with fixes. See [`PROVENANCE.md`](PROVENANCE.md). |
| [`scripts/`](scripts/) | Python wrapper and dataset generator, same layout as the other samplers. See [`scripts/README.md`](scripts/README.md). |

## What we changed

- **Runs headless** through an off-screen EGL context (no window, no GLFW, no libepoxy).
- **Works on Linux drivers:** the original's sum texture is 8-bit there, which makes the points collapse into a
  corner; ours is 32-bit float.
- **Always returns the requested number of points:** a cell without ink keeps its point instead of producing NaN.
- **White-paper weight is a parameter** (`-w`). The original gives white paper a weight of 0.01, so some points
  settle on the background; with 0 the density is the same as in [`WVS_Rougier-2017`](../WVS_Rougier-2017/).
- **Seed** for the start points (`-s`), **plain-text point output** (`-p`), **renderer filter** (`-g`).

## Quick start

```bash
conda env create -f scripts/swingline_environment.yml    # or install the EGL / OpenGL headers yourself
conda activate swingline
bash headless/build.sh

# one image, directly
headless/swingline_headless -n 1024 -i 50 -w 0 -s 1 -p points.txt -o points.svg image.png

# a dataset (expects my_dataset/original/*.png or my_dataset/source/*.png)
python scripts/swingline_data_gen.py --data_path my_dataset --n_point 1024 --n_iter 50
```

## Limits

- At most 65,535 points and 65,535 pixels per image side.
- The Voronoi diagram is as fine as the raster. The scripts upscale the density to about 500 pixels per cell
  (the rule of the Rougier WVS scripts); the binary alone does not.
- The cost per iteration grows with (points × raster width × raster height), so high budgets on large rasters
  are slow.
- Each cone reaches half the image, so a pixel farther than that from every point belongs to no cell.
- A point whose cell has no pixel or no ink stays where it is. On the NVIDIA driver this leaves a few points
  almost on top of a neighbour (in our test about 2 of 1,024 and 6 to 12 of 6,400 points per image), and it
  can leave an isolated point on white paper.
- Without a GPU the binary still runs on a software renderer (Mesa llvmpipe), but far slower. Pass
  `-g NVIDIA` (or `--renderer NVIDIA`) to refuse that.
