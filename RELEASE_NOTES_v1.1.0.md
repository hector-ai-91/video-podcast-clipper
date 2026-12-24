# Video Podcast Clipper v1.1.0

Release date: 2026-12-24

A minor release. The pipeline is unchanged — this version adds the working material that makes clip selection sharper and review rounds faster: a short-form scoring matrix, a reference-hook strip spec, three helper scripts, and a static review page for timestamped feedback.

## Highlights

### Review pages: timestamped notes, machine-readable back

Render a review cut, put it on a static page, and let the reviewer mark the exact second. The page is one HTML file — an HTML5 `<video>` player plus a comment widget anchored to the playhead.

- Reviewer plays, pauses, clicks **Add comment at m:ss**, and types.
- Comments live in the reviewer's browser, keyed per clip — reload-safe, nothing uploaded.
- **Copy JSON** returns a `video-review-comments` v1 payload you can paste straight into a chat with your agent.

`review-pages/` is a working template with synthetic placeholder content: copy the folder, drop your review render and a `poster.jpg` beside `index.html`, serve it statically, and go. The full contract is in `references/review-page-comments.md`.

### Short-form scoring matrix v2

`references/shorts-scoring-matrix-v2.md` is the current source of truth for scoring short clips:

| Dimension | Weight |
|-----------|--------|
| Hook Strength | 30% |
| Standalone Coherence | 25% |
| Emotional Intensity | 20% |
| Value Density | 15% |
| Payoff Quality | 10% |

The 65 pass line and the weights are unchanged from v1, so scores stay comparable. What's new is how it scores:

- **8 principles as signals** — usefulness, entertainment, relatability, surprise, debate, emotionality, story, novelty. Tag only the ones the moment honestly carries.
- **Combination adjustment** — a clip that lands several principles scores above its base.
- **Structure check** — the opening must land a surprise and the ending must resolve as a payoff, or the clip gets cut.

### Reference-hook strip

`references/reference-hook-strip.md` and `scripts/hook_strip.py` describe a reference format's opening concretely: 8 labelled frames at 0/1/2/3 s and 20/40/60/80% of duration, native aspect, no crop. It reads a local file only — no downloading or reposting anyone else's reel.

```bash
python3 scripts/hook_strip.py reference.mp4 --out strips/
```

### Two more helper scripts

- `scripts/render_gate.py` — pixel gate on rendered review files. Grabs frames where the title lockup should be live and where it should be gone, then checks the bar, the layout padding (band vs full), and caption margins. Exits 1 if anything fails, so it can gate a batch.
- `scripts/scratch_stability_scan.py` — for screen-recording sources. `census` lists every static run long enough to be a clip; `box` checks a candidate window inside the exact crop rectangle you will render.

```bash
python3 scripts/render_gate.py exports/vertical/*.mp4 --layout band
python3 scripts/scratch_stability_scan.py census --master master.mp4
```

## New documentation

- `README.md` — new sections for short-form scoring, review pages, and helper scripts; updated file organization.
- `CHANGELOG.md` — first changelog for this repository.
- New `references/` docs — 20 new: `brand-systems.md`, `blurred-background-vertical-2026-06-27.md`, `clip-boundary-alignment.md`, `descript-native-shorts-2026-10-14.md`, `episode-clipping-workflow-2026-06-26.md`, `face-tracked-vertical-crop-2026-06-26.md`, `hls-streaming-extraction-2026-06-27.md`, `reference-hook-strip.md`, `review-page-comments.md`, `screenshare-band-v1.md`, `setup-verification-2026-07-15.md`, `short-caption-copy.md`, `short-revision-rounds.md`, `short-title-and-captions.md`, `shorts-8-principles.md`, `shorts-scoring-matrix-v1.md`, `shorts-scoring-matrix-v2.md`, `thumbnail-composition.md`, `title-lockup-v1.md`, `variable-framing-ffmpeg-shorts.md` — plus an updated `clip-extraction-best-practices.md`. See [`references/`](https://github.com/hector-ai-91/video-podcast-clipper/tree/main/references) for the full set.
- Review-page template — `review-pages/` (4 files: `index.html`, `example-review.mp4`, `poster.jpg`, `manifest.json`); listed above.

## Upgrade

No breaking changes. Nothing in the existing pipeline changed.

```bash
pip install pillow   # needed by render_gate.py and scratch_stability_scan.py
```

`ffmpeg` and `ffprobe` on `PATH` remain required for the scripts and the pipeline.

## Known limits

- Review pages are static: comments stay in the reviewer's browser until they click **Copy JSON**. There is no server-side store by design.
- `render_gate.py` defaults target the included review layouts. If you change title timing or layout padding, pass `--no-title` or adjust the layout flag.
- `scratch_stability_scan.py` is built for screen recordings with a fixed crop rectangle. It is not a general motion detector for talking-head footage.
- Face tracking accuracy still depends on lighting and framing (~98% on well-lit front-facing footage; lower on profiles and fast movement).
