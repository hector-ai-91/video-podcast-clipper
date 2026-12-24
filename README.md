# Video Podcast Clipper

**Turn long-form video into viral vertical clips.** Face-tracked smart crop follows the speaker. An 8-dimension neuro-engagement rubric finds the moments worth clipping. Animated captions in three styles. Review pages collect timestamped feedback before finals. Works with Claude Code, Cursor, Codex, or standalone.

<p align="center">
  <img src="https://img.shields.io/badge/python-3.8+-blue" alt="Python 3.8+">
  <img src="https://img.shields.io/badge/ffmpeg-required-green" alt="ffmpeg required">
  <img src="https://img.shields.io/badge/license-MIT-brightgreen" alt="MIT License">
  <img src="https://img.shields.io/badge/platform-linux%20%7C%20macOS-lightgrey" alt="Linux | macOS">
  <img src="https://img.shields.io/badge/version-1.1.0-blueviolet" alt="Version 1.1.0">
</p>

---

## The Difference

Most clip extraction tools do one of three things: pick random timestamps, keyword-match a transcript, or make you scrub a timeline by hand.

Video Podcast Clipper scores every segment the way a brain does — using an 8-dimension model informed by Meta's TribeV2 multimodal brain encoding research. It measures **hook strength**, **emotional arc**, **cross-modal synchronization** (voice + face + words peaking together — the "goosebumps" dimension), and five other dimensions that predict viewer retention. Segments scoring below 65/100 don't make the cut.

Then it tracks the speaker's face with MediaPipe so the vertical crop follows them — no manual repositioning. Captions render with Remotion for per-word animation. Export presets for YouTube Shorts, TikTok, and Instagram Reels are built in.

**The result:** a 60-minute podcast becomes 8-12 platform-ready vertical clips with one agent prompt.

```
Source video (60 min) → [Score → Track → Crop → Render → Caption → Export] → 8-12 vertical clips
```

### See It In Action

> 📹 **[Example output clips coming soon]** — We're preparing a demo reel showing source footage side-by-side with scored, cropped, and captioned output across all three styles.

To generate your own demo: drop any MP4 in the folder, run the pipeline, and check `exports/vertical/`.

---

## Who Is This For?

- **Podcasters and interviewers** repurposing long episodes into social clips
- **Content marketing agencies** clipping client videos at scale
- **AI coding agent users** (Claude Code, Cursor, Codex, Windsurf) who want to delegate the entire pipeline to an agent
- **Solo creators** who want quality clips without a video editor

---

## What You Get

- **Smart moment selection** — Not random. Not keyword grep. A neuroscience-informed 8-dimension scoring rubric finds segments people actually watch to the end. A second short-form matrix (v2) adds the signals that make a 30-second clip travel: surprise, story, relatability, debate.
- **Face-tracked vertical crop** — MediaPipe FaceLandmarker (468-point mesh) follows the speaker's face frame by frame. Smooth, natural 9:16 framing. Handles split-screen automatically.
- **Animated captions** — Remotion-rendered overlays with per-word pop-in, active word highlighting, or bouncy color cycling. Three styles: Clean, Bold, Bounce.
- **Platform-ready exports** — One command outputs correctly encoded files for YouTube Shorts (12 Mbps), TikTok (10 Mbps cap), and Instagram Reels (4.5 Mbps).
- **Review pages** — A static HTML page with a video player and timestamped comments, so a reviewer marks the exact second to fix and hands back machine-readable notes.
- **Quality gates** — A render gate checks title lockups, layout padding, and caption margins on rendered reviews; a scan finds the clip pool in a screen-recording master.
- **Zero API costs** — Everything runs locally. No transcription API bills. No cloud rendering fees.

---

## Quick Start

```bash
# 1. Install
pip install faster-whisper mediapipe opencv-python-headless

# 2. Drop your video in the folder as source.mp4

# 3. Tell your AI agent (or run each step manually):
#    "Clip this video: source.mp4"
```

**One prompt for AI agent users:** paste this into Claude Code, Cursor, or Codex:

> Load the video-podcast-clipper skill, then clip source.mp4. Use face-tracked smart crop, bold captions, and export for all platforms.

First clip renders in ~2-4 minutes on CPU (depending on source length). GPU (NVIDIA NVENC) is 5-10x faster.

