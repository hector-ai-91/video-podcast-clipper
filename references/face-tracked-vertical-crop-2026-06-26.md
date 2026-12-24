# Face-Tracked Vertical Crop — Implementation Reference

**Created**: 2026-06-26 from an example solo-episode session
**Severity**: CRITICAL — wrong crop approach produces letterboxed output that users reject

## Problem

Source video is 16:9 landscape (1920x1080). Target is 9:16 vertical (1080x1920). Naive approach:
```
scale=w=1080:h=1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2
```
This produces **black letterbox bars** top and bottom. User explicitly rejected this.

## Solution: Face-Tracked Crop

Detect speaker's face using MediaPipe, crop a vertical strip at the face position, scale to output resolution.

### Correct API (MediaPipe 0.10.x)

```python
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

base_options = python.BaseOptions(
    model_asset_path='/path/to/models/mediapipe/face_landmarker_v2_with_blendshapes.task'
)
options = vision.FaceLandmarkerOptions(
    base_options=base_options,
    running_mode=vision.RunningMode.VIDEO,
    num_faces=1,
    min_face_detection_confidence=0.3,
    min_face_presence_confidence=0.3,
    min_tracking_confidence=0.3,
)
detector = vision.FaceLandmarker.create_from_options(options)
```

### WRONG APIs (do NOT use)

```python
# ❌ MediaPipe 0.10.x removed this module
mp.solutions.face_detection  # AttributeError
mp.solutions.FaceDetector    # AttributeError

# ❌ Blaze Face Short Range .tflite with Tasks API FaceDetector
# Returns null detections even with min_detection_confidence=0.1
# The model file format is incompatible with the Tasks API in 0.10.x
```

### Crop Math

For 1920x1080 source → 1080x1920 output:
- `crop_w = int(1080 * 9 / 16)` = 607
- `crop_h = 1080`
- `crop_x = int(face_cx * 1920 - 0.38 * 607)` — face at 38% from left (rule of thirds)
- `crop_x = clamp(crop_x, 0, 1920 - 607)`

FaceLandmarker returns normalized coordinates (0-1 range). `face_cx = 0.44` means 44% from left edge.

### FFmpeg Command

```
crop=607:1080:<avg_crop_x>:0,scale=1080:1920
```

### Detection Stats (example episode)

- 637/704 frames detected (90.5%)
- Face X range: 540-772px (source width 1920)
- Mean crop_x: 652px
- Face barely moves (±50px typical for talking-head)
- Static per-clip crop is sufficient; no animated keyframes needed

### Model Location

- FaceLandmarker task: `/path/to/models/mediapipe/face_landmarker_v2_with_blendshapes.task`
- Blaze Face (legacy): `/path/to/models/legacy/blaze_face_short_range.tflite` (DO NOT USE)
