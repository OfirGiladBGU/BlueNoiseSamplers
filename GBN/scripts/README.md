# GBN Scripts Documentation

**Method:** Gaussian Blue Noise (GBN) adaptive stippling
**Status:** Working with `gbn-adaptive-linux` (CUDA-compiled binary)

These scripts wrap the compiled `gbn-adaptive-linux` CUDA binary (built from
`gbn-adaptive.cu` at the repo root) to turn grayscale density images into
blue-noise stipple point sets and rendered images.

---

## Requirements

- **`gbn-adaptive-linux`** binary compiled at the repo root (one level above
  `scripts/`)
- **CUDA-enabled GPU**
- **`gbn` conda environment** (see `gbn_env_linux.yaml`) providing Python plus
  `numpy`, `opencv-python`, `Pillow`, `matplotlib`, `scipy`, `h5py`, and the
  `cairo` runtime library the binary links against.

Create the environment with:

```bash
conda env create -f gbn_env_linux.yaml
conda activate gbn
```

### Compiling the binary (if needed)

```bash
conda activate gbn
nvcc -arch=sm_<XX> -Xcompiler "-O3" \
    -I$CONDA_PREFIX/include -L$CONDA_PREFIX/lib \
    -o gbn-adaptive-linux gbn-adaptive.cu -lcairo
```

Replace `<XX>` with your GPU compute capability (e.g. `89` for an RTX 6000).
Using the wrong architecture flag causes the CUDA kernels to fail silently and
produce empty / all-zero output.

At runtime the scripts add `$CONDA_PREFIX/lib` to `LD_LIBRARY_PATH` so the
binary can find `cairo`.

The binary itself is called as:

```bash
./gbn-adaptive-linux <input.pgm> <n_points> <n_iters> <output.txt>
```

It reads an ASCII (P2) PGM density image and writes a point file whose first
line is the point count followed by `x y` coordinates normalized to `[0, 1]`.

---

## Scripts

> Scripts named `*_v2_all*` are experimental batch drivers and are intentionally
> not documented here.

### 1. `gbn_data_gen.py` -- Dataset generator (main tool)

Builds a `source/`+`target/` stippling dataset from a folder of images and
writes a `prompt.json` (JSONL) manifest for downstream ControlNet-style
training.

**Pipeline (per image):**
1. Read an image from `<data_path>/original/`.
2. Optionally resize, preprocess (stretch -> CLAHE -> unsharp -> stretch -> optional
   background suppression; built into `gbn_data_gen.py`), invert, and quantize.
3. Save the prepared grayscale image to `<data_path>/source/`.
4. Build a density map (optional inversion + threshold cap + normalization),
   write a temporary PGM, and run `gbn-adaptive-linux`.
5. Render the returned points to a stipple PNG in `<data_path>/target/`.
6. Optionally record per-image elapsed time in `<data_path>/timestamps/`.

`<data_path>` must contain an `original/` subfolder with the input images;
`source/`, `target/`, `timestamps/`, and `prompt.json` are created next to it.

**Usage:**
```bash
python gbn_data_gen.py --data_path training/my_dataset --n_points 1024 --n_iters 1000
```

Defaults are also defined in the `CONFIGURATION PARAMETERS` block at the top of
`main()`; CLI flags override them.

**Options:**
| Option | Default | Description |
|--------|---------|-------------|
| `--data_path PATH` | (see script) | Dataset root containing `original/` |
| `--n N` | -1 | Number of images to process; -1 = all |
| `--n_points N` | 1024 | GBN point count |
| `--n_iters N` | 1000 | GBN optimization iterations |
| `--threshold N` | 255 | Density cap before stippling (255 = no cap) |
| `--image_size W H` | (512, 512) | Resize input; omit / `None` keeps original size |
| `--invert_image` | off | Invert the saved source image pixels |
| `--invert_density` | off | Invert the density seen by GBN |
| `--point_size S` | 1.0 | Rendered stipple point size (pixels) |
| `--apply_preprocess` | off | Run the enhancement pipeline before stippling |
| `--disable_bg_suppression` | off | Disable background suppression in preprocessing |
| `--apply_quantization` | off | Quantize gray levels before stippling |
| `--quantization_count N` | 4 | Number of gray levels when quantizing |
| `--coord_mode MODE` | auto | Point coordinate handling: `auto`, `unit`, `aspect` |
| `--overwrite` | on | Overwrite existing source/target files |
| `--keep_txt` | off | Keep the raw GBN `.txt` point files |
| `--track_time` | on | Write per-image timing to `timestamps/` |