| Source Length | Clips Extracted | CPU Time (est.) | GPU Time (est.) |
|---------------|-----------------|-----------------|-----------------|
| 30 min | 6-8 | ~8 min | ~2 min |
| 60 min | 8-12 | ~15 min | ~4 min |
| 90 min | 10-15 | ~22 min | ~6 min |

---

## How It Scores Clips (The 8 Dimensions)

| # | Dimension | Weight | What It Measures |
|---|-----------|--------|------------------|
| 1 | **Hook Strength** | 15% | First 3 seconds — bold claims, curiosity gaps, pattern interrupts |
| 2 | **Standalone Coherence** | 15% | Complete self-contained narrative. No "as I mentioned earlier" |
| 3 | **Visual Engagement** | 12% | Motion dynamics, facial expressiveness, scene changes |
| 4 | **Auditory Dynamics** | 12% | Vocal energy, prosodic variation, emotional voice qualities |
| 5 | **Linguistic Density** | 12% | Information richness, framework-level insights, semantic novelty |
| 6 | **Emotional Arc** | 12% | Build → peak → release. Brains track change, not absolute level |
| 7 | **Payoff Resolution** | 12% | Punchlines, twists, actionable takeaways — satisfying ending |
| 8 | **Cross-Modal Sync** | 10% | Voice + face + words all amplifying the same moment ("goosebumps") |

**Minimum threshold: 65/100.** Full scoring tables with levels, indicators, and boosters in [`references/scoring-rubric.md`](references/scoring-rubric.md).

---

## Short-Form Scoring Matrix (v2)

Long-form episodes and short clips are scored differently. For short-form selection use [`references/shorts-scoring-matrix-v2.md`](references/shorts-scoring-matrix-v2.md) — the single source of truth for short scoring.

| Dimension | Weight |
|-----------|--------|
| Hook Strength | 30% |
| Standalone Coherence | 25% |
| Emotional Intensity | 20% |
| Value Density | 15% |
| Payoff Quality | 10% |

Same 65 pass line, so scores stay comparable with v1 (kept alongside for reference). What v2 adds:

- **8 principles as signals** — usefulness, entertainment, relatability, surprise, debate, emotionality, story, novelty. Tag only the ones a moment honestly carries; never force-fit.
- **Combination adjustment** — moments that carry more than one principle score above their base.
- **Structure check** — the opening must land a surprise, and the ending must resolve as a payoff instead of trailing off.

Record each candidate as e.g. `principles: surprise+relatability+usefulness (3)`.

---

## Caption Styles

| Style | Font | Look | Best For |
|-------|------|------|----------|
| **Clean** | Arial 52 | White text, black outline, bottom-third | Interviews, podcasts, professional |
| **Bold** | Arial 60 Bold | ALL CAPS, yellow active word, pop-in animation | Business, education, motivation |
| **Bounce** | Impact 72 | Bouncy scale, rotating bright colors | Entertainment, reactions, energy |

Captions render as transparent WebM (VP8 alpha) and composite onto the final video. Filler words (um, uh, you know, like) are automatically stripped.

---

## Full Pipeline

### 1. Transcribe
```bash
python3 scripts/transcribe.py --source source.mp4 --model base
# → transcript.json (word-level with timestamps)
```

### 2. Score & Select
The agent reads `transcript.json`, applies the scoring matrix, and outputs 6-12 candidates. You approve which to render.

### 3. Face Track
```bash
python3 scripts/face_track.py --source source.mp4 --clips clips.json --output face_data.json --fps 10
```

### 4. Smart Crop
```bash
python3 scripts/smart_crop.py --face-data face_data.json --clips clips.json --output crop_data.json --source source.mp4
```

### 5. Render
```bash
# Vertical (1080x1920, face-tracked crop)
python3 scripts/render.py --source source.mp4 --clips clips.json --output-dir exports/vertical/ --crop-data crop_data.json --crf 23

# Horizontal reference (source resolution)
python3 scripts/render.py --source source.mp4 --clips clips.json --output-dir exports/horizontal/ --horizontal --crf 18
```

### 6. Captions (optional)
```bash
python3 scripts/render_captions.py --clips clips.json --transcript transcript.json --output-dir captions_remotion/ --style bold
cd scripts/captions_remotion && npm install && node render_all.js
python3 scripts/render.py --source source.mp4 --clips clips.json --output-dir exports/vertical/ --crop-data crop_data.json --captions-remotion-dir captions_remotion/
```

