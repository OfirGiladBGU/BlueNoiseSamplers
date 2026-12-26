# BNOT Scripts Documentation

**Method:** Blue Noise through Optimal Transport (BNOT)

`bnot_data_gen.py` builds a `source/`+`target/` stippling dataset by driving the
native BNOT CLI (`ibnot_new_cli`) through the Python wrapper in
`../python/src/ibnot_cli_wrapper.py`. The native solver places `num_sites`
points via semi-discrete optimal transport (Newton iterations) over a grayscale
density, and the script rasterizes the resulting points into binary stipple
images.

---

## Requirements

- **`bnot` conda environment** (see `bnot_environment.yml`) -- Python 3.11 plus
  the C/C++ toolchain (gcc/gxx, CMake, Ninja), CGAL, Boost, Eigen, SuiteSparse, `numpy`, and
  `Pillow`. The conda toolchain is what builds the native CLI.
- **Native CLI binary** `ibnot_new_cli`, expected at
  `../ibnot_cli/build/ibnot_new_cli` (built from the C++ sources in
  `ibnot_cli/`). If present it is auto-discovered; otherwise set the
  `IBNOT_CLI_BIN` env var or pass `--executable`.

Create the environment with:

```bash
conda env create -f bnot_environment.yml
conda activate bnot
```

The script auto-sets `IBNOT_CLI_BIN` to the repo-local build if it exists, so
in a normal checkout no extra configuration is needed.

---

## Scripts

> Scripts named `*_v2_all*` are experimental batch drivers and are intentionally
> not documented here.

### `bnot_data_gen.py` -- Dataset generator

**Pipeline (per image):**
1. Read an image from `<data_path>/source/`. (Unlike the GBN/WVS generators,
   BNOT reads from `source/` directly -- there is no `original/` fallback.)
2. Copy the original file into `source/` unchanged (preserving its colors); any
   resize/invert is applied only to a temporary PGM that is fed to the solver,
   so the original is never modified.
3. Run `ibnot_new_cli` via the wrapper to produce a `.dat` point file.
4. Rasterize the points to a binary stipple PNG in `<data_path>/target/`
   (white background, black one-pixel dots), sized to the source image.
5. Clean up intermediate `.dat` / stats files (unless kept) and optionally write
   per-image timings to `<data_path>/timestamps/`.

`<data_path>` must contain a `source/` subfolder with the input images;
`target/`, `timestamps/`, and `prompt.json` are created next to it.

**Crash recovery:** if the solver crashes mid-run, the script attempts to
rasterize a partial `.dat` file if one exists; otherwise the image is skipped.

**Usage:**
```bash
python bnot_data_gen.py --data_path experiments/outputs/my_dataset --num_sites 1024
```

Defaults are also defined at the top of `main()`; CLI flags override them.

**Options:**
| Option | Default | Description |
|--------|---------|-------------|
| `--data_path PATH` | (see script) | Dataset root containing a `source/` folder |
| `--n N` | -1 | Number of images to process; -1 = all |
| `--image_size W H` | None | Resize before inference; default keeps original size |
| `--num_sites N` | 1024 | Number of BNOT points (sites) |
| `--seed N` | 7 | Random seed for the solver |
| `--max_iters N` | 25 | Outer solver iterations |
| `--max_newton_iters N` | 50 | Inner Newton iterations |
| `--sparse_solver NAME` | `suitesparse_qr` | Linear solver of the Newton step: `suitesparse_qr` or `eigen_qr`. Same point sets; `eigen_qr` is far slower beyond ~2000 sites (see `../README.md`) |
| `--invert` | on | Invert grayscale source before inference |
| `--keep_pgm` | off | Keep the temporary input PGM |
| `--keep_stats` | on | Keep the solver stats `.txt` |
| `--track_time` | on | Write per-image timings to `timestamps/` |
| `--overwrite` | off | Overwrite existing source/target outputs |
| `--executable PATH` | auto | Path to `ibnot_new_cli`; defaults to repo-local discovery |

**Outputs:**
- `<data_path>/source/<name>.png` -- source image (copied unchanged)
- `<data_path>/target/<name>.png` -- binary stipple image
- `<data_path>/prompt.json` -- JSONL manifest (`source`, `target`, `prompt`)
- `<data_path>/timestamps/<name>.txt` -- per-stage timings (when `--track_time`)

---

## Quick Start

```bash
conda activate bnot

# Expects experiments/outputs/my_dataset/source/*.png to already exist
python bnot_data_gen.py --data_path experiments/outputs/my_dataset --num_sites 1024
```

---

## External References

- Web Page: https://geometry.caltech.edu/BlueNoise/
