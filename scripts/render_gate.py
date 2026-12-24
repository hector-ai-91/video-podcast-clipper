#!/usr/bin/env python3
"""Pixel gate for review renders: lockup expiry, layout, caption extent.

    python3 render_gate.py out/*.mp4 --layout band
    python3 render_gate.py out/A_fill-*_540x960.mp4 --layout full --no-title

Grabs t=1.2 s (lockup live) and t=3.4 s (lockup expired) from each file and checks:

  * the gold bar fills exactly --bar-rows rows inside the lockup band and is GONE at 3.4 s
  * the headline is gone at 3.4 s
  * band: the pad above and below the picture is brand navy (sampled at the right margin,
    because left-aligned headline ink occupies the frame's left half)
  * full: there is no navy pad at all - the picture runs edge to edge
  * band only: caption ink stays inside the horizontal margins

--no-title skips the bar/headline assertions for a clip rendered without a lockup.
Exits 1 if any file fails; prints one line per file.
"""
import argparse
import glob
import os
import subprocess
import sys

from PIL import Image

NAVY = (8, 20, 38)
GOLD = (245, 193, 93)


def grab(path, t):
    out = f"/tmp/rg_{abs(hash((path, t)))}.png"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t}", "-i", path,
                    "-frames:v", "1", out], check=True)
    return Image.open(out).convert("RGB")


def is_navy(p):
    return all(abs(p[i] - NAVY[i]) <= 8 for i in range(3))


def near_gold(p):
    return all(abs(p[i] - GOLD[i]) <= 25 for i in range(3))


def rows_with(im, fn, y0, y1, minpx=100):
    px = im.load()
    w = im.size[0]
    return [y for y in range(y0, y1) if sum(1 for x in range(w) if fn(px[x, y])) >= minpx]


def bright_px(im, y0, y1, th=200):
    px = im.load()
    w = im.size[0]
    return sum(1 for y in range(y0, y1) for x in range(w) if min(px[x, y]) > th)


def col_extent(im, y0, y1, th=170):
    px = im.load()
    cols = [x for x in range(im.size[0]) if any(min(px[x, y]) > th for y in range(y0, y1))]
    return (min(cols), max(cols)) if cols else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--layout", choices=["band", "full"], default="band")
    ap.add_argument("--no-title", action="store_true")
    ap.add_argument("--bar-rows", type=int, default=8)
    ap.add_argument("--lockup", nargs=2, type=int, default=[150, 320])
    ap.add_argument("--captions", nargs=2, type=int, default=[700, 960])
    ap.add_argument("--width", type=int, default=540)
    ap.add_argument("--height", type=int, default=960)
    a = ap.parse_args()

    files = [f for pat in a.files for f in glob.glob(pat)] or []
    if not files:
        print("no files matched")
        return 1

    fails = []
    for f in sorted(files):
        live, gone = grab(f, 1.2), grab(f, 3.4)
        p1, p4 = live.load(), gone.load()
        w, h = live.size
        size = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                               "stream=width,height", "-of", "csv=s=x:p=0", f],
                              capture_output=True, text=True).stdout.strip()

        bar1 = bar4 = []
        head1 = head4 = 0
        title_ok = True
        if not a.no_title:
            bar1 = rows_with(live, near_gold, *a.lockup)
            bar4 = rows_with(gone, near_gold, *a.lockup)
            head1 = bright_px(live, 0, a.lockup[0])
            head4 = bright_px(gone, 0, a.lockup[0])
            title_ok = len(bar1) == a.bar_rows and not bar4 and head1 > 500 and head4 < 50

        margin_x = w - 5
        pad_rows = sum(1 for y in list(range(0, a.lockup[1] + 8)) + list(range(h - 320, h))
                       if is_navy(p1[margin_x, y]))
        layout_ok = pad_rows > 300 if a.layout == "band" else pad_rows < 40

        ext = col_extent(live, *a.captions)
        cap_ok = True
        if a.layout == "band":
            cap_ok = bool(ext) and ext[0] >= 15 and ext[1] <= w - 15

        res_ok = size == f"{a.width}x{a.height}"
        ok = title_ok and layout_ok and cap_ok and res_ok
        if not ok:
            fails.append(f)
        print(f"{os.path.basename(f):46s} {size:8s} bar {len(bar1)}->{len(bar4)} "
              f"head {head1}->{head4} pad {pad_rows} cap {ext} "
              f"{'PASS' if ok else 'FAIL'}")

    print("FAILS:", fails)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
