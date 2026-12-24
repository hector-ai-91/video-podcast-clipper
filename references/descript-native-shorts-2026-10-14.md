# Native Descript shorts via agent_edit — example guest (example show), 2026-10-14

End-to-end session record for "pull shorts from the [show] episode, put them in the same Descript project, run them through Descript's AI".

## Identifying the right episode

"The recent [show] episode" is ambiguous — confirm with the user before spending credits. Evidence that resolved it here:
- `GET /projects?limit=100` (paginate via `pagination.next_cursor`), sort by `updated_at` — the project touched most recently matched the episode scheduled to publish the next day.
- The episode tracker gives `Descript Link` + `Publishing Date` per episode.
- A promotions tracker shows which episodes already have shorts and on what topic.

## Getting the transcript for free

`GET /projects/{id}` → `publishes[]` gives `share_url` + `composition_id` + `published_at` for every earlier export. The newest one was the live episode cut. Scrape its share page for the word-level transcript:

```python
pat = '"transcript"' + r'\s*:\s*\{ ' + r'\s*"url"' + r'\s*:\s*"([^"]+)"'   # build by concat: write_file strips [^"]
```

15,927 segments, 77:39, two speakers. Same share page also holds the direct MP4 (`"original":{"url":"https://..."}`) for frame sampling.

## Building ranges

- Rebuild into speaker turns (gap > 1.2s or speaker change) and a ~25s-bucketed text stream for reading; a keyword "hook" regex over turns surfaces candidates fast.
- Word-align boundaries with `find_phrase` (strip punctuation from segment bodies, and make sure the *search phrase* itself has no punctuation, or it MISSes).
- Score on the 5-dimension rubric; exclude topics the show's existing shorts already cover (here: two topics already covered).

## The framing trap (the real lesson)

The episode composition alternated guest close-up ↔ wide two-shot. Sampling the source showed wide stretches at 11:19–11:50 and 18:22–19:08+. Two of the first-pass shorts (18:06–18:54 and 11:10–12:03) therefore rendered as a mic/desk/monitor with no face for most of their length. The pre-existing editor-made shorts were perfectly framed — use them as the baseline for what "correct" looks like.

Re-cut from verified close-up windows: 9:53–10:39 (example line A) and 49:18–50:02 (example line B).

Verification that caught it: sample each exported short every 4s → tile into a contact sheet → `vision_analyze` each sheet asking per-tile "is the guest's face in frame?".

## What the agent gets right / wrong

Right: muting host backchannels ("Mm-hmm", "Yeah") and fillers, extending ends to avoid mid-sentence cuts, matching an existing composition's layout/branding, renaming compositions on request, reporting ids/durations.

Wrong: it claims visual checks it did not perform. It returned captions "not confirmed" twice when the exports did carry burned-in captions, and it shipped two face-less shorts while asserting framing was checked. Always verify the export.

## Prompt shape that worked

One batched `agent_edit` for all shorts (model directive as first line, e.g. `Model Request: Claude Sonnet 5.`), per short: title, time range in `m:ss`, hook line, cleaned caption script; then global rules for source composition, "same project", format/branding reference, burn-in captions, filler/interjection trimming, exact naming, no music/end cards. Follow-ups can rename superseded comps to `OLD - <name> (do not use)`.
