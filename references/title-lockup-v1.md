# Example Title Lockup — approved short format

The standing format for every short in this show unless the user says otherwise. It was approved on
a review render and the user asked for it to be saved as a reusable option — so treat this
file as the option, not as a one-episode artifact.

Render script: a site-specific `render_lockup.py` (not included).

## The lockup

| element | spec |
|---|---|
| **frame** | 9:16, 540×960 for review / 1080×1920 for delivery |
| **crop (PIP master)** | `crop=592:1051:664:29` — exactly 9:16, drops the 29px browser-chrome strip. Do **not** use `608:1080:656:0`; that leaves the tab bar in frame. |
| **headline** | Inter **700**, ALL CAPS, two lines on an explicit `\|` break, **left-aligned** (`Alignment=7`), white `#FFFFFF`, no outline, no box |
| **headline size** | base **64px**, auto-shrunk until the longest line ≤ **470px** |
| **headline top** | ~**10.3%** of frame height (ASS `MarginV=88` at 540×960 with 64px; 57px titles land at 10.2%) |
| **gold bar** | `#F5C15D` (broadcast gold), **8px** tall, x=**26**, y=**217** (22.6%), width = widest headline line **+ ~12–15px** |
| **gap headline→bar** | **15px** |
| **bar→subject** | ~**20px** above the cap (never touching); on screenshare shorts it sits above the screen band |
| **expiry** | headline **and** bar both end at exactly **3.00s** |

No show-name bar. An earlier pass put the show name on a brand blue field beneath the
title and the user had it removed — do not re-add one.

Gold rule: broadcast gold `#F5C15D` on dark video surfaces, **not** daylight `#E8A33D`.
Bar and caption emphasis share the one accent — never introduce a second colour.

## Captions under the lockup

Inter 700, 30px, ink `#EAF1F8`, gold emphasis `#F5C15D` inline per word, black outline 3,
lower band (`MarginV=108`), max 2 lines, greedy character wrap at 24 chars (18 on overflow).

## The auto-fit rule, and why it exists

A fixed 64px does **not** work across titles: "THE BEST THING" is 528px at 64px and would
clip a 540 frame, while "WHY I LOVE" is only 371px and makes a fixed 470px bar look like a
disconnected rule. So:

1. measure every line at 64px with PIL (`ImageFont.truetype(FONT_PATH, 64)`),
2. shrink the size one point at a time until the longest line ≤ **470px**,
3. set the bar width to the measured line width + ~12–15px.

The bar must be sized **from the headline it underlines**, never fixed across a set — a
fixed-width rule is what makes one short look designed and its sibling look broken.

## Review renders vs delivery renders

Author the ASS once at `PlayResX/Y = 540×960`; libass rescales it to any raster, so the
1080 final needs no second subtitle file and the two can never disagree about wrapping.
Only **bare ffmpeg filters** need rescaling by hand:

| element | 540×960 review | 1080×1920 delivery |
|---|---|---|
| headline | `MarginV=88`, ASS auto-scales | same ASS |
| gold bar | `x=26 y=217 w=<fit> h=8` | `x=52 y=434 w=<2×fit> h=16` |
| blur radius (screenshare) | `boxblur=18:4` | `boxblur=28:4` |

Measured on the delivered finals: headline top **10.2–10.3%**, bar `y 434–449`
(**22.6%**) on all three, bar widths **940 / 940 / 766px** — i.e. two clips auto-fitted to
57px and 64px still read as one system because the bar follows the headline.

Delivery encode: target ~**25 MB** at 1080p, bitrate solved per clip from its duration and
encoded two-pass (recipe in the parent clip-extraction-best-practices.md, Step 6). Review files stay 540×960
crf 26 veryfast.

## Verification recipe (probe the render, never trust it)

For each clip, on the **rendered file**, at `t=1.2s` and `t=3.4s`:

- headline — count bright rows in the top half; expect a block starting ~10.3%
- gold bar — count pixels within ~25 of `(245,193,93)` per row; expect a band of
  **8 rows** (8px at 540, 16px at 1080) and **0 at 3.4s**
- chrome — count bright pixels in the top 26 rows (52 at 1080); expect **0**
- text extent — measured bright columns; the right margin must stay well clear of the edge
  (a 57px auto-fit measured x 23–472, right margin 67px)
- captions at delivery — measure the band at `y 1593–1702` on 1080 with a **>200** threshold:
  longest line ~701px of 1080 against a 960px limit, gold `#F5C15D` counting ~2,000px on an
  emphasis cue

Vision-check one frame per clip as well — pixel counts prove the bar exists, they cannot
tell you whether it reads as an underline or a stray rule.
