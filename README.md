# BlueNoiseSamplers

Stippling samplers that turn a grayscale image into a point set with a prescribed number of points. Each folder
holds one method: the original code (with its own license), our changes, and Python scripts with a common
dataset layout.

| Folder | Method | Runs on | Based on | License of the code |
|---|---|---|---|---|
| [`BNOT/`](BNOT/) | Blue Noise through Optimal Transport (de Goes et al. 2012) | CPU | the original `ibnot` code, ported to a headless CLI | GPL-3.0 ([`BNOT/COPYING`](BNOT/COPYING)) |
| [`GBN/`](GBN/) | Gaussian Blue Noise (Ahmed et al. 2022) | GPU (CUDA) | [Atrix256/GaussianBlueNoise](https://github.com/Atrix256/GaussianBlueNoise) | MIT ([`GBN/LICENSE`](GBN/LICENSE)) |
| [`WVS_Rougier-2017/`](WVS_Rougier-2017/) | Weighted Voronoi Stippling (Secord 2002) | CPU (optional GPU centroid step) | [ReScience-Archives/Rougier-2017](https://github.com/ReScience-Archives/Rougier-2017) | BSD ([`WVS_Rougier-2017/code/LICENSE.txt`](WVS_Rougier-2017/code/LICENSE.txt)) |
| [`WVS_Swingline/`](WVS_Swingline/) | Weighted Voronoi Stippling (Secord 2002) | GPU (OpenGL) | [mkeeter/Swingline](https://github.com/mkeeter/Swingline) | GPL-2.0-or-later ([`WVS_Swingline/code/LICENSE`](WVS_Swingline/code/LICENSE)) |

Each method is a separate program under its own license; the folders do not link against each other.

## Common layout

```
<Method>/
├── README.md            what the method is and what we changed
├── <original code>      as published by its authors
└── scripts/
    ├── README.md        options of the scripts
    └── <name>_data_gen.py   dataset generator
```

The dataset generators share one layout: they read `<data_path>/original/` (or `source/`), and write
`<data_path>/source/`, a target folder with one stipple image and one `.npy` point file per input, per-image
timings, and a `prompt.json` manifest. Point files are `(N, 2)` float64 arrays, x then y, in `[0, 1)`, with y
increasing downward.

| Method | Dataset generator |
|---|---|
| BNOT | `BNOT/scripts/bnot_data_gen.py` |
| GBN | `GBN/scripts/gbn_data_gen.py` |
| WVS (Rougier) | `WVS_Rougier-2017/scripts/wvs_data_gen.py` |
| WVS (Swingline) | `WVS_Swingline/scripts/swingline_data_gen.py` |

## Used by

[StippleDiffusion](https://github.com/OfirGiladBGU/StippleDiffusion) uses these samplers to generate its
exemplar stipples and as runtime baselines.
