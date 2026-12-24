---
name: clip-extraction-best-practices
description: "Use when cutting or rendering a podcast clip or short. Word-aligned boundaries, Descript transcripts, ffmpeg render gates."
version: 1.0.0
category: media
severity: CRITICAL
---

# Podcast Clip Extraction — Best Practices (MANDATORY)

**⚠️ CRITICAL: This skill MUST be loaded on every clip extraction. No ad-hoc FFmpeg commands. No shortcuts.**

## When to Use
EVERY time an operator or agent extracts a clip from a source video. No exceptions.

## Prerequisites — Environment Setup

This skill runs on a headless Linux workstation or server as a non-root user. Before starting a clip extraction session, verify:

### Python Virtual Environment
```bash
source /path/to/workspace/.venv/bin/activate
```
If venv doesn't exist:
```bash
cd /path/to/workspace && uv venv && source .venv/bin/activate
uv pip install opencv-python mediapipe requests numpy
```

### MediaPipe Face Landmarker Model
```bash
ls /path/to/models/mediapipe/face_landmarker_v2_with_blendshapes.task
```
If missing:
```bash
mkdir -p /path/to/models/mediapipe
curl -sL -o /path/to/models/mediapipe/face_landmarker_v2_with_blendshapes.task \
  "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task"
```

### MediaPipe GL Library (Headless VPS Workaround)
On this headless VPS, MediaPipe's C bindings need `libGLESv2.so.2` and `libEGL.so.1` (not installed system-wide). The fix uses Chromium's bundled copies:
```bash
export LD_LIBRARY_PATH="/path/to/workspace/.local/lib:$LD_LIBRARY_PATH"
```
Always set `LD_LIBRARY_PATH` before running any Python code that loads MediaPipe. Without it you get:
```
OSError: libGLESv2.so.2: cannot open shared object file
```

### Descript API Import Path
```python
import sys
sys.path.insert(0, '/path/to/workspace/scripts/descript')
from descript_api import DescriptClient
```

### Working Directories
```bash
mkdir -p /path/to/work/temp_ep                    # episode working dir
mkdir -p /path/to/deliveries   # final delivery dir
```

## The 11 Pitfalls You Must Avoid

### 1. Arbitrary Timestamps
**NEVER** use rounded-second timestamps (e.g., `-ss 593`). Always find the EXACT word in the Descript transcript and use its millisecond-precise `startTime`/`endTime`.

❌ `ffmpeg -ss 593 -t 42 ...` — lands mid-word
✅ `ffmpeg -ss 599.82 -t 98.4 ...` — word-aligned

### 2. Descript Transcript Gaps
If the word-level transcript has gaps (60+ seconds of no words), use block-level speaker boundaries instead. Don't assume silence.

### 3. User Text vs Descript Text Mismatch
Match by KEY PHRASES, not word-by-word. The user's text defines the CONTENT; the Descript transcript defines the TIMING.

### 4. "Keep Length" Ambiguity
When the user provides exact text, the TEXT takes priority over duration comments.

### 5. Multiple Competing FFmpeg Processes
**ALWAYS** kill existing FFmpeg before starting new batch:
```bash
pkill -f "ffmpeg.*source.mp4" 2>/dev/null
sleep 1
```
**A timed-out tool call is an orphan source, not a stopped job.** The harness kills the wrapper shell and leaves the encoder running; the retry then opens the same output path, and the two writers produce a 48-byte stub plus a batch that appears to stall at the same file twice. List live encoders (`ps -eo pid,etime,args | grep "[f]ffmpeg"`) and kill them by pid before restarting, and make batch jobs resumable by skipping any output whose `ffprobe` duration already matches — otherwise one timeout costs the whole batch. Never kill with a pkill pattern containing the script path you just typed; it matches your own shell.

### 6. Piping FFmpeg Through tail/grep
**NEVER** pipe FFmpeg output. It causes SIGPIPE and corrupts the moov atom.
❌ `ffmpeg ... 2>&1 | tail -3`
✅ `ffmpeg ... > /tmp/render.log 2>&1; tail -5 /tmp/render.log`

### 7. Discord File Size Limits
Create Discord versions at 540x960, crf 23, targeting 5-15MB.

### 8. Re-encoding from Already-Encoded Files
Always re-render from the ORIGINAL source.mp4, never from intermediate files.

### 9. Wrong Skill for the Job
When the user says "run the clipping process on this episode" with a Descript URL, use **THIS** skill (`clip-extraction-best-practices`). Do NOT load or use:
- `premiere-plugin-dev` — that's for Premiere Pro UXP plugin development, not episode clipping
- `content-pipeline` — that's for the full content production loop (render → host → tracker), not ad-hoc clipping

The clipping process = resolve Descript URL → publish → extract transcript → find word-aligned boundaries → render vertical clips with FFmpeg.

### 10. Large Source Video — Google Drive Streaming Alternative

When the source video is too large to fully download (e.g., 3GB file on a VPS with ~2.6GB free), use HLS streaming from Google Drive to extract only the needed segments instead of downloading the full MP4 first.

**The problem:** `curl -L -o source.mp4 <drive_url>` downloads the ENTIRE file before FFmpeg can start extracting clips. This fails when the file exceeds available disk space.

**The fix — HLS streaming extraction:**

```bash
# 1. Get the share page URL from Descript publish output
share_url="https://share.descript.com/view/<slug>"

# 2. Scrape the share page HTML to find the HLS playlist URL
curl -sL "$share_url" > share_page.html
# Look for the .m3u8 URL in the HTML — typically a CloudFront or GCS HLS manifest
# Pattern: "https://*.cloudfront.net/*.m3u8" or similar

# 3. Get the HLS playlist (may be a nested master → media playlist)
hls_master=$(grep -oP 'https?://[^"'"'"' ]+\.m3u8[^"'"'"' ]*' share_page.html | head -1)
# Download the master playlist, find the highest quality variant
# Download the media playlist for segment URLs

# 4. Generate a concat demuxer file with just the segments for each clip
#    Use FFprobe on the HLS playlist to map clip times to segment indices
#    Then create a concat file referencing only those segments

# 5. Extract each clip
ffmpeg -y -f concat -safe 0 -i concat_<clip>.txt \
  -c:v libx264 -preset fast -crf 18 \
  -c:a aac -b:a 128k -movflags +faststart \
  output_clip.mp4 > /tmp/render.log 2>&1
```

**Key details:**
- The Descript share page HTML contains the HLS manifest URL as a JSON blob in the page
- HLS segments are .ts files (typically 2-10s each)
- Each vertical clip needs its own concat file listing just the segments in its time range
- After extracting horizontal clips via HLS, render vertical versions from the horizontal masters (second pass)
- This avoids downloading the full 3GB source — only the ~100MB of segments you actually need

**Pitfall: HLS URL expires.** The share page HLS URLs also expire (~24h like the download URL). Extract the manifest and all segment URLs immediately after publishing.

**Pitfall: Segment alignment.** HLS segment boundaries may not align perfectly with your desired clip boundaries. Add 2-3 seconds of padding on each side and trim to exact boundaries in the final render pass:
```bash
# First pass: extract wider range via concat
# Second pass: trim to exact word-boundary timestamps
ffmpeg -y -ss <start_pad> -i rough_concat.mp4 -t <exact_duration> -c copy final_clip.mp4
```

### 11. Descript Upload Rate Limiting (429)
The Descript upload endpoint (`POST /v1/jobs/import/project_media`) has SEPARATE, stricter rate limits than the publish endpoint. After uploading 2-3 files in quick succession, you WILL get 429 "too many requests" errors. This is session-scoped.

**Fix:**
- Wait 120s between upload attempts (not 60s — the rate limit window is longer than you think)
- Create a fresh `DescriptClient()` instance before each retry (resets session pool)
- Use 30s gaps between successful uploads to avoid triggering the limit
- If you get 409 "already exists", the file was uploaded successfully — skip it

**Pitfall: Upload ≠ processing.** A 200 response on the PUT means the file landed in GCS. Descript still needs to process it before it appears in the project UI. The API may return empty `media_files` for several minutes after upload.

### 12. Native Descript shorts (agent_edit) — the source's wide shots will wreck your framing

When the user says "run these through Descript's AI" / "make the shorts natively" / "put them in the same Descript project", do NOT render with ffmpeg. Use `agent_edit()` to create short compositions **inside the episode's own project** (that IS what "same Descript project" means — shorts live alongside the episode comp, next to the editors' existing shorts).

**The trap:** an episode composition usually cuts between a guest close-up and a WIDE two-shot of the set. If a short's time range spans a wide stretch, the vertical crop shows set/desk/monitor with **no face in frame** — the short looks broken and an editor will reject it. Longer ranges are the worst offenders.

