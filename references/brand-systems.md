# Brand systems — pick the right one before rendering

Two brand systems often coexist: one for social/video assets, one for the website/UI.
Getting this wrong puts the wrong palette and typeface on a video, with no error.

| | **Social / show system** (use for videos, shorts, covers, decks) | **Website / UI system** (use for web only) |
|---|---|---|
| Canonical source | Brand Spec v1.4 + Social & Cover Standards v2 | website design tokens (not included) |
| Type | **Space Grotesk** display · **Inter** body · **Newsreader** voice (italic, names) | **Raleway** + **Lato** |
| Blues | brand `#3E63F5` · anchor `#145B95` · pulse `#4FD8FF` | `#85BCEA` · `#002E5D` · `#145B95` |
| Gold | `#E8A33D` (light) · `#F5C15D` (broadcast) · `#B07A1F` gold *text* on light | — |

**Rule of thumb:** if the show's `Branding Guidelines` field mentions *Social & Cover Standards*, *Brand Spec*, or *mark-forward*, use the **social**
system. Raleway/Lato and `#85BCEA` never belong on a show asset.

## Locked tokens (from the brand page's CSS block)

```css
/* Daylight is default; dark mode opts in */
:root {
  --paper:#F8FAFC; --panel:#FFFFFF; --mist:#E4EDF6; --ink:#0A1830;
  --voice:#3E63F5; --anchor:#145B95; --pulse:#4FD8FF;
  --gold:#E8A33D; --gold-text:#B07A1F;
  --ramp:linear-gradient(90deg,#145B95,#3E63F5,#4FD8FF);
}
[data-mode="broadcast"] {
  --paper:#081426; --panel:#0E2A47; --mist:#0E2A47; /* dark navy */
  --ink:#EAF1F8; --steel:#94A6BC; --gold:#F5C15D;
}
```

## The rules that constrain a caption spec (not decoration)

- **One ink + one gold per mode; the backdrop decides the ink.** Gold is
  mode-dependent: `#E8A33D` on light, **`#F5C15D` on dark mode**; small gold
  text on light must be `#B07A1F`.
- **Gold ≤5% of any frame** — one moment (a rule line or the mark's core), never more.
- **The Ramp is a treatment only** — hovers and key words. Never a motif, never in
  the mark, and **gold never enters the ramp**.
- **Retired accents:** older emerald, violet and crimson tokens are discontinued.
  The palette is the blue family + gold, nothing else.
- **Accessibility floor:** Ink on Paper ≈15:1 AAA · Air on dark navy ≈14:1 AAA ·
  brand blue only on buttons/large elements with white 600+ text.
- **Brand blue never appears inside the mark.** No gradients, no rotation in the mark.
- Safe zones: **120px top/bottom clear on short-form frames**; 8% margin on covers.
