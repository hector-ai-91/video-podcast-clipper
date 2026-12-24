# Clip Boundary Alignment — Pitfalls & Best Practices

**Created**: 2026-06-10 from an example client session
**Severity**: CRITICAL — misaligned boundaries were the #1 cause of rework in this session

---

## Pitfall 1: Arbitrary Timestamps vs. Word-Level Boundaries

**Problem**: Using rounded second timestamps (e.g., "start at 09:53") that don't align with actual word boundaries in the transcript. This causes clips to start/end mid-word or mid-sentence.

**Root cause**: The Descript word-level transcript has timestamps to the millisecond for every word. Rounding to whole seconds almost always lands in the middle of a word or speaker turn.

**Fix**: ALWAYS find the exact word in the transcript and use its `startTime`/`endTime`:
```python
# BAD: arbitrary rounded timestamp
ffmpeg -ss 593 -t 42 ...  # 09:53 — lands mid-word

# GOOD: exact word timestamp from transcript
# "you" at 599.82s, "chocolates" at 600.39s
ffmpeg -ss 599.82 -t 98.4 ...
```

---

## Pitfall 2: Descript Transcript Gaps

**Problem**: Descript word-level transcripts can have large gaps (60+ seconds) where no words are labeled, even though audio/speech is continuous. This happened in one speaker block from ~10:03 to 11:11 — 69 seconds with zero word segments.

**Root cause**: Descript's AI transcription sometimes fails to segment fast or overlapping speech, leaving gaps in the word-level data while the block-level text is complete.

**Fix**: 
1. When you encounter a gap, check if the speaker block continues before/after it
2. Use the block-level boundaries (speaker turn start/end) as the authoritative range
3. Match the user's provided text to the block text to find true start/end words
4. Don't assume silence just because word-level data is missing

---

## Pitfall 3: User Text vs. Descript Text Mismatch

**Problem**: The user provides cleaned-up transcript text (no filler words, no false starts), but the Descript transcript contains all the ums, ahs, repetitions, and false starts. The same sentence can be 50 words in Descript but 20 words in the user's version.

**Fix**:
1. Match the user's text to the Descript text by finding key phrases (not word-by-word)
2. Use the FIRST and LAST recognizable phrases as anchor points
3. Accept that the Descript version will be longer/have more filler — that's OK
4. The user's text defines the CONTENT; the Descript transcript defines the TIMING

---

## Pitfall 4: "Keep Length" Ambiguity

**Problem**: User said "keep clip 2's length" while also providing text that was 2x the original duration. Ambiguous whether they meant:
- (a) Keep the same duration as the original clip (~42s)
- (b) Don't trim the text they just gave me (use all of it)

**Fix**: When the user provides exact text, the text takes priority over duration comments. The text IS the instruction. If duration truly matters, the user will say "make it X seconds" explicitly.

---

## Pitfall 5: Multiple Competing ffmpeg Processes

**Problem**: Starting multiple ffmpeg jobs that all read the same source file causes:
- Corrupted output files (0 bytes, "Conversion failed")
- "Invalid NAL unit size" errors from reading partially-written files
- Silent failures with exit code 69

**Fix**: 
```bash
# ALWAYS kill existing ffmpeg before starting new batch
pkill -f "ffmpeg.*source.mp4" 2>/dev/null
sleep 1
# Then start new render
```

---

## Pitfall 6: Piping ffmpeg Output Through tail/grep

**Problem**: `ffmpeg ... 2>&1 | tail -3` causes ffmpeg to receive SIGPIPE when tail exits, truncating output and potentially corrupting the moov atom.

**Fix**: Let ffmpeg output go to a log file, then read the log:
```bash
ffmpeg ... > /tmp/render.log 2>&1
tail -5 /tmp/render.log
```

---

## Pitfall 7: Discord File Size Limits

**Problem**: Discord rejects files >25MB (standard) or >50MB (Nitro). Full-quality clips at crf 18 are typically 30-80MB.

**Fix**: Always create a Discord-specific version:
```bash
ffmpeg -i master.mp4 -c:v libx264 -crf 23 -preset fast \
  -vf "scale=540:960" -c:a aac -b:a 64k -movflags +faststart \
  discord_version.mp4
```
Target: 5-15MB per clip. 540x960 is sufficient for mobile preview.

---

## Pitfall 8: Re-encoding from Already-Encoded Files

**Problem**: Trying to compress an already-compressed file (e.g., re-encoding a v1 preview) while another ffmpeg process is reading the same source causes corruption.

**Fix**: Always re-render from the ORIGINAL source.mp4, never from intermediate files.

---

## Correct Workflow for User-Provided Transcript Text

When the user provides exact transcript text for clips:

1. **Parse the text** into first and last recognizable phrases
2. **Search the Descript transcript** for those phrases (case-insensitive, strip punctuation)
3. **Use the matched word timestamps** as clip boundaries
4. **Add 1-second handles** (subtract 1s from start, add 1s to end for duration)
5. **Render from original source** — never from intermediate files
6. **Verify** the output starts and ends with complete words

```python
def find_phrase_in_transcript(phrase, segments, start_after=0, end_before=9999):
    """Find exact word sequence in Descript segments. Returns (start_time, end_time)."""
    words = phrase.lower().split()
    filtered = [(s['startTime'], s['endTime'], s['body']) 
                for s in segments 
                if start_after <= s['startTime'] <= end_before
                and s['speaker'] not in ('INtro/Outro',)]
    for j in range(len(filtered) - len(words) + 1):
        if all(filtered[j+k][2].lower().strip(".,!?;:'\"") == words[k] 
               for k in range(len(words))):
            return filtered[j][0], filtered[j+len(words)-1][1]
    return None
```
