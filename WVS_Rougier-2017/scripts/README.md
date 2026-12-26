# WVS Scripts Documentation

**Method:** Weighted Voronoi Stippling (WVS)

These scripts implement Secord's *Weighted Voronoi Stippling* (NPAR 2002) via
Lloyd relaxation on a density-weighted Voronoi diagram. The core relaxation
lives in `voronoi.py` (Nicolas P. Rougier's implementation, BSD); the dataset
generator and a standalone CLI wrap it.

---

## Requirements

See `requirements.txt`:

- Core: `numpy`, `scipy`, `matplotlib`, `tqdm`, `Pillow`
- Optional CPU acceleration: `numba`
- Optional GPU acceleration: `torch` (CUDA build)

```bash
pip install -r requirements.txt
```

`voronoi.py` selects an acceleration backend at runtime: `none` (pure NumPy/
SciPy), `numpy`, `numba` (CPU JIT), or `cuda` (PyTorch GPU). If the requested
backend is unavailable it falls back to the default CPU path with a warning.

---

## Scripts

> Scripts named `*_v2_all*` are experimental batch drivers and are intentionally
> not documented here.

### 1. `wvs_data_gen.py` -- Dataset generator (main tool)

Builds a `source/`+`target/` stippling dataset and a `prompt.json` (JSONL)
manifest.

**Pipeline (per image):**
1. Read an image from `<data_path>/original/`, convert to grayscale, optionally
   resize and invert.
2. Save the (possibly resized/inverted) image to `<data_path>/source/`.
3. Build a normalized, thresholded density; optionally `--zoom` to roughly 500
   pixels per Voronoi region for higher-quality relaxation.
4. Initialize points by rejection sampling and run `--n_iter` Lloyd relaxation
   steps via `voronoi.centroids`.
5. Rasterize the final points to a 1-bit stipple PNG in `<data_path>/target/`
   (white background, black points), then optionally record per-image timing in
   `<data_path>/timestamps/`.

`<data_path>` must contain an `original/` subfolder with the input images;
`source/`, `target/`, `timestamps/`, and `prompt.json` are created next to it.

**Usage:**
```bash
python wvs_data_gen.py --data_path experiments/outputs/my_dataset --n_point 1024 --n_iter 10
```

Defaults are also defined in the `CONFIGURATION PARAMETERS` block at the top of
`main()`; CLI flags override them.

**Options:**
| Option | Default | Description |
|--------|---------|-------------|
| `--data_path PATH` | (see script) | Dataset root containing `original/` |
| `--n N` | -1 | Number of images to process; -1 = all |
| `--n_iter N` | 10 | Lloyd relaxation iterations |
| `--n_point N` | 1024 | Number of stipple points |
| `--pointsize MIN MAX` | 1 1 | Point size range (used by the matplotlib render path) |
| `--threshold N` | 255 | Gray-level cap; values above become white |
| `--image_size W H` | (512, 512) | Resize input; omit / `None` keeps original size |
| `--accelerator MODE` | numba | Backend: `none`, `numpy`, `numba`, `cuda` |
| `--invert_image` | off | Invert the saved source image |
| `--invert_density` | off | Invert the density used for relaxation |
| `--zoom` | on | Upsample density to ~500 px per region before relaxation |
| `--track_time` | on | Write per-image timing to `timestamps/` |

**Outputs:**
- `<data_path>/source/<name>` -- (possibly resized/inverted) source image
- `<data_path>/target/<name>` -- 1-bit stipple image
- `<data_path>/prompt.json` -- JSONL manifest (`source`, `target`, `prompt`)
- `<data_path>/timestamps/<name>.txt` -- elapsed seconds (when `--track_time`)

---

### 2. `stippler.py` -- Standalone single-image CLI

Rougier's original standalone stippler, kept for reference and single-image
runs. It stipples one density image and (with `--save`) exports multiple
artifacts: the original-style PDF/PNG/`.npy`, plus rescaled ("new") variants and
1-bit binary PNGs at both the zoomed and original resolutions.

**Usage:**
```bash
python stippler.py image.png --save --force --n_point 20000 --n_iter 50 \
    --pointsize 0.5 2.5 --figsize 8 --accelerator numba
```

**Selected options:**
| Option | Default | Description |
|--------|---------|-------------|
| `filename` | (required) | Density image filename (positional) |
| `--n_iter N` | 50 | Maximum number of iterations |
| `--n_point N` | 5000 | Number of points |
| `--pointsize MIN MAX` | 1.0 1.0 | Point min/max size for display |
| `--figsize N` | 6 | Figure size |
| `--threshold N` | 255 | Gray-level threshold |
| `--force` | off | Force recomputation (ignore cached `.npy`) |
| `--save` | off | Save computed points and rendered images |
| `--invert` | off | Invert image colors |
| `--accelerator MODE` | none | `none`, `numba`, or `cuda` |
| `--display` / `--interactive` | off | Show final / intermediate results |

### 3. `voronoi.py` -- Core relaxation library

Weighted-Voronoi centroid computation with optional `numba`/`cuda` backends.
Imported by both `wvs_data_gen.py` and `stippler.py`; not run directly.

---

## Quick Start

```bash
pip install -r requirements.txt

# Full dataset (expects experiments/outputs/my_dataset/original/*.png)
python wvs_data_gen.py --data_path experiments/outputs/my_dataset --n_point 1024 --n_iter 10

# Single-image standalone run
python stippler.py image.png --save --force --n_point 20000 --n_iter 50
```

---

## External References

- Paper: https://www.cs.ubc.ca/labs/imager/tr/2002/secord2002b/secord.2002b.pdf
- Web Page: https://rescience.github.io/bibliography/rougier_2017.html
- GitHub: https://github.com/ReScience-Archives/Rougier-2017
