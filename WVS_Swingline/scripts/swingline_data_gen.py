#!/usr/bin/env python3
"""Dataset generator for Swingline (weighted Voronoi stippling on the GPU).

Same dataset layout and options as WVS_Rougier-2017/scripts/wvs_data_gen.py:
reads <data_path>/original/ (or source/ when there is no original/), writes source/, <target_folder>/
(.png and .npy), timestamps/ and prompt.json.

    python swingline_data_gen.py --data_path my_dataset --n_point 1024 --n_iter 50
"""
import argparse
import os
import sys
import time

import numpy as np
import tqdm
from PIL import Image

try:
    import cv2  # only needed for --apply_preprocess
except Exception:
    cv2 = None

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import swingline  # noqa: E402

IMAGE_EXTENSIONS = ('.png', '.jpg', '.jpeg', '.bmp', '.tiff', '.gif')


def save_points_npy(points, out_path, n_expected=None):
    """Write canonical coordinates ((N, 2) float64, x then y, [0, 1), y down) atomically."""
    pts = np.asarray(points, dtype=np.float64)
    if pts.ndim != 2 or pts.shape[1] != 2:
        raise ValueError(f"expected (N, 2) points, got {pts.shape}")
    if n_expected is not None and len(pts) != n_expected:
        print(f"  [warn] wrote {len(pts)} points (expected {n_expected}): {out_path}")
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    tmp = str(out_path) + ".tmp"
    with open(tmp, "wb") as handle:
        np.save(handle, pts)
    os.replace(tmp, str(out_path))


# --- optional preprocessing, the same pipeline as wvs_data_gen.py / gbn_data_gen.py ---
def percentile_stretch(gray, p_low=1.0, p_high=99.0):
    lo, hi = np.percentile(gray, [p_low, p_high])
    if hi - lo < 1e-6:
        return gray.copy()
    out = (gray.astype(np.float32) - lo) * (255.0 / (hi - lo))
    return np.clip(out, 0, 255).astype(np.uint8)


def suppress_background(gray):
    g = gray.copy()
    _, bin_img = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    bin_img = cv2.morphologyEx(bin_img, cv2.MORPH_OPEN, k, iterations=1)
    bin_img = cv2.morphologyEx(bin_img, cv2.MORPH_CLOSE, k, iterations=1)
    h, w = bin_img.shape
    flood = bin_img.copy()
    cv2.floodFill(flood, np.zeros((h + 2, w + 2), dtype=np.uint8), (0, 0), 128)
    out = g.astype(np.float32)
    bg = flood == 128
    out[bg] = 0.30 * out[bg] + 0.70 * 255.0
    return np.clip(out, 0, 255).astype(np.uint8)


def preprocess_image(gray, do_bg_suppression=True):
    """Stretch -> CLAHE -> unsharp mask -> stretch -> optional background suppression."""
    if cv2 is None:
        raise RuntimeError("cv2 (opencv-python) is required for --apply_preprocess")
    x = percentile_stretch(gray, 1.0, 99.0)
    x = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8)).apply(x)
    blur = cv2.GaussianBlur(x, (0, 0), 1.4)
    x = np.clip(cv2.addWeighted(x.astype(np.float32), 2.5, blur.astype(np.float32), -1.5, 0), 0, 255).astype(np.uint8)
    x = percentile_stretch(x, 0.8, 99.2)
    return suppress_background(x) if do_bg_suppression else x


def load_gray_on_white(filename):
    """Open as grayscale; transparency is composited onto WHITE (plain convert('L') makes it black)."""
    img = Image.open(filename)
    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        img = img.convert("RGBA")
        img = Image.alpha_composite(Image.new("RGBA", img.size, (255, 255, 255, 255)), img)
    return img.convert("L")


