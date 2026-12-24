# Shorts Scoring Matrix — v2

Date: 2026-12-23
Supersedes: v1 (`references/shorts-scoring-matrix-v1.md`, archived)
Source of change: Dec 22 2026 — integrate the 8 principles into the shorts scoring matrix (translated from @kusu_17, `references/shorts-8-principles.md`).

This file is the single source of truth for scoring transcript segments for short-form selection. It keeps the v1 criteria and weights, integrates the 8 principles as scoring signals, and adds the combination adjustment and the structure check.

## 1. Base rubric — 5 weighted dimensions (100 points)

Score each dimension 0-100, multiply by its weight, sum. Weights are unchanged from v1 so scores stay comparable and the 65 pass line means the same thing.

| Dimension | Weight | What it measures (v1, kept) | 8-principle signals (v2, added) |
|---|---|---|---|
| Hook Strength | 30% | Contrarian claims, curiosity gaps, value promises | **Surprise** (overturns an assumption), **Novelty** (new angle on a familiar theme), **Entertainment** (fun/tempo), **Debate** (question with no single answer); the first 3s should stop the finger |
| Standalone Coherence | 25% | Self-contained narrative arc | **Story** (beginning → obstacle → ending; small changes that make them want the ending); needs no prior context |
| Emotional Intensity | 20% | Passion, surprise, vulnerability, story | **Emotionality** (joy/anger/sorrow/surprise — a moment where the heart moves), **Relatability** ("this is about me" — puts a specific worry into words), **Debate** (makes the viewer want to give their opinion) |
| Value Density | 15% | Frameworks, named concepts, specific numbers | **Usefulness** (solves a problem; "I didn't know that!"; delivers information the viewer doesn't know and would save) |
| Payoff Quality | 10% | Punchline, natural stopping point | **End = usefulness/payoff** — viewer feels convinced or satisfied; the story arc resolves instead of trailing off |

### Anchors (per dimension)

- 90-100 — exceptional, a top-shelf example of the dimension
- 75-89 — strong, clearly present
- 60-74 — adequate, present but not the reason to watch
- 40-59 — weak, mostly missing
- 0-39 — absent or negative

## 2. 8-principles tags (honest count, never force-fit)

Name only the principles the moment honestly carries — do not bend a clip into a principle it does not have.

Usefulness · Entertainment · Relatability · Surprise · Debate · Emotionality · Story · Novelty

Record on every candidate: `principles: surprise+relatability+usefulness (3)`.

### Combination adjustment (multiple principles > one)

After the weighted base score, add a combination adjustment:

- 1 principle: +0
- 2 principles: +2
- 3 principles: +4
- 4+ principles: +6

Cap the base + combination total at 100. A clip carrying several principles multiplies reasons to keep watching; a single-principle clip is not penalised, it just earns no boost. When two candidates are within 5 adjusted points, the one with more distinct principles ranks first.

## 3. Structure check (opening surprise / middle relatability / end usefulness)

Check the cut's actual arc, not the topic:

- [ ] **Opening (first 3s)** — surprise or curiosity gap stops the finger; not a slow setup. For an external reference format, capture its 0/1/2/3s frames and read the hook with `references/reference-hook-strip.md` (reference strip spec; scoring unchanged).
- [ ] **Middle** — relatability: a specific worry or moment the viewer maps onto themselves.
- [ ] **End** — usefulness/payoff: delivers value or resolves the story; not just a fade.

Apply:

- 3/3 — no adjustment.
- 2/3 — −5 from the final total; note the missing beat.
- 0-1/3 — do not select (below the bar regardless of numeric score).

## 4. Gates (unchanged from v1)

- Min score: **65/100** — final total after the combination adjustment, then the structure subtraction.
- Target set: **6-10 clips at 25-55s each**.
- Length: 25-55s per short.
- Word-aligned boundaries and all other selection/creation rules stay in `clip-extraction-best-practices` Step 2.

## 5. Score line template

```
### N. "<working title>" mm:ss–mm:ss (Ns) — SCORE XX
- Hook Strength (30%): XX → X.X
- Standalone Coherence (25%): XX → X.X
- Emotional Intensity (20%): XX → X.X
- Value Density (15%): XX → X.X
- Payoff Quality (10%): XX → X.X
- Base: XX.X
- Principles: a+b+c (n → +X)
- Structure: opening surprise ✓ / middle relatability ✓ / end usefulness ✓
- Final: XX — PASS/REJECT (min 65)
```

## 6. Worked example

### 3. "The 3-question edit check" 0:42–1:18 (36s) — SCORE 85

- Hook Strength (30%): 90 → 27.0
- Standalone Coherence (25%): 80 → 20.0
- Emotional Intensity (20%): 75 → 15.0
- Value Density (15%): 80 → 12.0
- Payoff Quality (10%): 70 → 7.0
- Base: 81.0
- Principles: surprise+relatability+usefulness (3 → +4)
- Structure: opening surprise ✓ / middle relatability ✓ / end usefulness ✓
- Final: 85 — PASS (min 65)