**Do this:**
1. **Build a framing map before choosing ranges.** Pull the episode's direct MP4 from a share page (`"original":{"url":"https://..."}`) and sample frames every 4–6s across candidate windows with `ffmpeg -ss <t> -i <url> -frames:v 1` (streaming seek works; no full download). Tile them (`-filter_complex tile=6xN`) and classify each frame as guest-close-up vs wide.
2. **Only cut from verified continuous close-up windows.** Prefer short, tight ranges over long arcs that cross a cut.
3. Tell the agent explicitly: "keep the GUEST in close-up and in frame for the whole duration" and name the wide stretches to avoid.

**The agent does not reliably self-verify.** It reports framing/caption checks it did not actually make (observed 2026-10-14: it returned two face-less shorts, and twice said it "could not confirm the captions" — the exports did carry them). **Verify the exported MP4, never the agent's report:** publish, download, dense-sample frames (every 4s), and check face-in-frame + burned-in captions with `vision_analyze`. Ask the agent to also capture start/middle/end frames as its own gate, but still verify yourself.

**Cost/speed (verified 2026-10-14):** ~48 credits for 5 shorts (≈10/short), job ~6 min, publish+download ~4 min each. Publish 429s are common when another session is publishing — retry with a fresh `DescriptClient()` and ~120s gaps.

**Hook/title overlay placement (vertical shorts).** The upper third sits on the guest's forehead and eyes; true vertical centre (50%) also fails, because a seated guest's close-up fills the middle of the 9:16 crop, so a centred hook lands on the mouth and chin. Put the block in a **lower-middle band roughly 65–75% of frame height** — below the chin, clearly above the burned-in captions (~83–85%) — and shrink the font (90→80 worked) with a width-capped text box rather than let a wide line reach the frame edges. Verify with frames at 1s/2s/3s: block inside band, no contact with hair or face, clear gap to captions, nothing clipped at left/right. The agent reports its placement from text-box geometry, not measured pixels — the frame check is the truth.

**Reuse existing publishes instead of re-exporting:** `GET /projects/{id}` returns a `publishes[]` array with `share_url` + `composition_id` for every prior export. Scrape the newest share page for the word-level transcript (no fresh publish needed) and to confirm which composition is live.

See `references/descript-native-shorts-2026-10-14.md`.

### 13. "Natively" is ambiguous — confirm the pipeline BEFORE rendering

"Make the shorts natively" / "run these through Descript's AI" / "same project as the episode" → **Descript-side via `agent_edit()`** (Pitfall 12), ~10 credits/short. "Render with FFmpeg" / "our own pipeline" / "no Descript credits" → the FFmpeg route below. If the user's wording could mean either and it is not already settled in this session, **ask before rendering** — the two routes produce different artifacts, and one full render cycle is wasted otherwise. A truncated clarify reply is NOT a confirmation; re-ask.

### 14. Burned captions: five failure modes that only appear on screen

Caption text bugs are invisible in a cue listing. All four below shipped past a text review and were only caught by reading pixels back off rendered frames.

1. **Punctuated fillers survive a drop-list.** Key the lookup on the punctuation-stripped token, never the raw one: `"Um,"`/`"Uh-huh."` are not `"um"`/`"uh-huh"`.
2. **Multi-word ASR repairs must run on the WORD STREAM, before cues are built.** A per-cue regex silently misses every repair that straddles a cue boundary ("the intentional find your golden silence mom moment" was split across two cues and never matched).
3. **A re-wrap fallback that splits by word count ignores the character budget** → a 31-char line renders edge-to-edge (measured x 0–1079 of 1080) and is clipped at both ends. Wrap on characters only — and **budget the line in measured pixels, not chars**: libass renders Montserrat-Bold at 0.635 × PIL(76px) width, so a 20-char cap still produces 572 px lines ("happened to me in my") that clip at 540; wrap to a pixel width (540: ~670 PIL-76 px = ~425 px rendered, inside the 440 px MarginL 90/R 110 column) and prove it by burning the ASS on a black 540x960 clip and scanning bright columns (x must stay 50–485).
4. **Clarity edits need cue-level timestamps, not word-level.** Timestamp each cue, keep each retained word's own time, and never carry words past the out point — then text edits cannot break sync.
5. **Duplicate overlapping segments burn a non-word onto the screen.** ASR can emit two segments covering the same audio (same `startTime` within ~0.5 s, overlapping text), and where the overlap straddles a proper noun the token that survives is not a word at all — "my name is Jordan **soThe.** Rivera" sat in a delivered master's word list and on its live share page without anyone noticing, because nothing text-level flags it. Before burning captions over a region, scan for segment pairs whose windows overlap and keep one; and treat any token that is not a dictionary word sitting inside an overlap as suspect until you have checked the audio. Harmless for windows that start later in the episode, permanent once it is pixels.

**Audit method (do this on every caption job):** take the sample times from the **cue sheet**, not a fixed interval — walk the `.ass` cue midpoints and include every cue that carries a colour override, or the gold-emphasis frames fall between samples and a correct render reads back as "no gold anywhere". Sample 5+ frames per clip, crop the caption band (`y 1380–1760` on 1080×1920), keep the mask inside that band and count a column only when it holds >2 bright pixels, then measure the x-extent of white pixels — channels **>200, not >245**: a pure-white test tuned on one raster reports "no text" on the same overlay after a 1080 encode, which reads as missing captions. Before concluding an overlay is absent, cross-check a row histogram of the lower third; real captions show a contiguous block of bright rows at any threshold. Target ≤ 960 px wide (1080 − 2 × MarginL/R 60). Anything reaching x ≤ 4 or ≥ 1075 is clipped — re-wrap and re-render. Capture two adjacent lines in one band so the crop cannot silently truncate text into a passing reading. **Derive the band's top edge from the layout, never from the constant above:** where an element sits above the captions — a screenshare panel band ends ≈785 on 540×960 — a band starting higher measures UI pixels, and a 502 px "caption" spanning to x=539 of 540 reads as a line clipped at both ends that is not there. When any measurement says a caption touches the frame edge, open that frame and read it before re-wrapping; a false clipped verdict costs a re-wrap plus a full re-render. **A blank-frame caption scan must count white body text OR the yellow active word, not gray > 235**: a single-word karaoke page is 100% yellow (gray ≈ 208), so a bright-gray test reads that page as blank and invents a defect. Butt-join every caption event to the next start and scan per frame — a 0.01 s gap between events leaves a blank caption frame at 29.97 fps.

**Over a light background the black outline is what carries legibility** — verify at least one frame where bright video sits behind the text.

### 15. Sources that cut between close-up and wide framing

A master that alternates close-up and wide two-shot breaks any single static crop: from the wide framing the subject is off-centre and can fall out of frame entirely at every cut. Per-shot crops fix this and jump invisibly because each jump lands on a real cut.

1. **Find shot boundaries by frame-diff at 8 fps** on 96×54 grayscale frames, threshold at the 97th percentile, merging cuts closer than 0.8 s. `select='gt(scene,0.35)'` found **zero** cuts in a studio interview master — do not rely on it.
2. **NEVER infer a shot's framing from a failed face detection.** A detector returns nothing in two opposite situations: a genuine wide shot (faces too small) *and* a tighter shot whose subject the crop has already cut out. In this job a medium-shot window with no detected face inherited the wide crop, and the speaker's head landed past the right edge — no face at t=1.5 s, head at cx 0.98 at t=3 s. Classify framing from the master instead: MediaPipe on the *uncropped* frame per second, then a labelled 0.1-grid frame read for the windows where the detector is silent, asking explicitly *which man is on the left*.
3. **Cut each window as its own `-ss/-t` input and `concat`; do not use a `crop=...:'if(lt(t,A),X,Y)'` expression.** Expressions depend on the filter's `t` matching the intended local clock, and one wrong assumption applies the wrong crop for seconds without any error. Per-window inputs cannot drift.
4. **Verify the crop that actually shipped — do not trust the plan.** Brute-force match a rendered frame back to the master (resize both to a small greyscale proxy, search x across the frame): the best x must land within a few px of the intended crop. This is what exposed the defect above.
5. Confirm the crop geometry once (camera locked off = positions hold across the whole episode), then reuse it for every clip from that episode.
6. Choose the crop side from the **active speaker** in the word-level transcript for that window, not from which head is larger — in the wide two-shot the speaker was the guest on the left (cx 0.275) and the other man sat at 0.725.

- `references/variable-framing-ffmpeg-shorts.md`
- `references/short-title-and-captions.md` — Title (top, 3s only) + burned-caption treatment: ASS styles, `&HBBGGRR` colour codes, inline per-word gold, the `BorderStyle=3` invisible-box trap, and pixel-count verification that the title expired.

### 16. PIP masters: classify layout before choosing a window

Some episodes are **picture-in-picture for their entire length** — the host is a webcam
overlay on a screen share, never a full-frame camera (example show "Podcast Production in an App",
2026-10-20). A face-tracked 9:16 crop then has two very different outcomes depending on
how big the overlay is at that moment:

- overlay **large / centre** (e.g. `f001-f004`, `f021-f024` at 15s sampling) → a tight
  head-and-shoulders vertical; this is the only place a face crop works
- overlay **small / corner** → a 607px-wide crop is mostly UI with a stamp-sized host,
  which is the face-less-short failure in a new costume

