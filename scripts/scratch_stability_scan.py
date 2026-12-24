#!/usr/bin/env python3
"""Scroll-stability census for a screenshare master — PIL only, no numpy.

Answers two questions, and they are different questions:

  1. CENSUS  — across the whole master, where are the static runs >= --min-run?
               (that list, minus windows already delivered, is the honest
               remaining clip pool; run it before promising 'more shorts')
  2. BOX     — inside one candidate window, is the picture still *in the exact
               crop rect that will ship*, and which seconds move?

Why the box matters: a diff box that overlaps the presenter overlay reports hand
gestures as page scroll, and a box offset from the render crop reports motion the
delivered file does not contain. Always pass `--rect` equal to the ffmpeg
`crop=W:H:X:Y` you will actually render.

Usage:
    # census over the whole master (default content box, webcam excluded)
    python3 scratch_stability_scan.py census --master master.mp4

    # per-second check of one candidate, on its real crop rect
    python3 scratch_stability_scan.py box --master master.mp4 \
        --rect 840:856:1050:170 --range 446,491 --thresh 1.5

Threshold: absolute mean-abs-diff, ~1.2-2.0 on a 480px-wide probe. Never a
percentile — a percentile manufactures the event rate you expect to find.
Report hot-second COUNT + timestamps to the user, not a window mean: a 3s scroll
inside a 30s window dilutes to ~2.7 and reads as 'fine' while the picture jumps.
"""
import argparse
import os
import subprocess
import tempfile

from PIL import Image, ImageChops, ImageStat

# Default measurement box in ORIGINAL pixels: tab strip (y<88), taskbar (y>=1032)
# and the bottom-left presenter overlay (x<=410) all excluded.
DEFAULT_RECT = (420, 100, 1900, 1020)


def extract(master, fps, scale_w, workdir):
    """1 fps grayscale-ish probe frames at scale_w, returned as sorted paths."""
    pattern = os.path.join(workdir, "%04d.png")
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", master,
           "-vf", f"fps={fps},scale={scale_w}:-2", pattern]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"ffmpeg failed: {r.stderr[-500:]}")
    return sorted(f for f in os.listdir(workdir) if f.endswith(".png"))


def scaled_box(rect, orig_w, scale_w):
    k = scale_w / float(orig_w)
    x, y, w, h = rect
    return (round(x * k), round(y * k), round((x + w) * k), round((y + h) * k))


def probe_size(path):
    with Image.open(path) as im:
        return im.size


def diffs(frames, workdir, box, start=1):
    """Mean-abs-diff between consecutive probe frames; index = second of the master."""
    out = []
    prev = None
    for i, name in enumerate(frames):
        with Image.open(os.path.join(workdir, name)) as im:
            cur = im.convert("L").crop(box)
        if prev is not None:
            d = ImageChops.difference(cur, prev)
            out.append((i, ImageStat.Stat(d).mean[0]))
        prev = cur
    return out


def census(series, thresh, min_run):
    runs = []
    start = None
    for sec, val in series:
        still = val < thresh
        if still and start is None:
            start = sec - 1
        if not still and start is not None:
            if (sec - 1) - start >= min_run:
                runs.append((start, sec - 1, (sec - 1) - start))
            start = None
    if start is not None:
        last = series[-1][0]
        if last - start >= min_run:
            runs.append((start, last, last - start))
    return sorted(runs, key=lambda r: -r[2])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["census", "box"])
    ap.add_argument("--master", required=True)
    ap.add_argument("--fps", type=float, default=1.0)
    ap.add_argument("--scale", type=int, default=480, help="probe width in px")
    ap.add_argument("--rect", default=None, help="W:H:X:Y in original pixels")
    ap.add_argument("--orig-width", type=int, default=1920)
    ap.add_argument("--thresh", type=float, default=1.2)
    ap.add_argument("--min-run", type=int, default=25)
    ap.add_argument("--range", default=None, help="a,b seconds to report (box mode)")
    args = ap.parse_args()

    if args.rect:
        w, h, x, y = (int(v) for v in args.rect.split(":"))
        rect = (x, y, w, h)
    else:
        rect = DEFAULT_RECT

    with tempfile.TemporaryDirectory() as workdir:
        frames = extract(args.master, args.fps, args.scale, workdir)
        pw, _ = probe_size(os.path.join(workdir, frames[0]))
        box = scaled_box(rect, args.orig_width, pw)
        print(f"master={args.master} probe={len(frames)} frames @ {args.fps}fps "
              f"({pw}px wide)  rect={rect} -> box={box}")
        series = diffs(frames, workdir, box)

    if args.mode == "census":
        runs = census(series, args.thresh, args.min_run)
        print(f"static runs >= {args.min_run}s (thresh {args.thresh}):")
        for a, b, d in runs:
            print(f"   {a:4d} - {b:4d}   {d}s")
        if not runs:
            print("   none — every window this long moves; do not promise a still cut")
        hot = [(s, round(v, 1)) for s, v in series if v >= args.thresh]
        print(f"\nmoving seconds: {len(hot)} of {len(series)} "
              f"({100.0 * len(hot) / max(1, len(series)):.0f}%)")
        return

    if args.range:
        a, b = (int(v) for v in args.range.split(","))
        series = [(s, v) for s, v in series if a <= s <= b]
    hot = [(s, round(v, 1)) for s, v in series if v >= args.thresh]
    vals = [v for _, v in series]
    print(f"window {series[0][0]}-{series[-1][0]}s  max={max(vals):.2f} "
          f"mean={sum(vals) / len(vals):.2f}  moving_seconds={len(hot)}")
    if hot:
        print("   hot: " + ", ".join(f"{s}({v})" for s, v in hot))
        print("   -> quote the count and these timestamps, never the mean alone")
    else:
        print("   -> frame-still in the shipping crop")


if __name__ == "__main__":
    main()
