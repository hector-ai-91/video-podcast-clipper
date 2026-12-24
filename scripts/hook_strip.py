#!/usr/bin/env python3
"""Dense reference-hook frame strip for a LOCAL video file.

Adapted from hook-steal-engine/strips.py (ericosiu/ai-marketing-skills,
MIT License, Copyright (c) 2026 Single Grain). The URL/yt-dlp download path,
the carousel-order command and the gateway pipeline were removed; this version
reads a local file only and labels the percentage frames explicitly.

Usage:
    python3 hook_strip.py <local-video> [--out DIR]

Extracts labelled JPEGs at 0/1/2/3s then 20/40/60/80% of duration, at the
video's native aspect (no crop, no scale), and writes a manifest.json.
Requires ffmpeg/ffprobe on PATH.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path


def fail(message):
    print(f"Error: {message}")
    sys.exit(1)


def probe(path):
    """Return (duration_seconds, width, height) for a local video."""
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "v:0",
             "-show_entries", "stream=width,height:format=duration",
             "-of", "json", str(path)],
            capture_output=True, text=True, check=True)
    except FileNotFoundError:
        fail("ffprobe not found. Install ffmpeg and put it on PATH.")
    except subprocess.CalledProcessError:
        fail(f"ffprobe could not read {path}.")
    data = json.loads(out.stdout)
    streams = data.get("streams") or []
    if not streams:
        fail(f"No video stream in {path}.")
    dur = float(data["format"]["duration"])
    return dur, int(streams[0]["width"]), int(streams[0]["height"])


def main():
    parser = argparse.ArgumentParser(
        description="Extract a labelled dense hook frame strip from a local video.")
    parser.add_argument("source", help="Local video file path.")
    parser.add_argument("--out", default="strips",
                        help="Output directory (default: strips).")
    args = parser.parse_args()

    video = Path(args.source)
    if not video.exists():
        fail(f"No such file: {video}")
    dur, width, height = probe(video)

    # 0/1/2/3s then 20/40/60/80% of duration.
    stamps = [(0.0, "0s"), (1.0, "1s"), (2.0, "2s"), (3.0, "3s"),
              (dur * 0.2, "20%"), (dur * 0.4, "40%"),
              (dur * 0.6, "60%"), (dur * 0.8, "80%")]

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    seen, made = set(), []
    for t, label in stamps:
        key = round(t, 2)
        if key in seen or t >= dur:
            continue
        seen.add(key)
        safe_label = label.replace("%", "pct")
        target = out_dir / f"frame_{len(made) + 1:02d}_{safe_label}.jpg"
        try:
            subprocess.run(
                ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.3f}",
                 "-i", str(video), "-frames:v", "1", "-q:v", "3", str(target)],
                check=True)
        except FileNotFoundError:
            fail("ffmpeg not found. Install ffmpeg and put it on PATH.")
        except subprocess.CalledProcessError:
            fail(f"ffmpeg failed at {label} on {video}.")
        if target.exists() and target.stat().st_size > 500:
            made.append({"file": target.name, "label": label,
                         "t_seconds": round(t, 3)})

    manifest = {"source": str(video), "duration_s": round(dur, 3),
                "width": width, "height": height, "frames": made}
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=1))
    print(json.dumps(manifest, indent=1))
    return 0 if made else 1


if __name__ == "__main__":
    sys.exit(main())