### 7. Export
```bash
bash scripts/export.sh --clips clips.json --platform all
# → exports/shorts/01_yt.mp4 (YouTube Shorts)
# → exports/shorts/01_tt.mp4 (TikTok)
# → exports/shorts/01_ig.mp4 (Instagram Reels)
```

---

## Review Pages (Timestamped Comments)

Render a review cut first, collect notes on a page, then render finals once. The review page is a static HTML page: an HTML5 `<video>` player plus a comment widget anchored to the playhead.

**Reviewer flow**

1. Play the clip. Pause where the note belongs.
2. Click **Add comment at m:ss** — the button label tracks the playhead, so the note anchors to that exact second.
3. Type the comment and save.
4. Click **Copy JSON** when done. The page writes a `video-review-comments` v1 payload to the clipboard — paste it back into chat.

**What the page does**

- One `<section class="lesson">` per clip, each with its own `data-video` file, `data-key`, and duration.
- Comments are `{id, t, body}` objects stored in browser local storage under `data-key` — reload-safe. Give each new clip a new key, and never change a key once a reviewer has comments on it.
- Chips in the comment list seek to their timestamp. Comments edit and delete in place; Ctrl+Enter saves.
- The `#payload` block holds the ingest shape: `{type:"video-review-comments", version:1, lessons:[{lesson, title, video_file, duration, page_url, comments:[{n, timestamp:"m:ss", seconds, text}]}]}`, chronological per clip.

**Use the example**

[`review-pages/`](review-pages/) is a working template with synthetic placeholder content — four files: `index.html`, `example-review.mp4` (a generated 6 s 540×960 placeholder clip, no client media), `poster.jpg`, and `manifest.json`. Copy it, swap in your own review render, and host the folder anywhere static.

```bash
cp -r review-pages/ my-review/                 # index.html, example-review.mp4, poster.jpg, manifest.json
# Replace the placeholder clip (keep filenames, or update both data-video and <video src> in index.html):
cp exports/vertical/01.mp4 my-review/example-review.mp4
ffmpeg -y -ss 1.0 -i my-review/example-review.mp4 -frames:v 1 -q:v 3 my-review/poster.jpg
python3 -m http.server 8000 -d my-review/
# open http://localhost:8000/
```

Set the page's own URL constant (`PAGE`) to where it will live, and edit each section's `data-title`, `data-dur`, `data-video`, and `data-key` for your clip. Serve the folder so its directory URL returns the page. The page has no server dependency — comments live in the reviewer's browser until they copy the JSON. `manifest.json` records the example's file list and `index.html` hash; regenerate it if you edit the page.

The full page contract — file layout, element wiring, payload shape, and a worked example — is in [`references/review-page-comments.md`](references/review-page-comments.md).

---

## Helper Scripts

| Script | What It Does |
|--------|--------------|
| `scripts/hook_strip.py` | Dense reference-hook frame strip. Extracts 8 labelled frames from a local video — 0 s, 1 s, 2 s, 3 s, then 20/40/60/80% of duration — at native aspect (no crop, no scale) and writes `manifest.json`. Reads local files only; no downloads. |
| `scripts/render_gate.py` | Pixel gate for review renders. Grabs t=1.2 s and t=3.4 s from each file and checks the title lockup fills its bar and is gone by 3.4 s, that band layout keeps its padding and full layout has none, and that caption ink stays inside the margins. Exits 1 on any failure. |
| `scripts/scratch_stability_scan.py` | Screen-recording census. `census` flags every static run long enough to be a clip candidate; `box` checks whether a candidate window is still inside the exact crop rectangle you will render. |

```bash
# Reference hook strip for a local reference clip
python3 scripts/hook_strip.py reference.mp4 --out strips/

# Gate rendered review files (band layout = padded; full = edge to edge)
python3 scripts/render_gate.py exports/vertical/*.mp4 --layout band

# Find the clip pool in a screen-recording master
python3 scripts/scratch_stability_scan.py census --master master.mp4
```

A dense hook strip describes a reference format concretely — the opening seconds of a clip you already rate — before you adapt that structure to a new clip. It reads a local file only: never download, scrape, or repost someone else's reel. See [`references/reference-hook-strip.md`](references/reference-hook-strip.md).

---

## Platform Export Specs

