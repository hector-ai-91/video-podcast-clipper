# Episode Clipping Workflow — 2026-06-26

Full end-to-end clipping run on an example solo episode (example show, example host).

## Source
- Descript URL: `https://web.descript.com/<project_id>/<hint>`
- Episode: 680s (11.2 min), solo monologue
- Published share URL: `https://share.descript.com/view/<slug>`

## Pipeline Steps Taken

1. `resolve_web_url()` → project_id + comp_id
2. `publish_project()` → job_id → `wait_for_job(timeout=900)` → share_url + download_url
3. `curl -L` download source MP4 (918MB) → `/path/to/work/temp_ep/source.mp4`
4. Scrape share page HTML for transcript URL → download word-level JSON (2389 segments)
5. Read full transcript, score segments on 5-dimension rubric
6. Find word-aligned boundaries via `find_phrase_in_transcript()`
7. Adjust boundaries: expand short clips by finding earlier start phrases, check for mid-word starts
8. Render 7 clips @ 1080x1920 via FFmpeg (sequential, output to log files)
9. Verify: all clips 25-55s, 1080x1920, AAC audio, 3.6-7.3MB

## Clips Produced

| # | Title | Time | Duration | Size |
|---|-------|------|----------|------|
| 1 | Example clip 1 | 30.57-79.01 | 48s | 7.0M |
| 2 | Example clip 2 | 101.03-147.08 | 46s | 6.3M |
| 3 | Example clip 3 | 157.12-191.82 | 35s | 4.3M |
| 4 | Example clip 4 | 283.82-318.79 | 35s | 4.4M |
| 5 | Example clip 5 | 477.62-506.71 | 29s | 3.5M |
| 6 | Example clip 6 | 514.98-554.63 | 40s | 5.1M |
| 7 | Example clip 7 | 631.09-658.17 | 27s | 3.9M |

## Key Learnings

### Solo Monologue Handling
Descript speaker diarization may produce only 2 turns (Intro + one giant host turn covering the entire episode). In this case, ignore turn-level data and work entirely with word-level segments for boundary detection.

### Boundary Expansion Technique
When `find_phrase_in_transcript` returns boundaries producing <25s, find a DIFFERENT start phrase further back in the transcript (not the same phrase + arbitrary extension). Example:
- Too short: "how do you give yourself permission" → "that is where it sits together" (13.9s)
- Expanded: "And so what do we need" → "that is where it sits together" (46.1s)

### Mid-Word Start Detection
After finding boundaries, check the first word. If it's a function word (we, deal, such, ask, the) that implies mid-sentence start, search for an earlier start phrase that begins on a natural sentence opener (And, So, When, What, The, etc.).

### Handle Tuning
Default 1.0s handles work for most clips. But when a clip starts right after a pause or topic change, 0.5s handles prevent pulling in content from the previous thought. Use 0.5s when the clip boundary falls near a speaker turn change or a long pause.

### Sequential vs Parallel Render
On a 2-core VPS, rendering 7 clips sequentially takes ~8-10 minutes total. Parallel rendering causes I/O contention and actually takes longer. Stick to sequential with output redirected to log files.