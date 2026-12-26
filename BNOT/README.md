# BNOT

`BNOT` is a cleaned, headless baseline for capacity-constrained stippling derived from the original BNOT (`Blue Noise through Optimal Transport`) `ibnot` implementation.

This repo is intended for internal group use and student experimentation. The shared tool lives in [`ibnot_cli/`](ibnot_cli).

## What Is Included

- Headless C++ source for `ibnot_new_cli`
- Repo-local Conda environment bootstrap
- Smoke-test input data
- A few example outputs in `ibnot_cli/results/`

## Quick Start

Assumptions:

- Linux or WSL
- Miniconda available at the default path, or `CONDA_EXE` set explicitly

Create the local environment:

```bash
cd ibnot_cli
./setup_env.sh
```

Build:

```bash
conda run --prefix ../.conda/ibnot_cli cmake -S . -B build -G Ninja -DCMAKE_PREFIX_PATH=../.conda/ibnot_cli
conda run --prefix ../.conda/ibnot_cli cmake --build build
```

Run the built CLI:

```bash
conda run --prefix ../.conda/ibnot_cli ./build/ibnot_new_cli --help
```

Smoke test:

```bash
conda run --prefix ../.conda/ibnot_cli ./build/ibnot_new_cli \
  --image testdata/smoke_8x8.pgm \
  --num-sites 16 \
  --seed 7 \
  --max-iters 10 \
  --max-newton-iters 20 \
  --output smoke_result.eps \
  --stats smoke_result.txt
```

## Deployment

This repo supports two sharing paths:

- build from source inside the repo-local Conda environment
- use the Linux prebuilt binary under `ibnot_cli/prebuilt/linux-x86_64/`

### Prebuilt Linux Binary

The prebuilt binary is intended for Linux/WSL users in the group who are willing
to create the expected repo-local Conda environment but do not want to compile
the CLI themselves.

Expected setup:

```bash
cd ibnot_cli
./setup_env.sh
```

Then run the bundled binary from the repo root:

```bash
./ibnot_cli/prebuilt/linux-x86_64/ibnot_new_cli --help
```

The current prebuilt package assumes the repo-local environment exists at
`.conda/ibnot_cli`.

### Inputs and Outputs

- Inputs: grayscale `.pgm`, optional `.dat` initial points
- Outputs: `.eps` and `.txt`; convert EPS to PNG separately if needed

## Sparse Solver

Every Newton step on the weights solves a sparse linear system. The solver is chosen at run time:

| `--sparse-solver` | What it is | Notes |
|---|---|---|
| `suitesparse_qr` (default) | SuiteSparseQR, the solver library of the original BNOT code | Fast at every size |
| `eigen_qr` | Eigen's `SparseQR`, the only solver in earlier versions of this port | Same point sets, but its time grows roughly cubically with the number of sites |

Whole-run time on one 512x512 icon image (1 thread, AMD EPYC 7702P, `--max-iters 25
--max-newton-iters 50`):

| Sites | `suitesparse_qr` | `eigen_qr` |
|---|---|---|
| 1,024 | 7 s | 10 s |
| 3,136 | 10 s | 130 s |
| 6,400 | 15 s | 1,206 s (20 min) |

The two solvers return the same Newton step, so the resulting point sets are the same: in these
runs the coordinates differed by less than one millionth of the mean site spacing.

`suitesparse_qr` needs SuiteSparse at build time (it is in `ibnot_cli/environment.yml`). To build
without it, configure with `-DIBNOT_WITH_SUITESPARSE=OFF`; only `eigen_qr` is then available.
The stats file records the solver used (`sparse_solver: ...`).

Note: `suitesparse_qr` returns the basic solution of the (singular) system, as `eigen_qr` does.
The original code returns the minimum-norm solution, which we found can stall on images with
large empty regions.

## Python Wrapper

A separate Python wrapper project lives in [`python/`](python). It does not bind
the CGAL core directly. It writes inputs, invokes the CLI as a subprocess, and
parses the emitted stats.

## Notes

- Current input format is grayscale `.pgm`.
- The shared folder is `ibnot_cli/`; the executable name remains `ibnot_new_cli`.
- The main supported path is `--weight-solver newton`.
- The `gd` path is kept for debugging, not as the preferred comparison mode.
- The prebuilt binary under `ibnot_cli/prebuilt/` predates `--sparse-solver` and contains only the
  Eigen solver; build from source to get `suitesparse_qr`.

See [`PROVENANCE.md`](PROVENANCE.md) for derivation and licensing context.
