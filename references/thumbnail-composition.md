# Thumbnail composition (1280×720 YouTube cover)

A thumbnail is a derivative asset: it carries the promise, so the copy and the frame are chosen
separately and the layout is held fixed between candidates.

## 1. Find the frames before designing anything

Classify the master by sampling a labelled contact sheet (one frame every 15 s, timestamp burned in
with `drawtext`, tiled 4×4) and reading it. In a slide-deck master the presenter is usually **large
only for the opening stretch**, then drops to a corner PiP for the rest of the episode and never comes
back — so **every candidate has to come from that stretch**, and a frame picked from the PiP section is
a face-less crop with an oversized head missing.

Shortlist inside that stretch by measurement, not by eye: per second, score the face blob (skin-tone
connected region on a coarse grid) multiplied by edge sharpness of the face box (`ImageFilter.FIND_EDGES`
+ `ImageStat`; no numpy needed). Then confirm each finalist **at full size** — a scored shortlist still
ranks an open mouth or a hand near the chin as good.

## 2. One layout, N frames

The variable the reviewer cares about is the **frame**, not the layout. Three different layouts answer a
question nobody asked and come back as "that doesn't work"; three frames under one layout produce a
choice. Keep copy, colour, type size and rule identical across candidates and label each by its
timestamp.

## 3. Moving the subject to a requested x

"Slide the background so the head sits at x = 0.70" cannot be done by cropping a centre-right subject:
cropping only ever moves them **left**. Instead keep the plate at full height, crop its right edge and
paste it at an offset, filling the vacated left band with the brand navy field the text already sits on.

```python
plate = frame.scale(1280x720).crop((0, 0, 1280 - SHIFT, 720))
canvas.paste(plate, (SHIFT, 0))     # SHIFT = (target_x - current_x), here 300 px
```

The navy field doubles as the text panel, so the shift costs nothing visually — and it is where any
background treatment (geometry, texture) belongs, masked to the panel so it never crosses the face.

## 4. Type, and the weight that silently doesn't exist

- Display face is **Space Grotesk**; body/eyebrow is **Inter** (social brand system, not the website
  Raleway system — see `brand-systems.md`).
- The bundled `SpaceGrotesk.ttf` exposes only **Light / Regular / Medium / Bold**. Asking for `"Black"`
  raises `list.index(x): x not in list`, and a `try/except: pass` around `set_variation_by_name` renders
  the frame in **Light** with no error — the type just looks thin.
- **Verify the weight landed** by measuring the string: `font.getbbox(line)[2]` must be wider than the
  same string in the default weight, or assert the requested name is in `get_variation_names()` first.
  Add `stroke_width=2, stroke_fill=colour` when Bold still reads light at feed size.

## 5. Colour and the gold budget

Dark-mode tokens: paper `#081426`, panel `#0E2A47`, ink `#EAF1F8`, steel `#94A6BC`,
gold `#F5C15D`, pulse `#4FD8FF`. **Gold is capped at ≤5 % of the frame** — measure it by counting
pixels within ±30 of the gold triple and dividing by the raster; a headline line plus a rule lands
around **4.3 %**, which leaves almost no room for a second gold element.

Secondary texture (geometry, lattice, rules) uses **pulse**, not gold: a flower-of-life lattice at
~10–15 % alpha inside the navy field reads as an intentional motif and spends no gold budget.

## 6. The panel must be fully opaque

A 92 %-opaque scrim lets the slide's own headline ghost through behind your type, which reads as an
unfinished render. Composite at **255** up to the point where the presenter starts, then fade to 0 over
~230 px. Check at full size **and** by sampling: residual ghost text is obvious in a frame that a pixel
gate would pass.

## 7. Gate at 168 px, then hand over

Downscale to **168 px wide** and read it back (nearest-neighbour upscale makes the lost detail honest).
What must survive: the headline and the face. What is allowed to become mush: the eyebrow, background
UI texture, small marks. Ship the full-size file plus the 168 px proof on the same review page.

State the brand audit before submission, with numbers: paper/ink/gold/pulse hexes, display face, and
**gold as a measured percentage of frame**.
