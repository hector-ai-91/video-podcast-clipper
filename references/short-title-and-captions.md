# Short title + burned-caption treatment (example brand system)

Standing treatment for vertical shorts. The title is a **hook that expires at 3 seconds**;
the captions run the full clip. Both render from one ASS file burned in the same ffmpeg
pass as the crop, so there is no second encode.

## The layout

| element | spec |
|---|---|
| Title | white `#FFFFFF`, bold, ALL CAPS, 2 lines max, left-aligned, inset ~4% from the left edge, **top of block ~15% of frame height**, **`Inter` 51 at PlayResY 960** (34 was rejected as too small — the user asked for 50% bigger, and 51 is what they approved) |
| Show bar | **none — removed by the user.** Never add a show-name subtitle under the title; it was built once and explicitly rejected |
| Title timing | visible `0.00 → 3.00s` only, then gone for the rest of the clip |
| Captions | lower band, centred, bold, ink `#EAF1F8` with a thick black outline, ≤2 lines |
| Emphasis | gold `#F5C15D` inline per word, 1–2 words per cue, gold ≤5% of any frame |

The reference renders to match are the earlier example-show shorts for the *type treatment* — bold
white caps, coloured emphasis in the captions. Two things in those renders are deliberately
**not** copied: their lockup persisted for the whole clip (here it expires at 3s), and it
carried a show-name bar (here there is none).

## ASS recipe

Set `PlayResX`/`PlayResY` to the **delivery raster** so sizes are in real pixels.

```
Style: Cap,Inter,30,&HF8F1EA,&H5DC1F5,&H00000000,&H64000000,1,0,0,0,100,100,0,0,1,3,0,2,26,26,108,1
Style: Title,Inter,51,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,0,0,7,22,22,140,1
```

Type scales with `PlayResY`, so a 51px headline at 960 becomes the same proportion at any
delivery raster — do not hand-tune a second number for 1080×1920. At 51px the two-line block
runs from ~15.5% to ~24% of frame height, which is deliberate: the old 34px block ended near
21% and read as small on a phone. The cost is that the bottom of the block now sits close to
the subject's head on a face crop, so the head clearance has to be re-checked after any size
change rather than inherited from the smaller version.

There is no `Bar` style. `MarginV=140` at `PlayResY=960` puts the top of the title block at
~15% of frame height; it is a starting value, not the spec — measure the rendered row and
nudge it, because font ascent means the requested margin and the visible top edge differ by
a few pixels.

- **ASS colours are `&HBBGGRR`**, not RGB. Ink `#EAF1F8` → `&HF8F1EA`; gold `#F5C15D` →
  `&H5DC1F5`; brand blue `#3E63F5` → `&HF5633E`.
- **Per-word gold is an inline override**, reset back to ink on the same word:
  `is {\c&H5DC1F5}natively{\c&HF8F1EA} integrated`.
- **A filled box needs a non-zero `Outline`.** `BorderStyle=3` draws the box in
  `OutlineColour`, but with `Outline=0` the box has no padding and renders **invisible** —
  the text appears to float with no field behind it and nothing errors. `Outline=5`
  (540-wide) gives a readable fill. Worth knowing for any boxed element, even though the
  show bar itself is no longer used.
- **Position the title with `MarginV` at `Alignment=7`** (top-left), then measure.
- Wrap captions greedily on **characters** (24 at 540-wide, 40 at 1080), never by word count,
  and cap at 2 lines — an over-long line renders edge-to-edge and clips.

## When the crop is bright, busy, or the head sits high

- **Give the title a stroke over a light or busy background.** The recipe's `Outline=0`
  assumes a dark band. On a face crop whose top is a beige wall, bright window or wall
  signage, white type disappears: set the Title style to `Outline=4, Shadow=2` at 1080×1920
  (same white fill) and read a frame at ~0.5 s. The stroke is what carries legibility; it is
  a legibility fix, not a redesign.
