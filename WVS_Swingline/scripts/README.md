# WVS Swingline Scripts Documentation

**Method:** Weighted Voronoi Stippling (WVS) on the GPU, through the headless Swingline binary.

---

## Requirements

- The binary `../headless/swingline_headless`. It is built on first use by `bash ../headless/build.sh`, which
  needs `gcc` and the EGL / OpenGL headers (system packages or `swingline_environment.yml`).
- A GPU with an OpenGL 3.3 driver that offers EGL (for example the NVIDIA driver on a headless node).
- Python: `numpy`, `Pillow`, `tqdm`; `opencv-python` only for `--apply_preprocess`.

```bash
conda env create -f swingline_environment.yml
conda activate swingline
```

---

## Scripts

### 1. `swingline_data_gen.py` -- Dataset generator (main tool)

Same dataset layout as `WVS_Rougier-2017/scripts/wvs_data_gen.py`.

**Pipeline (per image):**
1. Read an image from `<data_path>/original/` (or `source/` when there is no `original/`), convert to
   grayscale (transparency becomes white), optionally resize, preprocess and invert.
2. Save it to `<data_path>/source/`.
3. Build the density as the Rougier WVS scripts do: threshold, normalize, and with `--zoom` upscale
   (nearest neighbour) to about 500 pixels per Voronoi cell.
4. Run the binary: start points by rejection sampling, then `--n_iter` Lloyd iterations on the GPU.
5. Write the points to `<data_path>/<target_folder>/` as `.npy` and as a 1-bit stipple `.png`, and the elapsed
   seconds to `<data_path>/timestamps/`.

**Usage:**
```bash
python swingline_data_gen.py --data_path experiments/outputs/my_dataset --n_point 1024 --n_iter 50
```

**Options:**
| Option | Default | Description |
|--------|---------|-------------|
| `--data_path PATH` | (required) | Dataset root containing `original/` or `source/` |
| `--n N` | -1 | Number of images to process; -1 = all |
| `--n_iter N` | 50 | Lloyd relaxation iterations |
| `--n_point N` | 1024 | Number of stipple points (at most 65,535) |
| `--threshold N` | 255 | Gray-level cap; values above become white |
| `--white_weight W` | 0.0 | Weight of white paper, 0 ... 1. 0 matches the Rougier WVS; the original Swingline uses 0.01 |
| `--seed N` | 0 | Base seed; image *i* uses `seed + i`. Negative = unseeded |
| `--renderer NAME` | (any) | Required substring of the OpenGL renderer name, e.g. `NVIDIA` |
| `--target_folder NAME` | target | Output folder under `--data_path` |
| `--image_size W H` | (keep) | Resize the input |
| `--invert_image` | off | Invert the saved source image |
| `--invert_density` | off | Invert the density used for relaxation |
| `--apply_preprocess` | off | GBN preprocessing of the source before stippling |
| `--disable_bg_suppression` | off | Skip the background-suppression step of the preprocess |
| `--zoom` | on | Upscale the density to about 500 pixels per cell |
| `--export_png` / `--export_npy` | on | Which target files to write |
| `--overwrite` | off | Re-run images whose outputs exist (default: skip them, to resume) |
| `--track_time` | on | Write per-image timing to `timestamps/` |

**Outputs:**
- `<data_path>/source/<name>.png` -- source image
- `<data_path>/<target_folder>/<name>.npy` -- points, `(N, 2)` float64, x then y, in `[0, 1)`, y down
- `<data_path>/<target_folder>/<name>.png` -- 1-bit stipple image (one pixel per point)
- `<data_path>/prompt.json` -- JSONL manifest (`source`, `target`, `prompt`)
- `<data_path>/timestamps/<name>.txt` -- elapsed seconds (density preparation, the whole call of the binary
  and writing the outputs)

### 2. `swingline.py` -- Python wrapper (library)

```python
from swingline import stipple
points, info = stipple(gray, n_point=1024, n_iter=50, white_weight=0.0, seed=1, renderer="NVIDIA")
```

`gray` is a `(H, W)` uint8 array (255 = white paper). `points` is `(N, 2)` in `[0, 1)`, y down. `info` holds
the zoom, the raster size, the renderer name and three times: `prepare_seconds` (density and zoom),
`process_seconds` (the whole call of the binary, including its start-up) and `loop_seconds` (the iterations
alone).

---

## External References

- Swingline: https://github.com/mkeeter/Swingline and https://www.mattkeeter.com/projects/swingline/
- Paper: https://www.cs.ubc.ca/labs/imager/tr/2002/secord2002b/secord.2002b.pdf
