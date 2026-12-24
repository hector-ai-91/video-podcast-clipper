# Revision rounds on a delivered short (vN → vN+1)

When a reviewer returns notes on a rendered short ("remove the second 'like' at 5 s", "reduce the pause at 19 s",
"cut the double take, keep one clean pass"), the job is to change only what was asked and prove the rest is
untouched. A round is: locate the delivered file + its build constants, check they agree, plan the edit, measure
the framing on the master before rendering, build once, audit the rendered file, diff the transcript.

## 1. The build constants can disagree with the file that shipped

Each round leaves `projects/<show>/shorts-vN/short_N/` (mp4, report.md, edit_points.md,
captions.ass, meta.json, build_vN.py, verify.py) and, while it survives, a scratch build dir with
`spans/`, `concat.mp4`, `audio.wav`. The `SPANS` list in `build_vN.py` (name, word-index groups,
src_in, src_out, crop, kind) is the machine-readable plan; the report is prose derived from it.

**Before building vN+1 from that plan, verify the delivered vN file against it.** A prior round can
render from one variant and then update the constants (or write the report from the plan), and the
mismatch is invisible because the verify script reads the crop from `meta.json`, never from the pixels.
Two cheap checks on the delivered mp4:

- **Face width per span (YuNet on rendered frames).** Base crop (960-wide source crop → 1080) lands at
  ~28–30 %W face width; the 1.20× punch (800-wide) lands at ~34–38 %W. A span whose measured face
  width matches the *other* scale is rendered in the other crop.
- **SIFT + `estimateAffinePartial2D`** between a frame from each render at the same span. The model's
  scale component is the crop-width ratio (1.200 between base and punch) and the translation recovers
  the crop-x offset (a base crop `x=1092` vs punch `x=1183` gives `1.2·x − 121`). This is the fastest
  way to prove which crop a prior render actually used.

When they disagree, decide in the reviewer's interest: re-crop to the constants only if that fixes a
defect the prior file actually shipped (a same-framing head jump the intended punch covers); otherwise
match the delivered file. Either way say it in the report as a flag — it is a visual change to a span
nobody asked to touch.

## 2. Turn each note into a span change, then plan BOTH new joins

**Caption-only note.** When the note offers caption text or a timeline cut ("caption text only if the
audio word stays natural, or timeline-remove it if it cuts clean"), choose caption-only for natural
spoken repetition (a doubled "like", "that"): drop the display word by index from the display list,
strip the trailing comma from the previous token (a dangling comma reads like a typo), rebuild the ASS
from the same span clock. Spans, audio and timing are untouched — say "caption text only" in the report
and name the audio words that remain.

**Timeline edit** (pause trim, double take). Removing material inside a block turns one continuous
span into two and creates **two** new joins; each needs its own cover decision before rendering.

- Same crop → same-framing join. The head jump at that join is
  `Δ%W = (nose_x_after − nose_x_before) / crop_width × 100` — it depends only on the two source frames
  and the crop **width**, not on the crop x. Shifting the crop re-centres both sides and leaves the
  jump unchanged; there is no "best x" that fixes it.
- The covers are a **scale change** (put the span after the join into the punch block, or pull it out)
  or different source points. With the two house scales (base 960-wide, punch 800-wide, ratio 1.20), a
  join whose source head displacement exceeds ~4 %W of the crop width needs the scale change.
- Widening a span to keep an old, well-behaved join usually creates another cut for the words you
  added; prefer the two-span edit whose residual problems are the small, honest ones.
- **A pause trim is usually cutting more than a pause.** A caption page holding two words for 2+ s is
  not proof of silence: the source window can hold untranscribed speech (an off-mic "Yeah", crosstalk).
  Check the RMS envelope (§3) over the whole window and cut that too.

**Measure first, on the master.** YuNet on the uncompressed source (e.g. 3840×2160) at the boundary
frames plus ~0.1 s samples across each candidate span, convert to %W for each candidate crop `(x, w)`:
for a crop `w` at `x`, `nose% = (nose_x_src − x) / w × 100`. Choose the crop block per span so every
span mean lands near 50 % and every same-crop join has a small delta — *then* render once. Picking
crops after the render only finds the problem.

## 3. Find the cut edges in the audio, not in the transcript

```bash
ffmpeg -v error -ss <t-0.25> -t 0.5 -i master -vn -ar 16000 -ac 1 -f s16le - \
 | python3 -c "import sys,array,math; a=array.array('h'); a.frombytes(sys.stdin.buffer.read()); hop=320;\
 [print(round(<t-0.25>+i/16000,3), round(20*math.log10(math.sqrt(sum(x*x for x in a[i:i+hop])/hop)/32768+1e-9),1)) for i in range(0,len(a)-hop,hop)]"
```

- Place `src_in` / `src_out` in the local minimum between words — the gap usually reads −45 dB or
  lower over 40–80 ms.
- Descript alignment times run ~50–100 ms **early** against the master audio. The house convention:
  `src_in` ≈ 60–100 ms before the word start, `src_out` ≈ 50–110 ms after the word end.
- Whisper word timestamps are no help at edges (`word.probability` is often 0.05–0.3 there, and a
  small model drops a short off-mic interjection entirely) — use them only to learn *what* may be said.
- After the render, measure the mp4 audio at each new cut: a clean join is ≤ −44 dB on both sides.
  A burst at the boundary is a word tail that the edge cut through.

## 4. Audit the rendered file, not the plan

- Keep the delivered vN mp4 untouched: record its sha256 before and after.
- Reuse the previous round's verify script with new paths (YuNet every frame, caption gap/overlap/
  stacking audit + per-frame blank scan, cut table, grade patch, contact sheet with both sides of every
  cut + cut sheet + page-change strips). It is the thing that catches the new joins.
- **Prove untouched spans did not change by diffing the two `verify.json` cut tables.** Cuts whose
  source join and crop are unchanged must report the same Δnose / ratio / frame-diff. A cut that moved
  where nothing was meant to change is a crop or boundary you altered by accident (or a prior-round
  mismatch from §1).
- Diff the transcript/caption stream for the report: span table before/after, word-group change,
  caption events/pages before/after, which pages changed, and the caption text both sides.
- Every flagged join gets its numbers (cut index, clip time, Δnose %W, face-w ratio, frame-diff), its
  cause, and what a fix would cost. Never hide a same-framing delta over the 3.8 %W benchmark, even when
  it is inherent to the note.

## 5. Disk, sibling jobs, versioning

- Before rendering: `df -h /path/to/workspace` and `ps aux | grep ffmpeg`. One media job at a time on this box;
  queue behind a running sibling lane. Old per-frame probe directories (`probe/`, `probe2/` jpg
  folders from earlier rounds) are the cheapest room when the volume is full; a round's own
  `spans/` + `concat.mp4` + `audio.wav` are cleared once the verified file is copied into the project.
- Write `short_<show>_N_v(N+1).mp4` into a new `shorts-v(N+1)/short_N/`; never
  overwrite the prior version. Copy the exact `captions.ass` that was baked in. Record the round in
  `PROJECTS.md` and `LOG.md` only.
