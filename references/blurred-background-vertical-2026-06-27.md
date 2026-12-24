# Blurred-Background Vertical Crop — Example Guest Session

**Created:** 2026-06-27  
**Context:** Example Guest episode — guest wore a hat (ball cap) that made face-tracked crop impractical. Close crop would cut off the hat in unnatural ways.

## When to Blur Instead of Face-Track

Face-tracked crop works when the speaker's face is the unambiguous focal point and the frame doesn't need to show hats/significant headroom. Blurred-background is appropriate when:

1. **Headwear causes bad crops** — hats, caps, helmets get cut off by the 9:16 crop window, looking unnatural
2. **Multiple speakers** — no single face to track per clip segment
3. **Wide gestures** — speaker's hands exit the crop frame frequently
4. **Low face detection rate** — &lt;50% of frames detected by MediaPipe FaceLandmarker
5. **User explicitly requests it** — some users prefer the softer aesthetic

## FFmpeg Filtergraph

```bash
ffmpeg -i horizontal_clip.mp4 \
  -vf "split[orig][blur];\
       [blur]scale=1080:1920,boxblur=20:5[bg];\
       [orig]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920[fg];\
       [bg][fg]overlay=(W-w)/2:(H-h)/2" \
  -c:v libx264 -preset fast -crf 23 \
  -c:a aac -b:a 128k -movflags +faststart \
  vertical_clip.mp4
```

**How it works:**
- `split[orig][blur]` — duplicate the frame
- `[blur]scale=1080:1920,boxblur=20:5[bg]` — scale up to fill 9:16 and apply heavy box blur (radius 20, power 5)
- `[orig]scale...crop=1080:1920[fg]` — scale the original to fill 9:16 (cropping edges) then crop to center 1080×1920
- `[bg][fg]overlay` — composite the sharp center crop over the blurred full-frame background

## Results from Example Guest Session

| Clip | Horizontal Duration | Vertical Size | Quality |
|------|-------------------|:-------------:|:--------|
| Clip 1 | 54.0s | 13.6 MB | Good |
| Clip 2 | 58.0s | 13.7 MB | Good |
| Clip 3 | 58.0s | 15.1 MB | Good |
| Clip 4 | 43.0s | 12.0 MB | Good |
| Clip 5 | 56.0s | 15.3 MB | Good |
| Clip 6 | 58.0s | 14.1 MB | Good |

All verticals at 1080×1920, CRF 23, AAC 128kbps. No captions.

## Two-Pass Workflow

Blurred-background is computationally heavier than face-track crop. The recommended workflow:

1. **Pass 1:** Extract all horizontal clips at CRF 18 (source quality) from HLS or full download
2. **Pass 2:** For each horizontal, apply the blurred-background filter to create the vertical version

This avoids running the complex filtergraph on the full source video, which would be slower and more error-prone.

## Trade-offs vs Face-Tracked Crop

| Factor | Face-Tracked | Blurred-Background |
|--------|-------------|-------------------|
| Processing time | Fast (single crop) | ~2x slower (complex filtergraph) |
| Hat/headroom handling | Poor — cuts headwear | Good — full head visible |
| Aesthetic | Clean, professional | Softer, "social clip" look |
| Implementation | MediaPipe detection + FFmpeg crop | Pure FFmpeg (no ML needed) |
| File size (1080×1920, CRF 23) | Smaller | Slightly larger (blur adds data) |