Build the map from sampled frames (15s is enough to find the layout *changes*), then
choose windows only from large-overlay stretches. **Re-check the layout at each candidate
window's own timestamps, not just on the map** — the switch is usually one-way (the large
overlay ends and a corner PiP runs for the rest of the episode), so a face crop proven on
one clip silently returns a crop full of UI on the next one only a minute later. Note that
the transition between the
two is usually a **soft cut or a scene marker**, not a hard frame cut: `scene>0.30` found
**zero** transitions across 587s, and `scene>0.08` found 43 of which a third were cursor
noise. Descript markers do not export in `txt`, `srt` or `markdown` either. Classify from
frames, never from a cut detector.

Screenshare passages are a separate decision, not a fallback. **Default for this user: the
whole frame, letterboxed.** A crop into the panel being discussed does read page titles and
pill labels at 540, and it was the earlier default — the user moved off it:
*"we need to have the full video visible so we'll have the bars on top and bottom to fit
everything… just change the background video's size"* — and approved the result as-is
("these new shorts look great"). Do not "improve" it back to a panel crop on your own
judgement; the trade below is a decision he has already made.

**The band is a default, not a policy — "make it fill the frame, no bars" is a fresh instruction that
overrides it.** On a deck/PiP master that request has two readings and they are not interchangeable: a
**blurred fill** (the whole 16:9 inset over a blurred copy of itself) fills every pixel with nothing
lost, while a **centre crop** fills the frame with the picture and cuts the left and right of a
left-aligned slide into broken words (`BOOK…`, `ailure mod…`). Render **both**, label them and
recommend the blur; guessing one costs a full re-render and he may mean the other. The lockup and
captions are identical in both — only the background treatment changes.

Geometry that shipped and was accepted: scale the 1920×1080 frame **whole** to 540 wide,
`pad` it to 540×960 at `y=328` on brand navy `0x081426`, and leave the approved lockup
untouched — headline at its usual margin, gold eyebrow bar at `y 217`, captions in the
standard lower band. The same layout at 1080 is exactly ×2: `1080×608` band at `y=656`, bar
`x 52 y 434 h 16`, headline `128px`, caption marginV `216`. The frame lands at **native
width with no upscale**, unlike a 9:16 face crop out of a corner-cam master.

State the trade instead of re-litigating it: two thirds of the canvas is flat bar, so the UI
is smaller than in a panel crop and page body text is not readable at review size. That is
the cost of "everything visible" and it is the user's call. Verify the band survived the pad
as a true 16:9 — measure the rows and columns that are not navy; 540×304 is aspect 1.776.
If a panel crop is ever wanted again, the browser chrome strip must come off the top of the
window and the bottom margin must sit below the last line of the block being discussed.

**Do not build a motion tracker for a scrolling page without measuring the scroll.** Sample
the content panel at 1 fps and take the frame-to-frame mean absolute difference: on a
real screenshare master the distribution is **bimodal** — static frames land at 1.5–3.0, a
scroll spikes to 24–28 with nothing between — and scrolls arrive every 6–7 s with static
runs up to 30–51 s. That is a discrete event you cut around, so **one static crop per
scroll-stable segment** costs an order of magnitude less than continuous tracking and
jumps invisibly when the segment boundary is a real scroll. Threshold on **absolute**
values, never a percentile: an 85th-percentile threshold manufactures a 15% event rate by
construction and will "prove" whatever static share you expected.

**Measure the box that ships, and report hot seconds — never a window mean.** Diff the exact
crop rect you will render (scaled into the probe raster), with the presenter overlay outside
the box: a box that overlaps the webcam reads hand gestures as page scroll, and a box offset
from the crop reports motion the delivered file does not show. Then count the seconds that
cross the threshold and name them (`6 moving seconds at 202–210`) — a mean over a 30 s window
dilutes a 3 s scroll to 2.7 and reads as "fine" while the picture visibly jumps. Every
stability number quoted to the user must carry its rect, because a number without its box
cannot be re-checked and will not survive the next measurement: four clips reported as
"dy = 0" turned out to hold for exactly one of them once each was measured on its own crop.

**Census the whole master before promising more clips from it.** Run the 1 fps scan across
the full duration and list every static run ≥ 25 s: that list minus the windows already
delivered IS the honest remaining pool. Confirming four clips are each stable is not the
same as knowing how many more exist — when the census returns three runs in a 10-minute
screencast and two are already used, the well is dry and the correct answer is "no fifth
without a new take or a re-record with the page held still", not another preview.
`scripts/scratch_stability_scan.py` runs both the census and the per-clip box measurement
(PIL `ImageChops` + `ImageStat`; no numpy in the project venv).

Re-measure a delivered render before repeating a quality claim about it, and when the fresh
numbers contradict what you told the user, print both and correct yourself in the same
message — a reviewer who watches the file will find the motion you claimed was absent.

### 17. Flub scanning needs three passes, not one

Restart-marker detection (a pause followed by the same opening words) catches abandoned
takes. It does **not** catch what a human editor actually removes. Measured on one
11-minute solo episode: restarts found 6 sites; the human's own pass found **8 more**,
all of them inside single transcript blocks with no pause to key on —

