# Screenshare band — example show shorts layout (2026-10-21)

Second layout in the example show system, for the **screenshare portions** of a PIP master. Same title
lockup, same captions — only the picture region changes.

Render script: `/path/to/scripts/screenshare/render_ss.py`.

## Geometry (540×960 review; double the bare-filter numbers for 1080×1920)

| element | 540×960 review | 1080×1920 delivery |
|---|---|---|
| screen band | **540×550 at y=235**, full-bleed | 1080×1100 at y=470 |
| band content | crop into the **content panel** being discussed, scaled to band width | same, ×2 |
| background | the same crop, scaled to fill and `boxblur=18:4` (`28:4` at 1080) | idem |
| lockup | unchanged — headline ~10.2%, bar y 217–224, both expiring at 3.00s | ×2 |
| captions | unchanged — `MarginV=108`, band lands y 797–854, clear of the band | ×2 |

The band's aspect (540:550 ≈ 0.98) fixes the crop's aspect: **source_h = source_w × 550/540**.
Crop width is the one free parameter; pick it so the thing being discussed fills the band.

## Why a panel crop, not the whole frame over a blur

Measured on the same window at 540: a full-frame layout leaves the page body text
unreadable (0.56× native, and it drags in the sidebar, the AI panel and the Windows taskbar);
the panel crop reads cleanly at 540 and is *native resolution* at 1080. The document title
and section headings must be inside the crop — they are what tells a viewer what they are
looking at.

Crop away, always: the tab strip (`y < 88`), the Windows taskbar (`y ≥ 1034`), the left
application sidebar, and the right AI chat panel.

## The presenter is in the lower-left, and that is the whole problem

On this master the webcam overlay occupies roughly **x 0–595, y 543–1080** during screenshare
stretches, and the page title starts at **x ≈ 455**. They overlap horizontally but never
vertically — the title is at y 129–206, the shoulder at y 543+. So:

- a crop starting **≥ x 600** excludes the presenter but amputates the page title
  ("Transcripts" renders as "nscripts", "Modern Masculinity" as "odern Masculinity");
- a crop starting **≤ x 455** keeps the title but shows a soft shoulder sliver
  (≈10% of the band width) in the bottom-left corner;
- a crop whose bottom stops at **y ≈ 540** excludes the shoulder but is only ≈444 px wide,
  which loses the right-hand columns and needs a 2.4× upscale at 1080.

**Keep the title and accept the sliver.** A chopped page title reads as a broken crop to
anyone; a soft corner shoulder reads as the presenter. Verified by rendering both and
asking which one a viewer would call a mistake — the cut title lost unambiguously.

## Verification gates

On the rendered file: bar rows present at 1.2 s and **0** at 3.6 s; headline block starting
~10.2%; **0** bright rows in the top 26 (chrome); caption extent inside x 26–514 (measured
108–431  worst case); and a vision read of the band confirming the page title is whole and
no text is clipped at the left edge.