- **Clear the head by raising the block, not by shrinking the type.** Measure the top of the
  subject's hair on a real frame. When it sits at ~21% of frame height the default 15–24%
  block lands on the hair — lower `MarginV` from 280 to ~170 at PlayResY 1920 (measured rows
  then run ~10–18%) until the glyph bottom clears the head by ≥50 px, then re-measure the
  rendered rows. The 15% figure is a starting value; the gate is "clear of the frame edge and
  clear of the subject's head".
- **PIL `getlength` is an upper bound, not the rendered width.** At the ASS `FontSize`,
  `ImageFont.truetype(Inter-700, 95).getlength()` reported 972 px while the rendered line
  measured ≈680 px on the pixels (libass advance ≈ 0.7× PIL). Use PIL only to seed a
  conservative auto-fit, then confirm the x-extent on a rendered frame; never quote the PIL
  number as the rendered width.

## Verification — measure pixels, do not ask the eyes

A frame read confirms the words but not the layering, and a missing box looks like a
styling choice. Count pixels off the rendered file:

```python
# title placement: measure the white-text row extents in the top third
white = ((top[:,:,0]>235)&(top[:,:,1]>235)&(top[:,:,2]>235)).sum(axis=1)
rows = [y for y in range(len(white)) if white[y]>20]
assert 0.09 < rows[0]/H < 0.17          # ~15% at default MarginV, ~10% when raised to clear the head
assert rows[-1]/H < 0.20                # block bottom above the hair line measured on the frame

# title expiry + no show bar: brand blue must be absent everywhere in the top third
blue = (abs(top - [62,99,245]).sum(axis=2) < 70).sum()
assert blue == 0                         # any blue field means a bar crept back in

gold = (abs(cap_band - [245,193,93]).sum(axis=2) < 90).sum()  # expect >0 where emphasis lands
```

A brand-blue count is the cheapest proof that the rejected show bar has not reappeared, and
the row-extent measurement is the only way to know the headline actually sits where the
user asked rather than where the style sheet claims.

**Sample inside the overlay's on-screen window, or you are measuring the background.** A
title that expires at 3s does not exist at 5s, 15s or 26s — sampling there measures whatever
is behind it, and a vision read will happily report that "the headline collides with his
cap" when the white text it saw was UI in the screen recording. This produced a false
collision report on a layout that was clean. Constrain the collision check to the window the
overlay is actually visible in (here `0.4 / 1.2 / 2.4 / 2.9s` — the last frame of the window
is where the clearance is thinnest, so never skip it), and treat any vision finding that
names text you did not burn as a sign you sampled the wrong seconds.

Extract frames with `ffmpeg -ss <t> -i clip.mp4 -frames:v 1 -f rawvideo -pix_fmt rgb24 -`
and reshape to `(H, W, 3)`; no image library needed. Run the caption x-extent audit from
clip-extraction-best-practices.md pitfall 14 on the same frames.

**Testing the ASS against the master: an input `-ss` resets the clock to zero.** Running
`ffmpeg -ss <T> -i master.mp4 -vf subtitles=cap.ass -frames:v 1` always renders the t=0
overlay (title + first cue) whatever T you pick, because input seeking shifts the first
frame to PTS 0 — a "title still present at 5 s" read off such a frame is an artifact. Put
`-ss <clip-time>` after the filtergraph (output seek) or sample the encoded file instead.

**Check the emphasis set after the first render, not only the code.** A narrow keyword list
can leave a whole 30-second clip with a single gold cue — count gold pixels across ~8
sampled seconds before calling the style done.

## Filler handling inside cues

Drop `um / uh / uh-huh / erm / hmm / mm / mhm / ah / er` **keyed on the punctuation-stripped
token** (the word JSON carries `"um,"`), while every retained word keeps its own
`startTime`/`endTime`. Cues take the first retained word's start and the last retained
word's end, so a dropped filler never stretches the neighbouring cue.
