#!/usr/bin/env python3
"""Python wrapper of the headless Swingline binary (weighted Voronoi stippling on the GPU).

    from swingline import stipple
    points, info = stipple(gray, n_point=1024, n_iter=50)     # gray: (H, W) uint8, 255 = white paper

`points` is (N, 2) float64, x then y, in [0, 1), origin top-left, y increasing DOWNWARD: the same
convention as the .npy files of the other samplers in this repository. The binary is built on first
use (../headless/build.sh). The density is prepared like WVS_Rougier-2017/scripts/wvs_data_gen.py:
threshold, normalize to [0, 1], optional nearest-neighbour zoom to about 500 pixels per Voronoi cell.
"""
import os
import re
import subprocess
import tempfile
import time
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
HEADLESS = HERE.parent / "headless"
EXE = HEADLESS / "swingline_headless"
MAX_POINTS = 65535          # the binary stores counts and sizes in 16 bits
MAX_SIDE = 65535


def binary(exe=None):
    """Path of the binary; builds it when it is missing."""
    exe = Path(exe) if exe else EXE
    if not exe.exists():
        subprocess.run(["bash", str(HEADLESS / "build.sh")], check=True)
    return exe


def normalize(d):
    lo, hi = d.min(), d.max()
    return (d - lo) / (hi - lo) if hi - lo > 1e-5 else np.zeros_like(d)


def zoom_factor(n_point, shape):
    """About 500 pixels per Voronoi cell, integer, at least 1 (the rule of wvs_data_gen.py)."""
    return max(1, int(round(np.sqrt(n_point * 500 / (shape[0] * shape[1])))))


def stipple(gray, n_point, n_iter=50, white_weight=0.0, seed=None, zoom=True, threshold=255,
            invert_density=False, renderer=None, svg_path=None, exe=None):
    """Stipple one grayscale image. Returns (points, info).

    white_weight  weight of white paper in the density, 0 ... 1. 0 = paper attracts no points (as our
                  Rougier WVS); the original Swingline uses 0.01.
    seed          seed of the start points (rejection sampling); None = unseeded.
    renderer      required substring of the OpenGL renderer name, e.g. "NVIDIA" to refuse a software
                  renderer; None = the first EGL device that gives an OpenGL 3.3 context.
    info          zoom, raster, renderer, loop_seconds (the n_iter iterations alone), process_seconds
                  (the whole call of the binary), prepare_seconds (density and zoom, in Python).
    """
    if not 1 <= n_point <= MAX_POINTS:
        raise ValueError(f"n_point must be 1 ... {MAX_POINTS}, got {n_point}")
    t0 = time.perf_counter()
    d = np.asarray(gray, dtype=np.float32)
    if d.ndim != 2:
        raise ValueError(f"expected a 2D grayscale image, got shape {d.shape}")
    if invert_density:
        d = 255.0 - d
    z = zoom_factor(n_point, d.shape) if zoom else 1
    ink = 1.0 - normalize(np.minimum(d, threshold))             # 1 = full ink, 0 = white paper
    img = np.rint(255.0 * (1.0 - ink)).astype(np.uint8)
    if z > 1:
        img = np.ascontiguousarray(np.repeat(np.repeat(img, z, 0), z, 1))
    if max(img.shape) > MAX_SIDE:
        raise ValueError(f"zoomed raster {img.shape} is larger than {MAX_SIDE} pixels a side")
    prepare = time.perf_counter() - t0

    with tempfile.TemporaryDirectory(prefix="swingline_") as tmp:
        png, txt = os.path.join(tmp, "in.png"), os.path.join(tmp, "points.txt")
        Image.fromarray(img).save(png, compress_level=1)
        cmd = [str(binary(exe)), "-n", str(n_point), "-i", str(n_iter), "-w", repr(float(white_weight)), "-p", txt]
        if seed is not None:
            cmd += ["-s", str(int(seed))]
        if renderer:
            cmd += ["-g", renderer]
        if svg_path:
            cmd += ["-o", str(svg_path)]
        t0 = time.perf_counter()
        r = subprocess.run(cmd + [png], capture_output=True, text=True)
        process = time.perf_counter() - t0
        if r.returncode != 0 or not os.path.exists(txt):
            raise RuntimeError(f"swingline_headless failed (exit {r.returncode}):\n{r.stderr.strip()[-800:]}")
        points = np.loadtxt(txt, dtype=np.float64, ndmin=2)

    if points.shape != (n_point, 2) or not np.isfinite(points).all():
        raise RuntimeError(f"swingline_headless returned {points.shape} points, "
                           f"{int(np.isfinite(points).all(1).sum())} finite (expected {n_point})")
    loop = re.search(r"swingline_loop_seconds ([0-9.]+)", r.stderr)
    rend = re.search(r"swingline_renderer (.+)", r.stderr)
    info = dict(zoom=z, raster=tuple(img.shape), renderer=rend.group(1).strip() if rend else None,
                loop_seconds=float(loop.group(1)) if loop else None, process_seconds=process,
                prepare_seconds=prepare)
    return np.clip(points, 0.0, 1.0 - 1e-9), info
