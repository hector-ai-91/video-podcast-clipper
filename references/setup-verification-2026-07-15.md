# Setup Verification — 2026-07-15

## Environment
- **User:** a standard non-root user (no sudo)
- **OS:** Debian 13 (based on ffmpeg 7.1.4-0+deb13u1)
- **Profile:** example
- **Python:** 3.13.5 via uv-managed venv at `/path/to/workspace/.venv`

## Verified Tools

| Tool | Version | Path |
|------|---------|------|
| ffmpeg | 7.1.4 | `/usr/bin/ffmpeg` |
| ffprobe | 7.1.4 | `/usr/bin/ffprobe` |
| curl | system | `/usr/bin/curl` |
| pkill | system | `/usr/bin/pkill` |
| uv | 0.11.6 | `/usr/local/bin/uv` |

## Python Packages (installed in venv)

```
opencv-python==5.0.0
mediapipe==0.10.35
requests==2.34.2
numpy==2.5.1
```

## MediaPipe GL Library Workaround

MediaPipe's C bindings require `libGLESv2.so.2` and `libEGL.so.1` which are NOT available system-wide on this headless VPS. The fix:

**Source:** a Chromium/Playwright bundle's `libGLESv2.so` and `libEGL.so`

**Copied to:** `/path/to/workspace/.local/lib/` with soname symlinks: `libGLESv2.so.2 → libGLESv2.so`, `libEGL.so.1 → libEGL.so`

**Usage:** `export LD_LIBRARY_PATH="/path/to/workspace/.local/lib:$LD_LIBRARY_PATH"` before any Python code that imports/uses MediaPipe.

**Verification:** MediaPipe FaceLandmarker loads successfully via XNNPACK CPU delegate. ANGLE/X display warnings appear in stderr but are harmless (headless server).

## MediaPipe Model

- **File:** `face_landmarker_v2_with_blendshapes.task`
- **Path:** `/path/to/models/mediapipe/`
- **Size:** 3.6MB
- **Source:** `https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task`

## Descript API

- **Path:** `/path/to/scripts/descript/descript_api.py`
- **Import:** `sys.path.insert(0, '/path/to/scripts/descript')` then `from descript_api import DescriptClient`
- **Note:** The `/path/to/scripts/descript/` copy is the canonical one.

## Working Directories

| Purpose | Path | Status |
|---------|------|--------|
| Episode temp work | `/path/to/work/temp_ep/` | Writable |
| Rendered output | `/path/to/work/temp_ep/rendered/<slug>/` | Created per episode |
| Final delivery | `/path/to/deliveries/<Guest-Show>/` | Created per guest |

## FFmpeg Render Pipeline Verified

- Crop: `crop=607:1080:<x>:0,scale=1080:1920` — produces correct 1080x1920
- CRF 20 quality level works
- `-movflags +faststart` works
- Log-to-file pattern (`> /tmp/render.log 2>&1`) works (no SIGPIPE)
