# Changelog

All notable changes to Video Podcast Clipper are recorded here. This project follows [semantic versioning](https://semver.org/).

## [1.1.0] — 2026-12-24

Minor release: adds short-form best-practice references, three helper scripts, and a review-page template.

### Added

**Review pages**
- `review-pages/` — static review-page example/template: HTML5 video player plus a timestamped comment widget anchored to the playhead. Reviewer adds comments at `m:ss`, comments persist in browser local storage per clip, and **Copy JSON** emits the `video-review-comments` v1 payload.
- `references/review-page-comments.md` — page contract: section wiring, per-clip storage keys, payload shape, and publish checks.

**Reference docs — 20 new, 1 updated**
- `references/brand-systems.md` — brand token and typography guide (generic, with illustrative palette values).
- `references/blurred-background-vertical-2026-06-27.md` — blurred-background fallback for vertical crops.
- `references/clip-boundary-alignment.md` — word/sentence-boundary alignment rules for cut points.
- `references/descript-native-shorts-2026-10-14.md` — native Descript shorts workflow.
- `references/episode-clipping-workflow-2026-06-26.md` — end-to-end episode clipping workflow.
- `references/face-tracked-vertical-crop-2026-06-26.md` — face-tracked vertical crop implementation reference.
- `references/hls-streaming-extraction-2026-06-27.md` — HLS extraction from share pages.
- `references/reference-hook-strip.md` — dense first-3s frame-strip spec for describing a reference format (8 labelled frames at 0/1/2/3 s and 20/40/60/80% of duration, native aspect). Local files only; no downloads or reposts.
- `references/screenshare-band-v1.md` — screenshare band layout spec.
- `references/setup-verification-2026-07-15.md` — verified environment state (packages, GL workaround, model paths, working directories).
- `references/short-caption-copy.md` — short-form caption copy procedure (IG + YT).
- `references/short-revision-rounds.md` — revision-round procedure for a delivered short (vN → vN+1).
- `references/short-title-and-captions.md` — short title and burned-caption treatment.
- `references/shorts-8-principles.md` — the eight principles for short-form views.
- `references/shorts-scoring-matrix-v1.md` — archived v1 short-form matrix, kept for comparison with past rounds.
- `references/shorts-scoring-matrix-v2.md` — current short-form scoring matrix: 5 weighted dimensions (Hook 30 / Standalone Coherence 25 / Emotional Intensity 20 / Value Density 15 / Payoff Quality 10), 65 pass line, 8 principles as scoring signals, combination adjustment, and structure check. Keeps v1 weights so scores stay comparable.
- `references/thumbnail-composition.md` — thumbnail composition notes (1280×720 cover).
- `references/title-lockup-v1.md` — title lockup format spec.
- `references/variable-framing-ffmpeg-shorts.md` — variable-framing ffmpeg recipe for shorts.
- `references/clip-extraction-best-practices.md` (updated) — adds pitfalls §12–19, Step 0 Show Profile, and the Step 2b SRT candidate pass; cross-references point at the new docs.

**Helper scripts**
- `scripts/hook_strip.py` — extract the labelled reference-hook frame strip from a local video and write `manifest.json`.
- `scripts/render_gate.py` — pixel gate on rendered review files: checks title lockup appears and expires, band vs full layout padding, and caption ink margins. Exits 1 on any failure.
- `scripts/scratch_stability_scan.py` — `census` finds static runs (clip pool) across a screen-recording master; `box` checks motion inside the exact crop rectangle you will render.

**Docs**
- `README.md` — new sections for short-form scoring, review pages, and helper scripts; updated file organization and install notes (Pillow).
- `CHANGELOG.md` — this file.
- `RELEASE_NOTES_v1.1.0.md` — release notes.

Release totals: 27 new files (20 references, 3 scripts, 4 review-page files) plus `CHANGELOG.md` and `RELEASE_NOTES_v1.1.0.md`; 2 files updated (`references/clip-extraction-best-practices.md`, `README.md`).

### Changed
- `README.md` — agent-specific naming replaced with generic agent-tool wording; documents version `1.1.0` and the new reference/script/review-page files.
- `references/clip-extraction-best-practices.md` — evolved Dec-23 version (pitfalls §12–19, Step 0 Show Profile, Step 2b SRT candidate pass); formerly 11 pitfalls.
- File organization tree lists the new references, scripts, and `review-pages/`.

### Fixed
- Nothing user-facing in this release.

### Upgrade notes
- No breaking changes. Existing `clips.json`, transcript, and export flows are unchanged.
- New helper scripts need `pillow` (`pip install pillow`) plus `ffmpeg`/`ffprobe` on `PATH`.

Release tagging: the `v1.1.0` tag and GitHub release are created at publish time on `main`.

## [1.0.0] — 2026-10-14

Initial public release. Unversioned before this changelog; recorded retrospectively from the repository history.

### Added
- Full pipeline: `transcribe.py`, `snap_boundaries.py`, `face_track.py`, `smart_crop.py`, `render.py`, `render_captions.py`, `export.sh`, and the `captions_remotion/` Remotion project.
- `references/scoring-rubric.md` — 8-dimension neuro-engagement rubric, 65 pass line.
- `references/clip-extraction-best-practices.md` — word-boundary alignment, transcript handling, and ffmpeg safety practices.
- `SKILL.md`, `README.md`, `CONTRIBUTING.md`, MIT `LICENSE`.
- Error handling across the pipeline: source integrity, atomic writes, crop validation, output verification.

[1.1.0]: https://github.com/hector-ai-91/video-podcast-clipper/compare/0edf37d...v1.1.0