| Platform | Codec | Video Bitrate | Audio | Max Duration |
|----------|-------|---------------|-------|-------------|
| YouTube Shorts | H.264 High 4.2 | 12 Mbps | AAC 192k | 60s |
| TikTok | H.264 CRF 18 | 10 Mbps cap | AAC 128k | 60s |
| Instagram Reels | H.264 High 4.2 | 4.5 Mbps | AAC 128k | 90s |

GPU users: add `-c:v h264_nvenc -preset p5 -tune hq` for 5-10x faster encoding.

---

## Installation

```bash
# macOS
brew install ffmpeg
pip install faster-whisper mediapipe opencv-python-headless

# Ubuntu/Debian
sudo apt install ffmpeg
pip install faster-whisper mediapipe opencv-python-headless

# Optional: YouTube downloads
pip install yt-dlp

# Optional: Remotion captions (requires Node.js)
cd scripts/captions_remotion && npm install
```

The helper scripts need `PIL` (Pillow) and `ffmpeg`/`ffprobe` on `PATH`:

```bash
pip install pillow
```

---

## How It Compares

| Feature | Video Podcast Clipper | Opus Clip | Descript | Munch | Plain ffmpeg |
|---------|----------------------|-----------|----------|-------|-------------|
| AI moment scoring | ✅ 8-dim neuro rubric | ✅ proprietary | ❌ manual | ✅ proprietary | ❌ |
| Face-tracked smart crop | ✅ MediaPipe, animated | ✅ | ❌ | ✅ | ❌ manual |
| Animated captions | ✅ Remotion, 3 styles | ✅ | ✅ | ✅ | ❌ |
| Local / no API costs | ✅ | ❌ subscription | ❌ subscription | ❌ subscription | ✅ |
| Open source | ✅ MIT | ❌ | ❌ | ❌ | ✅ |
| Works via AI agents | ✅ native | ❌ | ❌ | ❌ | ❌ |
| Platform export presets | ✅ YT/TT/IG | ✅ | ✅ | ✅ | ❌ manual |
| Timestamped review pages | ✅ static HTML, no server | ❌ | ✅ | ❌ | ❌ |

---

## Configuration

| Parameter | Default | Change When |
|-----------|---------|-------------|
| Whisper model | `base` | `small` for better accuracy; `large-v3` with GPU |
| Clip duration | 15-55s | TikTok performs best at 21-34s |
| Score threshold | 65 | Lower for longer videos with fewer highlights |
| Vertical CRF | 23 | 18 for final delivery masters |
| Face tracking FPS | 10 | 5 for speed on long clips; 15 for fast-moving speakers |
| Caption style | off | `clean` / `bold` / `bounce` — only when explicitly requested |

---

## File Organization

```
project/
├── source.mp4              # Your original video
├── transcript.json         # Word-level transcript
├── clips.json              # Clip definitions & scores
├── face_data.json          # Per-frame face positions
├── crop_data.json          # Smart crop keyframes
├── SKILL.md                # Agent-facing pipeline skill
├── CONTRIBUTING.md
├── LICENSE                 # MIT
├── scripts/
│   ├── transcribe.py       # faster-whisper transcription
│   ├── snap_boundaries.py  # Snap cuts to word/sentence boundaries
│   ├── face_track.py       # MediaPipe FaceLandmarker tracking
│   ├── smart_crop.py       # Compute animated crop keyframes
│   ├── render.py           # Render vertical + horizontal clips
│   ├── render_captions.py  # Prepare Remotion caption data
│   ├── render_all.js       # Batch Remotion caption render
│   ├── export.sh           # Platform-specific encoding
│   ├── hook_strip.py       # Reference-hook frame strip (local files)
│   ├── render_gate.py      # Pixel gate for review renders
│   ├── scratch_stability_scan.py  # Clip-pool census for screen recordings
│   └── captions_remotion/  # Remotion caption rendering project
├── exports/
│   ├── horizontal/         # Source resolution (crf 18)
│   └── vertical/           # 1080x1920 (crf 23)
├── review-pages/           # Static review-page example/template (copy, swap media, serve)
│   ├── index.html          # Player + timestamped comment widget, Copy JSON payload
│   ├── example-review.mp4  # Synthetic 6 s 540×960 placeholder clip
│   ├── poster.jpg          # Poster frame for the placeholder clip
│   └── manifest.json       # Publish manifest example (file list + index hash)
└── references/             # 22 docs: 20 new in v1.1.0, 1 updated, 1 existing
    ├── scoring-rubric.md              # 8-dimension long-form rubric (65 pass line)
    ├── clip-extraction-best-practices.md  # Word-boundary + ffmpeg safety (updated in v1.1.0)
    ├── brand-systems.md
    ├── blurred-background-vertical-2026-06-27.md
    ├── clip-boundary-alignment.md
    ├── descript-native-shorts-2026-10-14.md
    ├── episode-clipping-workflow-2026-06-26.md
    ├── face-tracked-vertical-crop-2026-06-26.md
    ├── hls-streaming-extraction-2026-06-27.md
    ├── reference-hook-strip.md
    ├── review-page-comments.md
    ├── screenshare-band-v1.md
    ├── setup-verification-2026-07-15.md
    ├── short-caption-copy.md
    ├── short-revision-rounds.md
    ├── short-title-and-captions.md
    ├── shorts-8-principles.md
    ├── shorts-scoring-matrix-v1.md
    ├── shorts-scoring-matrix-v2.md
    ├── thumbnail-composition.md
    ├── title-lockup-v1.md
    └── variable-framing-ffmpeg-shorts.md
```

