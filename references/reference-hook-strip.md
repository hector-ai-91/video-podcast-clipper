# Reference Hook Strip — dense first-3s capture for external reference formats

Date: 2026-12-23
Status: active reference spec
Related: `shorts-scoring-matrix-v2.md` §3 (structure check → opening surprise), `clip-extraction-best-practices.md` Step 2.

Use this when we have a **reference format** in hand — an owned clip or a reference reel
supplied by the client or reviewer — and need to describe its hook concretely before adapting it
to a client-episode short. It does not replace shorts scoring matrix v2; it gives the
matrix's opening-surprise check something literal to point at.

Intake boundary: **never download, scrape or repost a third-party reel.** Reference reels
are supplied locally or held by the client; the strip script reads a local file only.
Nothing from third-party download or scraping pipelines is used here.

## 1. Dense frame-strip spec

Sample **8 frames**, labelled, at the video's **native aspect** (no crop, no scale, no
letterbox):

| # | Timestamp | Label |
|---|---|---|
| 1 | 0 s | `0s` |
| 2 | 1 s | `1s` |
| 3 | 2 s | `2s` |
| 4 | 3 s | `3s` |
| 5 | 20% of duration | `20%` |
| 6 | 40% of duration | `40%` |
| 7 | 60% of duration | `60%` |
| 8 | 80% of duration | `80%` |

- The first four frames give one frame per second across the hook — the region the
  3-second opening check reads.
- The four percentage frames show how the body and payoff are carried (cut rhythm,
  on-screen text, face framing) without encoding the whole reel.
- Skip any timestamp `>= duration` and collapse duplicate timestamps (short clips just
  get fewer frames).
- Keep the frames as JPEGs in their own directory plus a `manifest.json` carrying source,
  duration, native width/height, and each frame's file/label/`t_seconds`.

### Script (adapted, MIT)

`scripts/hook_strip.py` — local file in, labelled strip + `manifest.json` out. Adapted from
`hook-steal-engine/strips.py` in `ericosiu/ai-marketing-skills` (MIT License,
Copyright (c) 2026 Single Grain). The yt-dlp Instagram download path, the carousel-order
command and the gateway pipeline were stripped; this version reads a local file only and
labels the percentage frames explicitly.

```bash
python3 scripts/hook_strip.py <local-video> --out strips/<ref-slug>
```

Tested end-to-end on a synthetic 12 s 360×640 mp4: 8 frames at 0/1/2/3/2.4/4.8/7.2/9.6 s,
all 360×640 (native). Requires ffmpeg/ffprobe on PATH; no other dependency.

## 2. What to look for in the first 3 seconds

Tied directly to shorts scoring matrix v2 §3:

> **Opening (first 3s)** — surprise or curiosity gap stops the finger; not a slow setup.

Read the `0s` / `1s` / `2s` / `3s` frames in order and record a one-line answer per item:

1. **First-frame stop** (`0s`): is there a face/eye contact, a bold text hook, or a
   visual pattern interrupt — or is it an empty stage / slow establishing shot?
2. **Hook claim or question** (`0s`–`1s`): is a surprise, contrarian claim, or debate
   question on screen or spoken in the first second (v2 Hook Strength signals: Surprise,
   Novelty, Debate)?
3. **Tempo signal** (`1s`–`3s`): does something change by 1 s and again by 2–3 s
   (cut, punch-in, text reveal, motion) — or is the frame static?
4. **Curiosity gap** (`3s`): by the end of the hook, is there a reason to keep watching
   (a named problem, an open loop, a before/after)?
   No = the reference hook is weak, whatever its engagement.
5. **Aspect/layout** (native `0s`): vertical/horizontal, text-safe zones, where the
   hook text sits, presence of captions.

Then map the reference to a client-episode candidate: the client clip must pass the same
matrix v2 structure check on its **own** transcript/rendered first 3 s — the reference
shows what a hook can look like, not a score bonus. Matrix weights, pass line (65) and
scoring are unchanged.

## 3. Heuristics for external reference libraries

Use these only when a reference library (or an external-account reference brief) is
actually being built. Both are evidence/tie-break tools — neither changes matrix scoring.

### Outlier-multiple (proof metric)

Raw likes/comments across accounts are not comparable: audience size and posting age
differ. Express each post's engagement as a **multiple of that author's own median**:

```
outlier_multiple = post_engagement / median(author's recent posts' engagement)
```

- `>= 3x` → **outlier** (worth studying as a format that beat its own account baseline).
- `< 3x` → normal variation, not format proof.
- Use the same engagement measure across an author's posts (e.g. likes+comments) and
  enough recent posts for a stable median; note the sample size and date.

Never compare raw counts between accounts, and never use a single viral one-off as proof
of a format without checking the author's median.

### Pattern-family grouping by skeleton (reference-library tie-breaker)

Group references by the **skeleton** of the hook/format — the structural template
stripped of topic and wording (e.g. "myth → correction", "before/after reveal",
"3-number checklist", "contrarian claim → proof").

- Tag each reference with one skeleton label and its creator/source.
- Count **independent creators** supporting a skeleton.
- **Support >= 3 independent creators outranks a one-off** when two formats compete for
  the same slot in a reference library; a single creator's hit is a sample of one, not a
  pattern.
- Ties go to the skeleton with the stronger outlier-multiples within each creator, not
  the bigger raw engagement.

## Attribution

`scripts/hook_strip.py` adapts `strips.py` from `ericosiu/ai-marketing-skills`
(hook-steal-engine skill), MIT License, Copyright (c) 2026 Single Grain. This adapted
version is local-file-only; see its file header for the change list.