1. **doubled phrase inside one block** ("it is a great, it is a great") — the hardest for a
   cross-block detector, and the class most likely to be wrongly deferred as "rhetorical"
   (the reviewer cut the one I deferred; propose these, don't queue them for a human)
2. **dangling clause** — ends mid-idea with no predicate or pay-off
3. **point already made** — a restatement of something said moments earlier
4. **verbal tic** — "just", "you know", "this is just really"

He removed **no content** in any of the 8, and both long holds survived — consistent with
surgical-only taste. Scan for all four before calling a master clean.

### 18. A logged window is not the render's window — align the transcript to the `.ass`

Batch logs record the in/out used when a clip was cut. Re-cutting the master, or nudging one short to fix framing, moves those windows and nobody updates the log. A transcript derived from the logged window then opens the page a sentence early or drops the short's first line — the video is right and the page is wrong, which is exactly the kind of miss a reviewer reads as carelessness.

**The render is ground truth.** The first `.ass` `Dialogue` is baked into that MP4, so it *is* the first words spoken:

1. Rebuild the final-cut word stream: `edl.json` spans applied to the Descript word timings (`words.json`), accumulating `(out-in)` per span — Descript timings are source-clock, not final-cut.
2. Take the first `.ass` `Dialogue`, strip `{\...}` overrides and `\N`, normalise to lowercase alphanumerics.
3. Slide that phrase (8–9 tokens) across the stream and keep the best-scoring offset; accept only `>= len-1` matches and fail loudly below that.
4. Slice from that offset to `offset + ffprobe duration`, then sentence-split on terminal punctuation. Capitalise the first character — these cuts legitimately begin mid-clause, so the raw slice starts lowercase.

A 50 s short's window is worth checking this way on every re-render: one stale entry in an eight-window table is invisible until the transcript is read against the audio.

### 19. Review-note revisions on a delivered short (vN → vN+1)

A review round ("remove the second 'like' at 5 s", "reduce the pause at 19 s", "cut the double take,
keep one clean pass") changes only what was asked and proves the rest is untouched. Full recipe:
`references/short-revision-rounds.md`.

- **Check the delivered vN file against its build constants before rebuilding from them.** A prior
  round can render one variant and update `SPANS`/report afterwards; verify that reads `crop` from
  `meta.json`, never from the pixels, so the disagreement ships silently. Face width per span (base
  960-wide ≈ 28–30 %W, 1.20× punch 800-wide ≈ 34–38 %W) or SIFT `estimateAffinePartial2D` between the
  two renders (scale = crop-width ratio) settles it in one probe. Re-crop to the constants only when
  that fixes a defect the prior file actually had; otherwise match the delivered file and flag it.
- **Removing material inside a span makes TWO new joins; plan both before rendering.** The same-crop
  head jump is `Δ%W = (nose_after − nose_before) / crop_width × 100` — independent of crop x, so
  shifting the crop re-centres and never removes it. A displacement over ~4 %W of the crop width
  needs a scale change (move the span into the punch block, or out), or different source points.
  Measure nose on the uncompressed master per candidate crop before choosing blocks; render once.
- **A pause trim is usually cutting more than a pause.** A caption page holding two words for 2+ s
  is not proof of silence — the source window can hold untranscribed speech (an off-mic "Yeah",
  crosstalk). Check the RMS envelope over the whole window and cut that too.
- **Caption-only vs timeline cut is a reported choice.** When the note allows either, take caption-only
  for natural spoken repetition: drop the display word by index and strip the trailing comma from the
  previous token, rebuild the ASS on the same span clock, leave spans/audio untouched; say which one
  you did. For a real timeline edit, place `src_in`/`src_out` in a 20 ms-RMS local minimum and confirm
  the rendered cut reads ≤ −44 dB both sides.
- **Prove untouched spans with the verify diff.** Copy the previous round's verify script; the cuts
  whose source join and crop are unchanged must report identical Δnose / ratio / frame-diff. A cut
  that moved where nothing was meant to change is a boundary or crop you altered by accident.
- **Audit the rendered file, not the plan, and flag honestly:** a same-framing Δnose over the 3.8 %W
  benchmark is reported with its numbers, cause and what a fix would cost — even when it is inherent
  to the note.

## Correct Workflow (Follow Exactly)

### Step 0: Load Show Profile (MANDATORY)

**First read `references/brand-systems.md`.** Brands often run **two** brand
systems — the social/show system (Space Grotesk / Inter / Newsreader, brand blue
`#3E63F5`, mode-dependent gold) and the website/UI system (Raleway / Lato,
`#85BCEA`). Show assets use the **social** system; the website's own design-tokens
file is disqualified for video. Mixing them produces no error, just the wrong-looking short.

Before anything else, load `/path/to/show_profiles/<CODE>.json` (mirror of the show-profiles database `Show Profile` field) AND read the show's `Branding Guidelines` field (mirrored at `/path/to/show_profiles/<CODE>.branding.md`). Together they lock layout, palette, fonts, caption style, crop rule, lower-thirds/end-cards, and verify gates for that show.

- Branding rules in the guidelines are binding: exact palettes where confirmed, font assignments, mandatory elements (title wrappers, end-card closers), and compliance gates (never mimic another company's look; scrub all client data; never expose IPs, system names or layouts; exact title spelling is a hard QA gate, never transcript variants).
- `palette_hint` hexes are reference only — confirm from show masters (Adobe templates, Drive asset folders) before export. Never reconstruct logos/type from screenshots.
- If any field is `"tbd"` or in `needs`, STOP and ask the user — never guess brand specs.

- If any field is `"tbd"` (caption font/colors/style, layout confirm), STOP and ask the user — never guess brand specs.
- Captions are ALWAYS burned in, per-show style (2026-09-03 decision). `captions.burned=false` is not a valid profile state.
- `crop.forbidden` (`scale_pad_letterbox`, `center_crop_blind`) must never appear in any FFmpeg filtergraph. The dashboard worker's `scale+pad` path is deprecated.
- After rendering, if the tracker and mirror disagree, the mirror file wins and the tracker must be updated to match.

### Step 1: Resolve the Episode → Source Video + Transcript

**For `web.descript.com/<project_id>/<hint>` URLs** (the episode clipping use case):

```python
from descript_api import DescriptClient
client = DescriptClient()

# 1. Resolve URL
info = client.resolve_web_url(url)
comp = info['matched_composition']
project_id = info['project']['id']
comp_id = comp['id']

# 2. Publish → get share URL + download URL
result = client.publish_project(project_id, comp_id)
job_id = result['job_id']
final = client.wait_for_job(job_id, timeout=900)
share_url = final['result']['share_url']       # share.descript.com/view/<slug>
download_url = final['result']['download_url']  # GCS MP4, expires 24h

# 3. Download source video immediately
os.makedirs('/path/to/work/temp_ep', exist_ok=True)
os.makedirs('/path/to/work/temp_ep/rendered/<slug>', exist_ok=True)
curl -L -o "/path/to/work/temp_ep/<slug>-source.mp4" "<download_url>"

# 4. Extract word-level transcript from share page
#    The transcript URL is embedded in the share page HTML as JSON metadata
import requests, re
r = requests.get(share_url, timeout=30)
m = re.search('"transcript"\s*:\s*\{\s*"url"\s*:\s*"([^"]+)"', r.text)
transcript_url = html.unescape(m.group(1))
tdata = requests.get(transcript_url, timeout=30).json()
with open('/path/to/work/temp_ep/<slug>-transcript.json', 'w') as f:
    json.dump(tdata, f)
```

**Word-level timings live in the share page itself — use this before chasing `transcript.json`.**
`POST /v1/export/transcript` only emits `txt|markdown|html|rtf|docx|srt` (`format:"words"` is a 400),
and `include_speaker_labels` must be `off|changes|every_paragraph`. The signed `transcript.json`
URL advertised in the share page **404s** when the publish exists but the export has not produced
that object yet. The per-word data is already in the page: parse
`<script type="application/json" id="document">` and read
`mediaRefs[0].voiceover.metadata.alignment` → `[{word, startTime, endTime, speaker}]`. Confirm its
clock is the composition's (untrimmed audio) by comparing the last word's `endTime` against the
SRT/comp duration before anchoring a single boundary to it.

**CRITICAL: Download the video and transcript IMMEDIATELY after publish.** The download URL expires in ~24h and the transcript URL is time-limited (~12h).

**When local scratch has been cleaned, recover the master instead of reporting blocked.**
The approved master is kept on Google Drive under a name that states its duration and
approval state (`<date>_<Episode> … APPROVED MASTER <dur>s.mp4`), and its file id belongs in
the job notes for exactly this case: download by id, confirm `ffprobe` duration matches the
cut log, then re-cut. Before probing guessed review-host URLs for it, read the existing
render scripts' `SRC` constant — the last working render names the master's real location,
and a 404 on a guessed filename proves nothing.

**Stale-export gate — run this before choosing a single window.** An exported file is only as current as the composition it came from, and an editor can save a new cut after the export. Compare the delivered file's `ffprobe` duration and `last-modified` against `GET /v1/projects/{id}` composition `duration` and project `updated_at`; a file older than the project, or one whose duration differs from the live comp by more than frame rounding, is from a superseded edit. **Everything shifts after a cut** — every window, every chapter anchor, every transcript timestamp — so re-render and re-pull the transcript instead of adjusting offsets by hand. The fastest tell is a phrase the editor says they removed still being present in the word JSON: search for it rather than trusting the file's name or your last download.

**A project can carry several LIVE publishes, and the superseded one keeps serving.** `GET /projects/{id}` returns a `publishes[]` array; more than one entry means an older share link is still handing an older composition to anyone who kept it. Distinguish them by the removed phrase, not by duration — duration is an inference a viewer cannot check:

```bash
for u in <slugA> <slugB>; do
  curl -sSL "https://share.descript.com/view/$u" -o /tmp/$u.html
  echo "$u $(grep -oE '\"duration\":[0-9.]+' /tmp/$u.html | head -1) removed-phrase hits: $(grep -oiE '<phrase the editor cut>' /tmp/$u.html | wc -l)"
done
```

The current master returns **0** hits for every phrase that was cut; the stale link returns them out of the transcript JSON embedded in the page. Report the pair that way — "97 seconds longer" invites a shrug, "the flub string is physically on this page and absent from that one" does not. **Unpublishing is the link owner's call, never yours** — you do not know where that link was shared, and un-publishing can break someone mid-view.

**Re-anchor every boundary by text; never apply a duration delta.** After a re-render the clip windows move by an amount nobody can predict from the duration alone (a cut at 0:08 shifts everything after it by exactly the removed length, but a cut mid-episode shifts only what follows it). Re-run the phrase search against the refreshed word JSON for each in-point and out-point and take the new `startTime`/`endTime`: a 30-second window re-derived by text survives a re-cut, and a window adjusted by a guessed offset lands a second off and nobody notices until the caption starts mid-word.

### Step 2: Analyze Transcript → Identify Clip Candidates

Read the full transcript text and score segments with the **shorts scoring matrix v2**: `references/shorts-scoring-matrix-v2.md`. It keeps the v1 5-dimension rubric — Hook Strength (30%), Standalone Coherence (25%), Emotional Intensity (20%), Value Density (15%), Payoff Quality (10%) — and integrates the 8 principles (`references/shorts-8-principles.md`: usefulness, entertainment, relatability, surprise, debate, emotionality, story, novelty) as scoring signals, plus the combination adjustment (multiple principles > one) and the structure check (opening surprise → middle relatability → end usefulness). Record the principles a moment honestly carries; inform, never force-fit.

Target: 6-10 clips at 25-55s each. Min score: 65/100. v1 is archived at `references/shorts-scoring-matrix-v1.md`.

When a **reference format** (external/owned reference reel) is consulted alongside a client episode, capture its dense 0/1/2/3s + 20/40/60/80% labelled frame strip with `references/reference-hook-strip.md` and read the opening-surprise check (`scripts/hook_strip.py` takes a local file only; no downloads). The reference informs what the hook can look like — it does not change matrix weights, the pass line or scoring.

For **solo monologues** (single speaker, no interviews): Descript may produce one giant turn covering the entire episode. In this case, work entirely with word-level segments — the turn-level data is not useful for boundary detection.

### Step 2b: Candidate pass on the segment SRT — do it while the master is still exporting

Word-level timings exist only in the share page's transcript JSON, so they do not exist until
the composition is published. The candidate pass does **not** need them: `POST
/v1/export/transcript` with `format:"srt"` returns the segment transcript from the comp while
the master export is still running, and that is enough to pick windows, hooks and rationale.
Run atomization and the export as two parallel jobs, then re-anchor before rendering. Do not
sit idle waiting on the render, and do not render from cue timings either.

Anchor every candidate to **cue boundaries** — a cue starts and ends on a word onset, so a
window cut at [cue.start, cue.end] is phrase-aligned to within a cue (~2–3 s of transcript
per cue), which is honest to report as "cue-aligned, re-anchored before render."

**Search phrases on the concatenated word stream, never inside one cue's text.** SRT wraps
mid-phrase, so `"the 30 day"`/`"checklist"` and `"by just publishing"` land in different cues
and a per-cue `in` test misses every straddling phrase — the same mechanism as the word-stream
rule in Pitfall 14. Build one normalized word list carrying its cue index, match there, and
map the hit back to a cue number:

```python
words = [(re.sub(r'[^a-z0-9]','',w.lower()), ci, w)
         for ci, c in enumerate(cues) for w in c['text'].split()]   # cues = [{start,end,text}]
# then: window = (cues[words[i][1]]['start'], cues[words[j][1]]['end'])
```

Keep the reserved candidates. Scoring 7 windows and proposing 6 with the 7th named in one
line costs nothing and gives the user a swap without a second pass; scoring 6 and pitching 6
means any rejection restarts the analysis.

**State the limit in the same message as the numbers.** Cue-aligned is not word-aligned; say
which one you measured, and say the windows get re-anchored by text against the word JSON
before a frame renders. A provisional window quoted as final moves once and costs a
re-render plus an apology.

### Step 3: Find Word-Aligned Boundaries

```python
def find_phrase_in_transcript(phrase, segments, start_after=0, end_before=9999):
    """Find exact word sequence. Returns (start_time, end_time)."""
    words = phrase.lower().split()
    filtered = [(s['startTime'], s['endTime'], s['body']) 
                for s in segments 
                if start_after <= s['startTime'] <= end_before
                and s['speaker'] not in ('Intro', 'Outro',)]
    for j in range(len(filtered) - len(words) + 1):
        if all(filtered[j+k][2].lower().strip(".,!?;:'\"()") == words[k] 
               for k in range(len(words))):
            return filtered[j][0], filtered[j+len(words)-1][1]
    return None
```

Use the `execute_code` tool to run this against the loaded transcript JSON. Search for phrases you identified in Step 2.

### Step 4: Adjust Boundaries for Clean Starts/Ends

**Pitfall: Mid-word starts.** After finding boundaries, check the FIRST word of the clip. If it starts mid-sentence (e.g., "we", "deal", "such", "ask"), the boundary will feel abrupt. Search for a slightly earlier start phrase that lands on a natural sentence start:

```
# Bad start: "we need to think about, okay, how do you give yourself permission"
# Good start: "And so what do we need to think about, okay, how do you give yourself permission"
```

**Pitfall: Clips too short (<25s).** When `find_phrase_in_transcript` returns boundaries that produce a clip under 25 seconds, EXPAND by finding a different start phrase further back or end phrase further forward — NOT by arbitrarily extending. Use the transcript preview to identify adjacent phrases:

```
# Original: "how do you give yourself permission" → "that is where it sits together" = too short
# Expanded: "And so what do we need" → "that is where it sits together" = better
```

**Pitfall: a start that lands after its own conjunction.** A boundary word-aligned to the first noun often leaves a clause opening on a determiner or pronoun — `"our work can be done outside of it"`, `"the AI is built so natively…"` — which reads as a fragment torn out of the previous sentence. When the preceding word is `but / and / so / because / now`, pull the in-point back one or two words so the clause carries its own conjunction (`"but now our work can be done outside of it"`). Check the two words *before* every in-point on the word list; this is a one-line change that costs nothing at render time and is invisible in a caption listing, which is why it ships broken otherwise.

**Handle duration**: Use 1.0s handles by default. For clips where extending would overlap into adjacent content that sounds different (different topic/tone), use 0.5s handles instead.

**When the reviewer rewrites the boundaries ("start the clip right before '<line>'").** Treat the
quoted line as a **landing marker, not a string to match.** Pull the in-point back to the start of the
clause that precedes it, so the clip opens on a complete thought instead of mid-anecdote. Their quote
is often a paraphrase of what was actually said — a line transcribed as "the second thing that
happens" may be requested as "the second reason" — so locate it by content near the current window
and take the nearest utterance; never fail the edit because the exact words are not in the word list.
Then report the new in-point **and the lead-in cost**: one sentence back can drag in 8 s of the
previous topic, so say how much came with it and offer the tighter alternative in the same message.

**Their names are the asset's name.** A name given per short goes onto the row **and** into the
on-screen headline (auto-fit it like any other title). A **blank name means no title card** — render
the clip with the headline and gold bar omitted, say that explicitly, and never invent a title to
fill the gap. Say which of the two you did: a silent headline is easy to read as a render bug.

**A revision round gets its own review path.** Publish round 2 under `<job>-v2/` rather than
overwriting the URL the reviewer already opened: the old link has to keep showing exactly what was
reviewed, and a reused filename can be served from cache while the origin is correct.

### Step 5: Render from Original Source — Face-Tracked or Blurred-Background Vertical Crop

**Titles: upper-left, first 3 seconds only, and no show bar (standing preference).** White
bold all-caps, left-aligned at ~4% inset, with the **top of the block at ~15% of frame
height** — low enough to clear the frame edge and still clear of the subject's head on a
face crop. An earlier pass put a show-name bar on brand blue beneath the title and the user
had it removed; do not re-add one. The title expires at exactly `3.00s`; it is a hook, not a
persistent lockup, and an extra `Dialogue` line with `End=0:00:03.00` is the whole
mechanism. Copy the type treatment from the show's prior renders, not the whole lockup.
Full recipe, ASS styles and the pixel verification:
`references/short-title-and-captions.md`.

**Derive a requested position from the user's annotated reference by measuring it, not by
eyeballing.** When the user marks where something should sit, compute the target as a
fraction of the video frame: measure the annotated element's y, measure the tile's width,
and use `height = width × 16/9` to recover the frame the annotation refers to. A mark that
looks "a bit lower" turns out to be 15.0% of frame height, which is a number you can hit and
verify.

**Captions: ALWAYS burned in, per-show style from the show_profile.** Source timing from the Descript word-level transcript. Never ship a short without burned captions. Descript layout templates (e.g. a stacked split-screen) may be used ONLY when rendering inside Descript — the FFmpeg pipeline must produce a correct, branded short without any Descript template.

**Screenshare portions use a second layout: a panel-crop band under the same lockup** —
crop into the content panel being discussed (not the whole frame), scale it to 540×550 at
y=235 on a blurred fill of itself, so it reads at 540 and is native resolution at 1080.
Geometry, crop bounds (tab strip, taskbar, sidebar, AI panel) and the presenter-webcam
trade-off that decides the crop's left edge: **`references/screenshare-band-v1.md`**.

**Title lockup (example show, approved 2026-10-21 — use by default for this show):** headline
Inter 700 all-caps left-aligned, auto-fitted so the longest line ≤470px, at ~10.3% of frame
height; broadcast-gold `#F5C15D` bar 8px tall 15px beneath it, width matched to the
headline; both expire at exactly 3.00s. Chrome strip cropped via `crop=592:1051:664:29`.
Full spec, auto-fit rule and verification recipe: **`references/title-lockup-v1.md`**.

**⚠️ Letterbox is banned for a talking-head crop, and is the approved treatment for a PIP/screenshare master.** Two different things share the word:

- **Never** scale+pad a face crop to fill 9:16 — that is what produced the black bars this rule was written against, and some show profiles list `scale_pad_letterbox` under `crop.forbidden`.
- **Do** letterbox the whole frame when the source is picture-in-picture for its length and the user has asked for everything visible. That is a full-frame *band* on brand navy `0x081426` (`pad`, not black), with the approved lockup unchanged above and below it — geometry, trade-off and the acceptance quote are in Pitfall 16 and `references/screenshare-band-v1.md`.

If a show profile lists `scale_pad_letterbox` as forbidden, that governs face-crop content for that show; for a screenshare master, confirm the band treatment with the user once and record the decision on the row rather than re-deriving it each render.

**Two approaches, chosen based on content:**

1. **Face-tracked crop** (default for most talking-head content) — follows the speaker's face, no letterboxing. Use when the speaker is clearly visible and hat/cap/glasses don't obscure the face.

2. **Blurred-background vertical** (fallback for problematic frames) — center-crops a vertical strip and fills the background with a blurred full-frame version. Use when:
   - The speaker wears a hat/cap that gets cut off badly in a pure face-tracked crop
   - The speaker gestures widely and exits the crop frame
   - The source has multiple speakers on screen and no single face to track
   - Face detection fails consistently (&lt;50% detection rate)

```bash
# Blurred-background approach (two-pass):
# Pass 1: Extract horizontal clip
# Pass 2: Create vertical with blurred background
ffmpeg -i horizontal_clip.mp4 \
  -vf "split[orig][blur]; \
       [blur]scale=1080:1920,boxblur=20:5[bg]; \
       [orig]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920[fg]; \
       [bg][fg]overlay=(W-w)/2:(H-h)/2" \
  -c:v libx264 -preset fast -crf 23 \
  -c:a aac -b:a 128k -movflags +faststart \
  vertical_clip.mp4 > /tmp/render.log 2>&1
```

**Pitfall: Blurred-background is heavier.** This requires a two-pass approach (or a complex filtergraph). Render horizontal first, then convert each to vertical. On a small VPS, this doubles render time — plan accordingly.

**Which layout is the default is a per-episode call, and for a PIP master the screenshare
layout is approved.** For a master that is picture-in-picture throughout, `blurred_background`
(the full frame over a blur) is what the user approved for screenshare passages — the face
crop stays the default only for large-overlay camera stretches. Do not treat
`blurred_background` as a last-resort exception when the source has no full-frame camera
anywhere; in that case it is the only compliant layout for most of the episode.

For talking-head / solo monologue content (the vast majority of podcast clips), the speaker's face is the focal point. A proper vertical crop follows the face, eliminating letterboxing and producing a professional full-frame result.

#### Step 5a: Detect Face Positions

**⚠️ Prerequisite:** Before running any MediaPipe code, set `LD_LIBRARY_PATH` (see Prerequisites section above). Without this, FaceLandmarker crashes with `libGLESv2.so.2: cannot open shared object file`.

```python
# detect_faces.py — uses MediaPipe Tasks API (0.10.x+)
import cv2, mediapipe as mp, json, sys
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

cap = cv2.VideoCapture(video_path)
fps = cap.get(cv2.CAP_PROP_FPS)
src_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
src_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

# For 9:16 vertical from 1920x1080: crop_w = 607, crop_h = 1080
crop_h = src_h
crop_w = int(src_h * 9 / 16)

sample_interval = int(fps)  # every 1 second
frame_idx = 0
face_positions = []

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        break
    if frame_idx % sample_interval == 0:
        timestamp = frame_idx / fps
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        result = detector.detect_for_video(mp_image, int(timestamp * 1000))
        if result.face_landmarks:
            landmarks = result.face_landmarks[0]
            xs = [lm.x for lm in landmarks]
            face_cx = sum(xs) / len(xs)
            crop_x = int(face_cx * src_w - 0.38 * crop_w)
            crop_x = max(0, min(crop_x, src_w - crop_w))
            face_positions.append({"time": round(timestamp, 2), "crop_x": crop_x})
    frame_idx += 1
cap.release()
detector.close()
```

**Pitfall: Wrong MediaPipe API.** MediaPipe 0.10.x removed `mp.solutions.face_detection`. You MUST use the Tasks API (`mp.tasks.python.vision.FaceLandmarker`). The model file is at `/path/to/models/mediapipe/face_landmarker_v2_with_blendshapes.task`. The old `blaze_face_short_range.tblite` model does NOT work with the Tasks API FaceDetector in 0.10.x — it returns null detections.

**Pitfall: Normalized coordinates.** FaceLandmarker returns coordinates in 0-1 range (not pixel values). `face_cx = 0.44` means 44% of frame width. Convert to pixels: `face_cx * src_w`.

**No detector installed? Use a labelled-grid contact sheet.** Sample 9 frames across the window, overlay vertical guides every 5% with the labels drawn in, and read the face-centre fractions from one vision pass (±1%). On a locked-off solo master the value held 48.5–51% across 47 s, so one static `crop_x = face_cx*1920 − 0.38*607` serves the whole clip — confirm the framing on head/mid/tail frames before the full encode.

#### Step 5b: Compute Per-Clip Crop Window

For each clip, average the face positions across its time range:

```python
# Get average crop_x for the clip's time range
crop_x_samples = [f['crop_x'] for f in face_positions 
                  if clip_start <= f['time'] <= clip_end]
avg_crop_x = int(sum(crop_x_samples) / len(crop_x_samples))
avg_crop_x = max(0, min(avg_crop_x, src_w - crop_w))
```

For talking-head content, the face barely moves (typically ±50px), so a static per-clip crop is sufficient. Do NOT use animated keyframes unless the speaker moves significantly (>100px variance).

#### Step 5c: Render

```bash
# Kill competing processes first
pkill -f "ffmpeg.*source.mp4" 2>/dev/null
sleep 1

# Render each clip with face-tracked crop + scale to vertical
ffmpeg -y -ss <start> -to <end> -i /path/to/work/temp_ep/<slug>-source.mp4 \
  -vf "crop=<crop_w>:<crop_h>:<avg_crop_x>:0,scale=1080:1920" \
  -c:v libx264 -preset fast -crf 20 -c:a aac -b:a 128k \
  -movflags +faststart \
  /path/to/work/temp_ep/rendered/<slug>/<clip_name>.mp4 > /path/to/work/temp_ep/rendered/<slug>/<clip_name>.log 2>&1
```

**Key difference from old approach:** `crop=607:1080:<x>:0,scale=1080:1920` crops a vertical strip at the face position, then scales to full vertical resolution. No letterboxing, no black bars.

Render sequentially, not in parallel — avoids I/O contention on small servers.

### Step 6: Verify Output (ffprobe + VISUAL gate)

**Inventory before you render.** When the ask is "do we have more of X, and if not give me some", search what already exists first — scratch dirs, the VM archive, the review host — before starting a batch. An earlier pass may have rendered exactly those files and only failed to publish them; re-rendering hides the real gap (publication, not production) and answers a fair question wrongly. Publishing an existing set and verifying it is usually minutes; re-rendering is a full cycle.

**Re-read live state in the same breath you assert a gap in it.** The board, the row and the
review host are written by another operator while you type: read the row immediately before
claiming a field is stale or a link is missing, and quote what the read returned. An asserted
gap that closed twenty minutes earlier costs a public correction, and the second read is one
call.

```bash
for f in /path/to/work/temp_ep/rendered/<slug>/*.mp4; do
    dur=$(ffprobe -v quiet -show_entries format=duration -of csv=p=0 "$f")
    res=$(ffprobe -v quiet -select_streams v:0 -show_entries stream=width,height -of csv=s=x:p=0 "$f")
    audio=$(ffprobe -v quiet -select_streams a:0 -show_entries stream=codec_name -of csv=p=0 "$f")
    size=$(stat -c%s "$f")
    echo "$(basename $f): ${dur%.*}s $res audio:${audio} ${size}bytes"
done
```

Check: duration 25-55s, resolution 1080x1920, audio codec aac, size > 0.

**Two rasters, two purposes (standing preference).** Review/preview renders go out at **540×960, crf 26, preset veryfast** — cheap enough to re-run the whole set after a re-cut, and the user reviews at that size on purpose (`"low res for review"`). **16:9 review pages use 960×540 — never 1080**; the full 1080 / master is exported only once the cut is approved for the client site or live publishing (reviewer, 2026-12-22). Finals go to **1080×1920** with the show profile's codec block. Keep the same ASS source for both. Captions and margins are authored in
`PlayResX`/`PlayResY`, so libass rescales them to whatever raster you encode — one ASS
serves the 540 review file and the 1080 final and the two never disagree about wrapping or
placement. **Bare ffmpeg filters do not scale:** `drawbox`, `drawtext` and `boxblur` values
are in output pixels and must be doubled by hand when the raster doubles (a bar at
`y=217 w=470 h=8` on 540 becomes `y=434 w=940 h=16` at 1080). Mixing the two — scaled ASS,
unscaled drawbox — puts the bar through the headline.

**Delivery files are sized, not just encoded (standing preference: 1080p, ~25 MB).** Solve
the bitrate per clip from its own duration, then encode two-pass:

```
video_kbps = (target_bytes * 8 / duration) / 1000 - audio_kbps
ffmpeg ... -c:v libx264 -preset medium -b:v <k>k -maxrate <1.3k>k -bufsize <2k>k \
        -pass 1 -passlogfile <log> -an -f mp4 /dev/null
ffmpeg ... -pass 2 -passlogfile <log> <out.mp4>
```

A single CRF cannot hit a byte target across clips of different lengths; two-pass ABR
lands within ~1% **on dense content** (measured 25.06 MB on a 26.6 s clip and 24.99 MB on a
32.5 s clip at the same target). The blurred-background layout costs more bits per pixel and
runs ~4–5% heavy at the same bitrate — read the delivered size back, do not assume it.

**Cut on a frame boundary, or the picture starts a frame late.** Input `-ss` at a fractional
time (`-ss 177.05` at 24 fps) leaves the first video frame at PTS 0.0417 s while the audio
starts at 0.000 — a one-frame offset invisible in the format duration. Take the in/out as
frame indices (`IN = first_frame/fps`, `DUR = (last_frame - first_frame)/fps`), then assert
`start_time == 0.000000` for BOTH streams and `video nb_frames == round(DUR*fps)` after the
encode; `verify.py` then reports a/v sync 0 ms.

**Two-pass x264: both passes must see the same frame count and the same filters.** Adding an
output `-r` fps flag to pass 2 only made it drop 21 frames; libx264 died with
`Incomplete MB-tree stats file` / `Error submitting video frame`, yet still wrote an mp4
whose `ffprobe` duration looked right — `nb_frames` was 1123, not 1144. Keep pass 1 and
pass 2 arguments identical apart from `-pass/-passlogfile/-c:a/-movflags`, and gate on
`nb_frames == duration × fps`, never duration alone.

**On compressible content ABR undershoots badly, and that is not a defect.** Four
letterboxed clips against a single 25 MB target came out **14.3 / 25.0 / 19.9 / 14.0 MB**:
flat navy bars and mostly-static UI cost a fraction of what a full-frame camera does, so the
encoder spends only what the picture needs. Treat the byte target as a **ceiling**, report
the actual spread with the reason, and never pad to a tidy number or re-encode for
uniformity — the user's own call here was "leave it". A wide spread is a signal about the
content, not a broken encode.

Never skip the pixel audits below just because a file is only a preview — the title expiry,
the bar field and the caption extent are exactly what a preview exists to prove.

**Three ways the pixel gate lies — run `scripts/render_gate.py` instead of hand-rolling it:**

- **Gold is everywhere, so the bar looks alive past 3 s.** Caption emphasis uses the same `#F5C15D`;
  a whole-frame gold scan finds caption gold at 3.4 s and reports a bar that already expired. Confine
  the bar test to the lockup band (**y 150–320** at 540×960) and require a full row of ~100 gold
  pixels so one glyph cannot register as the 8-row field.
- **Headline ink makes the navy pad read as filled.** Sample the pad at the **right margin** (x ≈ 535
  of 540), never through the headline's own columns — left-aligned type reaches x≈514 and a mid-frame
  sample returns "not navy" for rows that are pure bar.
- **Caption extent is unmeasurable over a full-frame variant.** With the picture filling the raster
  there is bright video behind the text, so a bright-column scan measures the slide. Extent is valid
  **only** on band clips; for a full-frame variant prove the wrap once on the band set (identical ASS,
  identical `PlayResX/Y`) and read one frame back by eye.

**Overlays that must appear and disappear: a still PNG never fades on its own.** Two failure modes,
both silent, both costing a full re-render:

- A PNG passed as a second input is a **single frame**. `fade=...:alpha=1` never advances because there
  is only one timestamp, so the overlay sits there for the whole clip and the render looks fine. Bound
  the input and let the fade run: `-loop 1 -t <seconds> -i overlay.png` plus
  `overlay=0:0:format=auto:eof_action=pass`.
- `-loop 1` **without** `-t` makes the overlay infinite, so the filtergraph keeps emitting frames after
  the base video ends: pass 1 never terminates, the `.log.mbtree` grows into the hundreds of MB and
  nothing errors. Always bound the still input, and kill the job if a pass-1 log is still growing past
  the clip's frame count.

**Prove a timing change by comparing against the previous encode, never by looking.** Sample the same
region at the same timestamps from old and new file: identical values mean the change did not take
(the first fade attempt here measured 53.7 luma at both 1.2 s and 10 s — which is what exposed it).
A working fade reads as three distinct values: full, mid, gone — e.g. 53.7 at 1.0 s, ~125 at 2.85 s,
243 at 3.5 s and 20.0 s, with the last two equal.

**A fill/crop variant removes the navy the lockup was designed against — restore contrast, don't move
type.** The approved white headline measured **57–68 %** of its pixels over a background of ~160 luma
(≈1.5:1) once the letterbox band was gone; on a left-aligned slide the crop puts white type on a white
page. Add a navy scrim behind the lockup band measured against the text, not eyeballed: after it,
**1–2 %** of headline pixels sat over a bright background with a median of ~50 luma (≈12:1). Make the
scrim **expire with the title** — a 0.25–0.3 s alpha fade ending exactly at 3.00 s — so the clip is the
plain crop afterwards; a persistent haze reads as a defect and the reviewer will ask for it to go.

**A 9:16 crop out of a 1080p PIP master is not a 1080-wide source.** The crop is ~592×1051
of real pixels, so a 1080×1920 final is a **1.82× upscale** — inherent to a corner-cam
master, not an encode setting. State the factor and the source raster in the handoff so
softness is not read later as a render bug, and do not "fix" it by sharpening into the
enlargement.

**Colour tags: the flag alone does not take — read the atom back.** On this build a
full-range JPEG-derived source (`yuvj420p` with `in_range=pc:out_range=tv`) is written with
`colr` = **`nclx (1,13,1)`** — BT.709 primaries and matrix but **sRGB transfer** — no matter
whether you pass `-color_trc bt709`, `-color_primaries bt709` or
`-x264-params transfer=bt709`. ffprobe then reports `color_transfer=iec61966-2-1`, and a
handoff that says "tv/bt709/bt709/bt709" is simply wrong. Tag it as the **last filter** and
the atom comes out right:

```
...,subtitles=cap.ass,setparams=color_trc=bt709:color_primaries=bt709:colorspace=bt709:range=tv
```

Verify the bytes, not the intent — `ffprobe -show_entries stream=color_*` must show
`bt709,bt709,bt709` **and** the atom itself must be `nclx (1,1,1)`:

```bash
python3 -c "import struct,sys;d=open(sys.argv[1],'rb').read();i=d.find(b'colr');print(d[i+4:i+8],struct.unpack('>HHH',d[i+8:i+14]))" out.mp4
```

Run this before a file ships and before you repeat a colour claim about an existing render:
re-tagging is a re-encode, so a wrong tag found after handoff costs the whole render.

**When delivering a review render, lead with the link.** The reviewer is watching, not
reading a QA sheet: put the direct file URL first, in one line, then stop. Measured proofs
(row positions, pixel counts, expiry checks) belong on the review page and in the row's
`Verify Notes`, not in front of the artifact — a table of numbers ahead of a link reads as
withholding the thing that was asked for. Keep the proofs, file them where they can be
checked on request. And when a reviewer says an element is missing, check the temporal case
first: titles and accent bars live for ~3 s, so a scrub-and-pause past that shows a frame
designed to have neither.

**On some desktop chat apps, a video `MEDIA:` line can vanish before it renders.** The
desktop adapter has no native video send: it strips the `MEDIA:` line from
the delivered message and logs a fallback notice
— the app receives text with no attachment while the file itself is fine (verify PASS,
hosting URL returns 200/206 with `video/mp4`). Deliver a desktop review as: the hosted
https URL in the first line, plus an in-app GIF preview uploaded next to it and referenced
as a remote markdown image (`![preview](https://…/preview.gif)` — fps 8, ~270 px wide,
`palettegen` ~40 colours, ~6 MB for 48 s). The desktop also routes a `.mp4` markdown image
source to its video element, so `![clip](https://…/clip.mp4)` is the second candidate.
Check the gateway log line above before blaming the file or re-rendering.

**The route that actually plays in the desktop app is a review page opened in the preview pane.**
Build the HTML5-player page (with the timestamped-comment widget) beside the renders, host it so the
folder URL is `…/<slug>/`, then `desktop_preview(action="open", url="https://…/<slug>/")`. The
preview pane's browser plays H.264 where the chat's `MEDIA:` attachment does not; verify playback by
`drive_preview(action="elements")` → click selector `video` → re-read `elements`: the page's
"Add comment at m:ss" label updates on `timeupdate`, so a changed label proves the clock advanced,
then pause with `press` Space on selector `video`. Page host, comment-widget contract and payload:
`references/review-page-comments.md`.

**Visual gate (MANDATORY — catches black screens that pass ffprobe):**

```bash
for f in /path/to/work/temp_ep/rendered/<slug>/*.mp4; do
    echo "== $(basename $f)"
    # 1. Black-frame detection over full duration
    ffmpeg -i "$f" -vf "blackdetect=d=0.5:pix_th=0.10" -an -f null - > /tmp/black.log 2>&1; grep -i black /tmp/black.log || echo "no black segments"
    # 2. Frame grabs at head/mid/tail for visual proof
    dur=$(ffprobe -v quiet -show_entries format=duration -of csv=p=0 "$f" | cut -d. -f1)
    for t in 1 $((dur/2)) $((dur-1)); do
        ffmpeg -y -v error -ss $t -i "$f" -frames:v 1 "/tmp/$(basename $f)_t${t}.jpg"
    done
done
```

**Reject rules:** any `blackdetect` segment covering >50% of duration → REJECT, re-render, never upload. Missing audio stream → REJECT. No frame grabs → handoff incomplete. Frame grabs are kept as proof with the delivery (same pattern as the earlier episode session).

**Ordering invariant (from the content pipeline):** render → host → write verification checklist → THEN move Status. Never flip Status to `Approved` before the checklist is written. When linking video, write the `Primary Video` relation (not `Video`) and re-read the row to confirm it persisted.

### Step 6.5: Caption copy for the delivery platforms (IG + YT)

A rendered short is not deliverable until it has its caption block. Write it from the **clip's own transcript slice**, pulled before a line of copy exists — never from the title:

```python
segs = json.load(open('<slug>-words.json'))['segments']
text = " ".join(s['body'] for s in segs if a <= s['startTime'] <= b)
```

- **Every claim must trace to words inside that clip's window.** No number the speaker did not say, including ones that sound harmless ("ten minutes of setup" was struck for exactly this). Where the copy needs a framing sentence the clip does not say, label it editorial in the copy file so a later session knows which sentences are defensible and which are yours.
- **First line carries the hook** — the feed clips the caption, so the hook has to survive truncation. ~85 characters worked on a 9:16 Reel.
- **Never let the caption dictate the audio.** A caption whose opening sentences restate what the viewer is hearing spends the one surface that cannot be listened to. Open on a claim or a question (`"Running out of episodes isn't a creativity problem, it's a calendar problem"`), keep the transcript-grounded material underneath, and rearrange the order rather than transcribing it — grounded and dictating are different failures and reviewers reject the second. The `X` line is where this shows fastest: a reason to stop scrolling, not a summary of the clip.
- **But a named framework stays verbatim in the body.** When the clip exists to teach a named structure ("the three P's — premise, positioning, purpose"), that phrase is the browse/search payload: rewriting it into a fresher opener trades a phrase people search for against a line that could open any of the seven. Flag such a clip as borderline once, then leave it alone if the reviewer says so.
- **Deliver caption and hashtags as separate fields.** The row write sends the caption to `Caption/Content` (and the Videos `Description`) and the tags to `First Comment`; hand them over as distinct keys with their own character counts so the split is mechanical and the two surfaces cannot drift at a line break. State `caption / tags / combined IG / X` per short, all measured on the composed string.
- **The 2,200-character IG ceiling is a cap, not a target.** A 25–40 s Reel reads best around 700 characters. Extend only where search intent exists, and the YT description is the **only indexed field** — so extra length goes to the one clip with a real query behind it, not to all of them.
- **Measure the gates in code against the composed string** — caption length, hashtag count against IG's 30, title against YT's 100. Never estimate, and never eyeball a "long enough / short enough" call.
- **Distribution scope is per-asset, not per-episode.** A constraint in an episode's name ("YouTube Only" and the like) may govern the long-form and not the Shorts; ask before building copy for four platforms, because a per-platform truncation written against accounts that are not live yet is work you redo.
- Write copy into the board row **only after** the preview is approved. Copy on an unapproved row is one more thing to reconcile.

Full procedure, block format and the measuring script: `references/short-caption-copy.md`.

### Step 7: Deliver to the Project Folder

After rendering and verification, organize the output into the project folder at `/path/to/deliveries/<Episode-Name>/`:

```bash
# Create the project directory
mkdir -p /path/to/deliveries/<Guest-Show>/
mkdir -p /path/to/deliveries/<Guest-Show>/exports/horizontal
mkdir -p /path/to/deliveries/<Guest-Show>/exports/vertical
mkdir -p /path/to/deliveries/<Guest-Show>/scripts

# Copy exports
cp /path/to/work/temp_ep/rendered/<slug>/horizontal_*.mp4 \
   /path/to/deliveries/<Guest-Show>/exports/horizontal/
cp /path/to/work/temp_ep/rendered/<slug>/vertical_*.mp4 \
   /path/to/deliveries/<Guest-Show>/exports/vertical/

# Copy metadata
cp /path/to/work/temp_ep/<slug>/clip_candidates.json \
   /path/to/deliveries/<Guest-Show>/
cp /path/to/work/temp_ep/<slug>/clip_candidates.md \
   /path/to/deliveries/<Guest-Show>/
cp /path/to/work/temp_ep/<slug>/transcript.txt \
   /path/to/deliveries/<Guest-Show>/
```

Then write a **PROJECT.md** in the project root following this template:

```markdown
# <Guest> (<Show>) — Clip Extraction Project

**Date:** <date>
**Guest:** <guest name>
**Show:** <show>
**Topic:** <episode topic>
**Episode Tracker:** <tracker URL>

---

## Source Specs

| Property | Value |
|----------|-------|
| Resolution | 1920×1080 |
| Duration | ~<duration> |
| Size | <size> |

---

## Clip List (<N> extracted)

### ✅ Clip <N>: "<Title>" — <Ns> (<start> → <end>)
<description>

| File | Path | Size |
|------|------|------|
| Horizontal | `exports/horizontal/<file>.mp4` | <size> |
| Vertical | `exports/vertical/<file>.mp4` | <size> |

(repeat for each clip)

---

## Project Size

| Component | Size |
|-----------|------|
| Exports (horizontal) | <total> |
| Exports (vertical) | <total> |
| **Total** | **<total>** |
```

**Naming convention:** Use `Guest-Show` format (e.g., `Example-Guest-Example-Show`). This makes it findable alongside other episodes.

**Pitfall: Don't skip PROJECT.md.** The user expects a project summary in every Complete folder. A project without PROJECT.md is indistinguishable from work-in-progress.

## Verification Checklist (the operator MUST confirm)

Before handing off to the publishing stage, the operator must verify ALL of these:

- [ ] Skill `clip-extraction-best-practices` was loaded
- [ ] Venv sourced: `source /path/to/workspace/.venv/bin/activate`
- [ ] `LD_LIBRARY_PATH` set for MediaPipe (if using face detection)
- [ ] Word-level timestamps used (not rounded seconds)
- [ ] Transcript was searched for exact phrase boundaries
- [ ] 1-second handles added
- [ ] Rendered from ORIGINAL source file (not intermediate)
- [ ] No FFmpeg SIGPIPE (output went to log file, not piped)
- [ ] Output file verified (size > 0, playable)
- [ ] Pkill ran before FFmpeg (no competing processes)

## find_phrase_in_transcript() — Canonical Implementation

```python
def find_phrase_in_transcript(phrase, segments, start_after=0, end_before=9999):
    """Find exact word sequence in Descript segments. Returns (start_time, end_time)."""
    words = phrase.lower().split()
    filtered = [(s['startTime'], s['endTime'], s['body']) 
                for s in segments 
                if start_after <= s['startTime'] <= end_before
                and s['speaker'] not in ('INtro/Outro',)]
    for j in range(len(filtered) - len(words) + 1):
        if all(filtered[j+k][2].lower().strip(".,!?;:'\"") == words[k] 
               for k in range(len(words))):
            return filtered[j][0], filtered[j+len(words)-1][1]
    return None
```

## References
- `references/shorts-8-principles.md` — 8 principles for growing short-form views (translated from @kusu_17, Dec 2026): the 8 principles, combining them, opening surprise / middle relatability / end usefulness structure, and the inform-not-force-fit rule for shorts selection.
- `references/shorts-scoring-matrix-v2.md` — CURRENT shorts scoring matrix (2026-12-23): v1 5-dimension rubric + 8-principles signals + combination adjustment + structure check. Score every candidate with this file.
- `references/reference-hook-strip.md` — dense frame-strip spec for external reference reels (labelled 0/1/2/3s + 20/40/60/80%, native aspect), what to look for in the first 3s (ties to matrix v2's opening-surprise check), outlier-multiple and pattern-family heuristics, and the local-only `scripts/hook_strip.py` (MIT attribution to hook-steal-engine).
- `references/shorts-scoring-matrix-v1.md` — archived prior 5-dimension rubric (kept for score-history comparison).
- `references/clip-boundary-alignment.md` — Full pitfall documentation with session evidence
- `references/short-revision-rounds.md` — revision rounds on a delivered short: checking the shipped vN file against its build constants, planning both new joins of a mid-span cut, nose-delta vs crop-width arithmetic, RMS cut edges, verify diff and transcript diff
- `references/episode-clipping-workflow-2026-06-26.md` — End-to-end episode clipping walkthrough (example solo episode): resolve → publish → extract transcript → find boundaries → render → verify. Contains boundary expansion technique, mid-word start detection, and handle tuning for solo monologues.
- `references/face-tracked-vertical-crop-2026-06-26.md` — MediaPipe FaceLandmarker API for proper 9:16 vertical crop (wrong APIs, crop math, detection stats).
- `references/hls-streaming-extraction-2026-06-27.md` — HLS streaming extraction from Descript share pages (when full 3GB source can't be downloaded). Contains segment mapping, concat demuxer generation, and two-pass render technique.
- `references/blurred-background-vertical-2026-06-27.md` — Blurred-background vertical crop (alternative to face-tracking for hat/headwear problematic content). Filtergraph breakdown, trade-off comparison, and example guest session results.
- `references/setup-verification-2026-07-15.md` — Verified environment state: installed packages, GL lib workaround, model paths, working directories.
- `references/short-caption-copy.md` — Post-render social copy: per-clip transcript grounding, hook-first structure, IG/YT length gates measured in code, editorial-vs-sourced labelling, and keeping the review page in sync.
- `references/thumbnail-composition.md` — 1280×720 thumbnail build: finding the only stretch where the presenter is large, moving the head to a requested x by shifting the plate, display-font weight verification, the gold ≤5 % budget and the 168 px feed gate.
- `references/review-page-comments.md` — HTML5 review page for a single short: `<slug>/` page layout, per-short localStorage comment key, `video-review-comments` v1 Copy-JSON payload, hosting manifest with index sha256, and the desktop-preview-pane playback check.