v1.1.0 adds 27 new files (20 references, 3 helper scripts, 4 review-page files) and updates `references/clip-extraction-best-practices.md`.

---

## FAQ

**Can I use this commercially?** Yes. MIT license. The clips you produce are your content. Note: Remotion (captions) is source-available, not MIT — captions are an optional feature and Remotion is not bundled.

**What's the minimum source quality?** 720p recommended. 360p sources work but vertical upscaling will be visibly soft (5.3x upscale).

**Does it work with audio-only podcasts?** Yes. Face tracking and visual scoring default to neutral. The rubric still finds engaging segments from audio dynamics and linguistic density.

**Why MIT and not Apache 2.0 or GPL?** MIT maximizes adoption with zero legal friction for commercial users. This is orchestration code built on existing open-source libraries — MIT is the standard for this category. See [LICENSE](LICENSE).

**Can I run it without an AI agent?** Yes. Each script is standalone. Run the pipeline steps manually from the command line.

**How accurate is the face tracking?** MediaPipe FaceLandmarker achieves ~98% face detection on well-lit, front-facing footage. Low light, side profiles, and fast movement reduce accuracy. The smart crop engine fills gaps with interpolation and falls back to center crop.

**Where do review comments live?** In the reviewer's browser (local storage), keyed per clip. Nothing is uploaded. The reviewer hands them back by clicking **Copy JSON** and pasting the payload.

**Can I use the review page for a private/paid review?** The page is static, so anything you serve it from can reach it. Put it behind your own access control if the clip is unreleased.

---

## Versioning

This project follows [semantic versioning](https://semver.org/). See [CHANGELOG.md](CHANGELOG.md) for release history and [RELEASE_NOTES_v1.1.0.md](RELEASE_NOTES_v1.1.0.md) for the v1.1.0 summary — current version **1.1.0**.

---

## Contributing

Contributions welcome — especially:

- New caption styles (Remotion compositions)
- Platform presets (Snapchat, LinkedIn, X video)
- Multi-language transcription support
- GPU pipeline optimizations
- Split-screen detection improvements

Open an issue to discuss before submitting a PR. See [CONTRIBUTING.md](CONTRIBUTING.md).

---

## Dependencies

| Component | Purpose | License |
|-----------|---------|---------|
| [faster-whisper](https://github.com/SYSTRAN/faster-whisper) | Transcription | MIT |
| [MediaPipe](https://github.com/google-ai-edge/mediapipe) | Face tracking | Apache 2.0 |
| [ffmpeg](https://ffmpeg.org/) | Video processing | LGPL/GPL |
| [Remotion](https://remotion.dev/) | Animated captions (optional) | Source-available |
| [yt-dlp](https://github.com/yt-dlp/yt-dlp) | YouTube downloads (optional) | Unlicense |
| [Pillow](https://python-pillow.org/) | Render gate image checks | MIT-CMU |

---

## License

MIT — see [LICENSE](LICENSE). Dependencies have their own licenses. Remotion is source-available and not bundled; captions are an optional feature requiring a separate `npm install`.

---

<p align="center">
  <sub>Built for creators who want to spend less time editing and more time creating.</sub>
</p>