**Outputs:**
- `<data_path>/source/<name>.png` -- prepared grayscale source
- `<data_path>/target/<name>.png` -- rendered stipple image
- `<data_path>/prompt.json` -- JSONL manifest (`source`, `target`, `prompt`)
- `<data_path>/timestamps/<name>.txt` -- elapsed seconds (when `--track_time`)

---

### 2. `gbn_stress_test_gen.py` -- Stress / repeatability dataset + HDF5

Self-contained generator for stress experiments. It takes a single image from
`<data_path>/original/`, duplicates it `--count` times, runs GBN independently
on each duplicate, and additionally packs the results into an HDF5 database.

**Pipeline:**
1. Resolve the single image under `<data_path>/original/`.
2. For `i` in `1..count`: write `source/<stem>_i.png`, run GBN, render
   `target/<stem>_i.png`.
3. Build `<data_path>/db/db_full.hdf5` with the schema:
   - `GBN/<n_points>/data`   -- `(count, n_points, 2)` point coordinates
   - `GBN/<n_points>/data_t` -- `(count, 2, side, side)` grid-offset tensor
   - `GBN/<n_points>/prop`   -- `(count, 9)` property vector

No preprocessing pipeline is applied in this stress version. `n_points` must be
a perfect square for the `data_t` conversion.

**Usage:**
```bash
python gbn_stress_test_gen.py --data_path training/data_stress --count 1024 --n_points 1024
```

**Options:**
| Option | Default | Description |
|--------|---------|-------------|
| `--data_path PATH` | (see script) | Dataset root containing `original/` |
| `--count N` | 1024 | Number of stress duplicates |
| `--n_points N` | 1024 | GBN point count (perfect square required) |
| `--n_iters N` | 1000 | GBN optimization iterations |
| `--upper_threshold N` | 255 | Pixels >= value treated as background (-1 = off) |
| `--lower_threshold N` | -1 | Pixels <= value treated as background (-1 = off) |
| `--image_size W H` | None | Resize input; default keeps original size |
| `--invert_image` | varies | Invert source image pixels |
| `--invert_density` | off | Invert the density seen by GBN |
| `--point_size S` | 1.0 | Rendered stipple point size (pixels) |
| `--coord_mode MODE` | auto | `auto`, `unit`, or `aspect` |
| `--overwrite-images` | on | Regenerate source/target during image phase |
| `--overwrite-hdf5` | on | Overwrite `db/db_full.hdf5` during build phase |
| `--overwrite` | (alias) | Deprecated alias for `--overwrite-images` |
| `--keep_txt` | off | Keep raw GBN `.txt` point files |
| `--apply_quantization` | off | Quantize gray levels before stippling |
| `--quantization_count N` | 4 | Number of gray levels when quantizing |

If a `.txt` point file is missing during the HDF5 phase, points are recovered
from the rendered target image by centroid detection.

---

### 3. `generate_stippling.py` -- Single-image CLI

Quick one-off tool: converts a single PNG to PGM, runs GBN, and renders the
result. Handy for previews and debugging.

**Usage:**
```bash
# Basic (outputs to ../output/)
python generate_stippling.py input.png

# Custom parameters
python generate_stippling.py input.png --points 5000 --iters 500 --name my_output --point-size 2
```

**Options:**
| Option | Default | Description |
|--------|---------|-------------|
| `--points N` | 10000 | Number of points to generate |
| `--iters N` | 1000 | Optimization iterations |
| `--output DIR` | ../output | Output directory |
| `--name NAME` | input stem | Base name for output files |
| `--point-size S` | 1 | Point size for rendering |

**Outputs:**
- `<output>/<name>.txt` -- point coordinates (normalized 0-1)
- `<output>/<name>.png` -- rendered stipple image

---

## Quick Start

```bash
conda activate gbn

# 1. Single-image preview
python generate_stippling.py path/to/image.png --points 10000 --iters 1000

# 2. Full dataset (expects training/my_dataset/original/*.png)
python gbn_data_gen.py --data_path training/my_dataset --n_points 1024

# 3. Stress dataset + HDF5 (expects exactly one image in original/)
python gbn_stress_test_gen.py --data_path training/data_stress --count 1024 --n_points 1024
```

---

## Notes / Validation

- GBN is stochastic, so individual point coordinates differ between runs, but
  the statistical (blue-noise) properties are stable and reproducible.
- Points concentrate in dark regions and stay sparse in light regions, with
  good minimum spacing and no clumping.
- If output is empty or all-zero, the binary was almost certainly compiled with
  the wrong `-arch` flag for the GPU -- recompile with the correct compute
  capability.

## External References

- Web Page: https://abdallagafar.com/publications/gbn/
- GitHub: https://github.com/Atrix256/GaussianBlueNoise
