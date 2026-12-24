# Variable-framing FFmpeg shorts — worked example (example episode)

A master that cuts between tighter shots of one speaker and a locked-off wide
two-shot. 3 shorts delivered. Everything below is measured, not assumed.

## The rule this example exists to teach

**Never infer a shot's framing from a failed face detection.** Face detectors
return nothing in two very different situations: a genuine wide shot (faces too
small) *and* a tighter shot whose subject has been cropped out of frame. Treating
both as "wide" is how a medium shot silently inherits a wide crop and the
subject's head lands outside the frame.

## Measured geometry (locked-off cameras — holds for the whole episode)

| framing | speaker's head cx |
|---|---|
| close-up / medium | 0.436–0.492 (Speaker A) |
| wide two-shot | **Speaker A 0.275** (the speaker), Speaker B 0.725 |

Crop width 606 (ffmpeg needs even dimensions, so 606 not 607); crop x puts the
ACTIVE speaker's head on the 38 % mark: `x = round(cx·1920 − 0.38·606)`, clamped
to `0 … 1920 − 606`.

Confirm the active speaker per window from the word-level transcript before
choosing a side — here Speaker A spoke 126:1 and 122:1 in the two wide windows, so the
wide crop tracks the speaker on the left and never pans to the other speaker.

## Cut each window as its own input; do not use a time expression

A `crop=...:'if(lt(t,A),X,Y)'` expression is fragile: it depends on the filter's
`t` matching the intended local clock, and one wrong assumption silently applies
the wrong crop for seconds. Cut per-window inputs and `concat` instead — the crop
that applies to a window then cannot drift:

```bash
ffmpeg -y -v error \
  -ss 745.98 -t 19.14 -i master.mp4 \
  -ss 765.12 -t 30.63 -i master.mp4 \
  -i lockup.png -filter_complex "\
[0:v]crop=606:1080:645:0,setsar=1,fps=24[a];\
[1:v]crop=606:1080:298:0,setsar=1,fps=24[b];\
[a][b]concat=n=2:v=1:a=0[cv];\
[0:a][1:a]concat=n=2:v=0:a=1[ca];\
[cv]scale=1080:1920:flags=lanczos,setsar=1[v0];\
[v0][2:v]overlay=22:36[vo];\
[vo]subtitles=clip.ass:fontsdir=/path/fonts[vf]" \
  -map "[vf]" -map "[ca]" \
  -c:v libx264 -preset slow -crf 24 -maxrate 2.8M -bufsize 5.6M \
  -pix_fmt yuv420p -profile:v main -level 4.0 \
  -c:a aac -b:a 128k -ar 48000 \
  -map_chapters -1 -map_metadata -1 -movflags +faststart out.mp4
```

One pass beats the old crop-then-scale two-pass route: no intermediate
generation loss, and the master can be deleted as soon as the render is done.

## Verify the crop that actually shipped

Do not trust the plan — brute-force match a rendered frame back to the master.
Resize both to a small greyscale proxy and search x over the frame:

```python
# frame from the output (606-wide crop scaled up) vs master at the same time
best = min(range(0, 1920-606+1, 3),
           key=lambda x: mse(proxy(master_frame[:, x:x+606]), proxy(out_frame)))
```

The best x should sit within a few px of the intended crop. This is what exposed
the defect in this job: `example_clip` at t=1.5 s matched master x=237 when the
window is a medium shot that needs x≈663 — no face in frame at 1.5 s, head at
cx 0.98 (jammed against the right edge) at 3 s.

## Reading head positions in wide shots

Face detectors fail on small faces, so read wide frames visually instead: build a
montage of master frames with vertical lines every 0.1 frame width, ask for each
man's head-centre x-fraction, and ask explicitly which man is on the left. Keep
such montages small (≤4 tiles at ~512×288) — larger ones time out the vision
call. Per-frame MediaPipe on the *rendered* output is still the right tool for
the tighter shots: expect the head at cx 0.31–0.50 for a 0.38 target, and treat
"no face" in a wide window as the expected signature of correct wide framing.

## Caption style measured off delivered shorts

Colours (taken from prior renders for this show, since the show profile marks caption
style "tbd"): orange `#DB7707`, blue `#0A81C8`. ASS colours are BGR:
`\c&H0777DB&` (orange), `\c&HC8810A&` (blue).

Style: `Example Sans`, Fontsize 96 at PlayRes 1080×1920, bold, white fill,
Outline 7, Shadow 3, Alignment 2, MarginV 232, WrapStyle 2 (no auto-wrap — the
wrap must therefore be enforced by the generator).

Lockup top-left at 22:36: white stacked `EXAMPLE / THREE / LINE`
(Example Sans Black, 34/46/50 px) plus an orange bar (30 px tall, `#DB7707`)
carrying `WITH EXAMPLE HOST` in Example Sans Medium 19 px. Built with
PIL — note the file is `ExampleSans-Bold.ttf` (hyphen) but `ExampleSansBlack-1.ttf`.

## Delivery constraint: inline playback caps at 25 MB

Some chat preview routes are image-only and cap at 25 MB, and do not carry `.mp4`;
a range-capable file-stream route carries video up to 100 MB. Two of the first renders
(27.2 MB, 25.1 MB) sat at or over 25 MB and would not play in the app. The
player-safe build targets ~2.2 Mbps (CRF 24, `main`, level 4.0, `-maxrate 2.8M`)
→ 12–14 MB for a 40–50 s short; keep a CRF 20 copy for platform uploads.

## The third stream is the chapter track, not junk

`ffprobe` may list `bin_data` (`codec_tag=text`, handler `SubtitleHandler`) — that
is the **MP4 chapter track** inherited from the master (Descript chapter markers,
visible via `ffprobe -show_chapters`). It is not an empty metadata track and it is
not stripped by `-dn`/`-sn`. To emit exactly two streams, pass
`-map_chapters -1 -map_metadata -1` (ffmpeg otherwise auto-maps input chapters and
rewrites them as that track).

## Caption QC actually run

- 15 frames sampled across 3 clips, caption band y 1380–1760, pure-white pixel
  x-extent measured: **no line overran the frame** after the wrap fix; the
  pre-fix build measured x 0–1079 (clipped edge to edge)
- exact text read back off a rendered frame matched the intended cue
- legibility confirmed on a frame where the speaker's pale shirt sat behind the text
- `ffprobe`: 1080×1920 / 24 fps, frame counts matching durations