def run(args):
    image = load_gray_on_white(args.filename)
    if args.image_size is not None and image.size != tuple(args.image_size):
        image = image.resize(size=tuple(args.image_size), resample=Image.LANCZOS)
    if args.apply_preprocess:
        image = Image.fromarray(preprocess_image(np.array(image), not args.disable_bg_suppression))
    if args.invert_image:
        image = Image.fromarray(255 - np.array(image))
    # When the input IS the source (no original/ folder), leave source/ as it is.
    if os.path.abspath(args.filename) != os.path.abspath(args.source_filename):
        image.save(args.source_filename)
    gray = np.array(image)
    H, W = gray.shape

    points, info = swingline.stipple(
        gray, args.n_point, n_iter=args.n_iter, white_weight=args.white_weight, seed=args.image_seed,
        zoom=args.zoom, threshold=args.threshold, invert_density=args.invert_density, renderer=args.renderer)

    if args.export_npy:
        save_points_npy(points, os.path.splitext(args.target_filename)[0] + ".npy", n_expected=args.n_point)
    if args.export_png:      # one-pixel dots, white background, black points
        x = np.clip(np.floor(points[:, 0] * W).astype(int), 0, W - 1)
        y = np.clip(np.floor(points[:, 1] * H).astype(int), 0, H - 1)
        mask = np.full((H, W), 255, dtype=np.uint8)
        mask[y, x] = 0
        Image.fromarray(mask, mode='L').convert('1').save(args.target_filename)
    return info


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--data_path', type=str, required=True, help="Dataset root with original/ or source/")
    parser.add_argument('--n', type=int, default=-1, help="Number of images to process; -1 = all")
    parser.add_argument('--n_iter', type=int, default=50, help="Lloyd relaxation iterations")
    parser.add_argument('--n_point', type=int, default=1024, help="Number of stipple points (at most 65535)")
    parser.add_argument('--threshold', type=int, default=255, help="Gray-level cap; values above become white")
    parser.add_argument('--white_weight', type=float, default=0.0,
                        help="Weight of white paper, 0 ... 1. 0 (default) matches WVS_Rougier-2017; "
                             "the original Swingline uses 0.01")
    parser.add_argument('--seed', type=int, default=0,
                        help="Base seed; image i uses seed + i. Negative = unseeded")
    parser.add_argument('--renderer', type=str, default=None,
                        help="Required substring of the OpenGL renderer name, e.g. NVIDIA (refuses a software renderer)")
    parser.add_argument('--target_folder', type=str, default="target",
                        help='Output folder name under --data_path (e.g. target_WVS_GPU_1024)')
    parser.add_argument('--overwrite', action=argparse.BooleanOptionalAction, default=False,
                        help='Re-run images whose target outputs already exist')
    parser.add_argument('--image_size', type=int, nargs=2, default=None, help="Resize input to W H")
    parser.add_argument('--invert_image', action=argparse.BooleanOptionalAction, default=False)
    parser.add_argument('--invert_density', action=argparse.BooleanOptionalAction, default=False)
    parser.add_argument('--apply_preprocess', action=argparse.BooleanOptionalAction, default=False,
                        help='Apply the GBN preprocessing pipeline to the source before stippling')
    parser.add_argument('--disable_bg_suppression', action=argparse.BooleanOptionalAction, default=False)
    parser.add_argument('--zoom', action=argparse.BooleanOptionalAction, default=True,
                        help="Upsample the density to about 500 pixels per Voronoi cell")
    parser.add_argument('--export_png', action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument('--export_npy', action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument('--track_time', action=argparse.BooleanOptionalAction, default=True,
                        help="Save the elapsed seconds per image to timestamps/")
    args = parser.parse_args()

    ORIGINAL_PATH = os.path.join(args.data_path, "original")
    SOURCE_PATH = os.path.join(args.data_path, "source")
    use_original = os.path.isdir(ORIGINAL_PATH)
    IMAGES_PATH = ORIGINAL_PATH if use_original else SOURCE_PATH
    if not os.path.isdir(IMAGES_PATH):
        raise FileNotFoundError(f"No 'original/' or 'source/' folder under: {args.data_path}")
    if not use_original and args.apply_preprocess:
        print("Note: no 'original/' folder -- reading from 'source/' and skipping --apply_preprocess.", file=sys.stderr)
        args.apply_preprocess = False
    TARGET_PATH = os.path.join(args.data_path, args.target_folder)
    JSON_PATH = os.path.join(args.data_path, "prompt.json")
    TIMESTAMPS_PATH = os.path.join(args.data_path, "timestamps")
    os.makedirs(SOURCE_PATH, exist_ok=True)
    os.makedirs(TARGET_PATH, exist_ok=True)

    image_files = sorted(
        os.path.relpath(os.path.join(root, f), IMAGES_PATH)
        for root, _, files in os.walk(IMAGES_PATH) for f in files if f.lower().endswith(IMAGE_EXTENSIONS))
    if not image_files:
        raise FileNotFoundError(f"No images found under: {IMAGES_PATH}")
    n = len(image_files) if args.n == -1 else min(args.n, len(image_files))

    swingline.binary()                                   # build before the first timed image
    for i in tqdm.tqdm(range(n)):
        stem = os.path.splitext(image_files[i])[0]
        args.filename = os.path.join(IMAGES_PATH, image_files[i])
        args.source_filename = os.path.join(SOURCE_PATH, stem + ".png")
        args.target_filename = os.path.join(TARGET_PATH, stem + ".png")
        args.image_seed = args.seed + i if args.seed >= 0 else None
        os.makedirs(os.path.dirname(args.source_filename), exist_ok=True)
        os.makedirs(os.path.dirname(args.target_filename), exist_ok=True)
        if not args.overwrite:
            ready = ((os.path.exists(args.target_filename) if args.export_png else True)
                     and (os.path.exists(os.path.splitext(args.target_filename)[0] + '.npy') if args.export_npy else True))
            if ready:
                continue
        start = time.time()
        run(args)
        if args.track_time:
            path = os.path.join(TIMESTAMPS_PATH, stem + ".txt")
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'w') as f:
                f.write(f"{time.time() - start:.6f}\n")

    with open(JSON_PATH, 'w') as f:                      # JSONL manifest, as wvs_data_gen.py writes it
        for i in range(n):
            stem = os.path.splitext(image_files[i])[0]
            f.write(f'{{"source": "source/{stem}.png", "target": "target/{stem}.png", "prompt": "Stippling"}}\n')


if __name__ == '__main__':
    main()
