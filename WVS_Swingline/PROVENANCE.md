# Provenance

`code/` is an unmodified copy of [Swingline](https://github.com/mkeeter/Swingline) by Matthew Keeter
(*Weighted Voronoi Stippling on the GPU*, 2016) at commit `d2a4275`: `swingline.c`, `stb_image.h`, `Makefile`,
`LICENSE`, `README.md`. Swingline is distributed under the GNU General Public License, version 2 or (at your
option) any later version; the license text is in [`code/LICENSE`](code/LICENSE). `stb_image.h` is Sean Barrett's
public-domain image loader.

`headless/swingline_headless.c` is a modified version of `code/swingline.c` (modified 2026-12-26) and is
distributed under the same license. Every change is marked `modified:` in the file:

1. **Headless.** The GLFW window and libepoxy are replaced by an off-screen EGL context, so it runs without a
   display (for example on a cluster node). The interactive mode is removed; `-i` is required.
2. **Float sum texture.** The texture that holds the per-row sums of each cell is `GL_RGBA32F`. The original
   asks for the unsized `GL_RGBA`, which Linux drivers (measured on Mesa llvmpipe; same failure on NVIDIA) make
   8-bit: the sums clip at 1 and the points collapse into a corner.
3. **Fixed point count.** A cell without weight (no ink, or no pixel at all) keeps its previous position. The
   original divides 0 by 0 there and the point becomes NaN.
4. **New options.** `-w` weight of white paper (the original has the constant 0.01), `-s` seed of the start
   points, `-p` plain-text point output, `-g` required substring of the OpenGL renderer name.
5. **Timing.** The iteration loop is timed (`glFinish` before and after) and printed to stderr.

The algorithm is otherwise the original one: per iteration the Voronoi diagram is rasterized at the image
resolution by drawing one cone per point with the depth test, and the weighted centroid of every cell is
computed in two shader passes.

`scripts/` (the Python wrapper and the dataset generator) is new code written for this repository; it calls the
binary as a separate program.
