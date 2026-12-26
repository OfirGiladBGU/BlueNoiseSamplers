
# Weighted Voronoi Stippling

![](article/boots-montage.png)

This is a replication of the following article:

*Weighted Voronoi Stippling*, Adrian Secord. In: Proceedings of the 2nd
International Symposium on Non-photorealistic Animation and
Rendering. NPAR ’02. ACM, 2002, pp. 37– 43.

where the author introduced a *techniques for generating stipple drawings from
grayscale images using weighted centroidal Voronoi diagrams* as in *the
traditional artistic technique of stippling that places small dots of ink onto
paper such that their density give the impression of tone*.


## Pre-requisites

This replication has been written and tested on OSX 10.12 (Sierra) using the
following packages:

 * Python 3.6.0
 * Numpy 1.12.0
 * Scipy 0.18.1
 * Matplotlib 2.0.0
 * tqdm 4.11.2
 * Pillow 4.0.0
 
Original data is in the data directory and you can also obtain it from
[Adrian Secord homepage](http://cs.nyu.edu/~ajsecord/npar2002/StipplingOriginals.zip).

## Usage

```
 usage: stippler.py [--n_iter n] [--n_point n] [--save] [--force]
                    [--pointsize min,max] [--figsize w,h]
                    [--display] [--interactive] file

 Weighted Vororonoi Stippler

 positional arguments:
   file                  Density image filename

 optional arguments:
   -h, --help            show this help message and exit
   --n_iter n            Maximum number of iterations
   --n_point n           Number of points
   --pointsize (min,max) (min,max)
                         Point mix/max size for final display
   --figsize w,h         Figure size
   --force               Force recomputation
   --save                Save computed points
   --display             Display final result
   --interactive         Display intermediate results (slower)
```

## Changes in this repository

[`code/`](code/) is Nicolas P. Rougier's replication as published
([ReScience-Archives/Rougier-2017](https://github.com/ReScience-Archives/Rougier-2017), BSD license).
[`scripts/`](scripts/) is our version of it; see [`scripts/README.md`](scripts/README.md) for the options.

**Faster centroid step (`scripts/voronoi.py`).** The Voronoi diagram is still computed exactly on the CPU with
`scipy.spatial.Voronoi`. What we changed is the weighted centroid of the cells, which the original computes one
cell at a time in Python. It is now computed for all cells of an iteration in one batch, with a backend chosen
by `--accelerator`:

| `--accelerator` | Centroid step |
|---|---|
| `none` | the original per-cell code |
| `numpy` | all cells at once with NumPy |
| `numba` | cell outlines and sums compiled with Numba (CPU) |
| `cuda` | sums on the GPU with PyTorch; the Voronoi diagram stays on the CPU |

If the requested backend is not installed, the code falls back to the CPU path with a warning.

**Dataset generator (`scripts/wvs_data_gen.py`).** A batch tool around the stippler:

- reads a folder of images and writes `source/`, a target folder, `prompt.json` and per-image timings;
- upscales the density to about 500 pixels per Voronoi cell (`--zoom`), never below the input size;
- composites transparent images onto white, and can resize, preprocess and invert the input;
- writes the exact point coordinates as `.npy` (`(N, 2)`, x then y, in `[0, 1)`, y down) next to the 1-bit
  stipple image;
- skips images whose outputs exist, so an interrupted run can be resumed.

The number of points is not enforced: the generator writes the points the solver returns and prints a warning
when that is not the requested count.

For a version of the same method that runs entirely on the GPU, see [`WVS_Swingline`](../WVS_Swingline/).
