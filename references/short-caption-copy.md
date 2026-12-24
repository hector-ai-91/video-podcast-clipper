# Short-form caption copy (IG + YT)

Applies after the render is verified: turning an approved short into the caption block that ships with it.
One block per short, written once, shipped verbatim to **Instagram (Reels caption)** and **YouTube Shorts
(description)**.

## Procedure

1. **Pull the clip's transcript slice first.** Load the word JSON, filter `a <= startTime <= b` for that
   clip's verified window, join the bodies. Read it. Do not write from the title, the hook you remember,
   or the episode summary — the copy has to describe what is in these 25–40 seconds.
2. **Draft four parts:** hook line → 2–4 short body paragraphs → one closing CTA → hashtag line.
3. **Measure every gate in code** (script below), against the composed string, not the parts.
4. **Label provenance inside the copy file**: a table mapping each clip to its window, word count, and the
   exact spoken phrases each claim rests on. Where a paragraph is your framing rather than the speaker's
   words, say so in the file.
5. **Hand the block over whole.** If a review page mirrors the copy, whoever publishes re-pulls the block
   from the file rather than retyping it; when one block changes, re-pull that block only and say which.

## Structure that works

```
<hook: one sentence, ~85 chars, survives feed truncation>

<paragraph: what the clip says, in the speaker's cadence>

<paragraph: the specific mechanism or example>

<closing line: the wider point, or the setup instruction>

<CTA: where the full thing lives>

<hashtags: 6–8, platform-relevant, no stuffing>
```

Hook examples that track the clip rather than the title:

| title | hook |
|---|---|
| The Best Thing About Your Tool | "The best thing about your tool isn't the AI. It's that the AI already knows the product." |
| Underrated Workflow Perks | "Our work happens in a voice memo now. Not in manual updates." |
| Why I Love AI Assistants | "Give the AI the context once and it stops burning tokens searching for it." |

## Gates (Instagram ceiling, YouTube description ceiling, hashtag cap, title cap)

```python
IG_CAP, YT_DESC, IG_TAGS, YT_TITLE = 2200, 5000, 30, 100

text = hook + body + cta + tags          # the literal string that ships
assert len(text) <= IG_CAP               # IG is the binding ceiling
assert len(text) <= YT_DESC              # YT has more room; same block still fits
assert len(tags.split()) <= IG_TAGS
assert len(title) <= YT_TITLE
print(len(text), IG_CAP - len(text), "spare")
```

Print the numbers and put them in the handoff table. "Comfortably under" is not a measurement.

**The ceiling is not the target.** A 25–40 s Reel lands well around 700 characters; filling 2,200 produces
padding the viewer never expands. The single legitimate reason to extend is search: the **YouTube
description is the only indexed field** among the two platforms, so length belongs where a real query
exists — and only there. Extending one clip for search and leaving the others short is the correct shape,
not an inconsistency.

## Grounding rules

- Every factual claim traces to words inside that clip's window. Check them against the slice, not against
your memory of the episode.
- No number the speaker did not say. Setup times, percentages, counts and prices are the easy ones to
  invent while trying to sound concrete; cut them.
- Interpretive lines are allowed and often good ("the model isn't the variable, the context is") — just mark
  them editorial in the copy file, so the next session does not defend your sentence as the speaker's.
- Nothing the clip does not deliver. A caption promising a walkthrough the 30 seconds never shows is a
  bounce, not a hook.

## Distribution scope

Platform scope is decided per asset. An episode can be constrained (single-platform, no feed, no Apple or
Spotify) while its Shorts go everywhere — the constraint in an episode's name is not automatically a
constraint on the derivative. Confirm scope before drafting, because the cost of guessing is a second copy
version per short: a per-platform truncation written for accounts that are not live yet is pure rework.

## Handoff

- Copy file lives beside the renders (e.g. `<job>/SHORTS-COPY-<platforms>.md`), one section per short with
  its character count in the heading and the literal block in a fenced code block so a copy button or a
  human can take it without reformatting.
- Board rows get the copy only after approval; before that the row carries the preview URL and says so.
- Keep durations platform-neutral in the title. The same title ships to both.
