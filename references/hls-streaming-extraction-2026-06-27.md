# HLS Streaming Extraction from Descript Share Pages

**Created:** 2026-06-27  
**Context:** Example Guest episode — source video was ~3GB on cloud storage, the host had only ~2.6GB free. Could not download full MP4. Used HLS streaming to extract only needed segments.

## The Problem

Descript publish → download URL gives a signed GCS URL for the full MP4. Downloading a 3GB file requires:
- 3GB+ free disk space for the download
- Additional space for rendered clips (~550MB horizontal + ~80MB vertical)
- ~5-8 minutes download time

On a VPS with 5GB total and frequent disk-pressure issues, this fails for large episodes.

## The Solution

Extract the HLS manifest from the Descript share page and use concat demuxer with only the needed segments.

### Step 1: Download the Share Page

```bash
share_url="https://share.descript.com/view/<slug>"
curl -sL "$share_url" > share_page.html
```

### Step 2: Find the HLS Playlist URL

The share page HTML embeds a JSON blob containing the manifest URL. Extract it:

```bash
# Find the HLS master playlist URL
# It's typically a CloudFront or GCS URL ending in .m3u8
hls_url=$(grep -oP 'https?://[^"'"'"'\s]+\.m3u8[^"'"'"'\s]*' share_page.html | head -1)
echo "HLS URL: $hls_url"
```

The URL pattern is typically:
- `https://<hash>.cloudfront.net/<uuid>/<quality>.m3u8`

### Step 3: Resolve the Media Playlist

The master playlist lists variant qualities. Download it and parse:

```bash
# Download master playlist
curl -sL "$hls_url" -o master.m3u8

# Find the highest quality variant (last non-stream-info line before a URI)
# The first URI in the master is usually the highest quality
media_uri=$(grep -v '^#' master.m3u8 | head -1)
media_url=$(dirname "$hls_url")/$media_uri

# Download media playlist (contains segment list with #EXTINF durations)
curl -sL "$media_url" -o media.m3u8
```

### Step 4: Map Clip Times to Segment Indices

Parse the media playlist to find which segments cover each clip's time range:

```python
import re
import math

def parse_segments(m3u8_content):
    """Parse HLS media playlist, return list of (duration, uri)"""
    segments = []
    current_dur = None
    for line in m3u8_content.split('\n'):
        m = re.match(r'#EXTINF:([\d.]+),', line)
        if m:
            current_dur = float(m.group(1))
        elif current_dur and not line.startswith('#'):
            segments.append((current_dur, line.strip()))
            current_dur = None
    return segments

def clip_segment_range(segments, start_time, end_time):
    """Return segment indices covering [start_time, end_time] with 2s padding"""
    cumulative = 0
    start_idx = end_idx = None
    # Find start segment (2s before start for safety)
    target_start = max(0, start_time - 2)
    # Find end segment (2s after end for safety)
    target_end = end_time + 2

    for i, (dur, uri) in enumerate(segments):
        segment_end = cumulative + dur
        if start_idx is None and cumulative <= target_start < segment_end:
            start_idx = i - 1 if i > 0 else 0  # include prev segment for safety
        if end_idx is None and cumulative <= target_end < segment_end:
            end_idx = i + 1  # include next segment
        cumulative += dur

    start_idx = max(0, start_idx or 0)
    end_idx = end_idx or len(segments)
    return list(range(start_idx, end_idx))

def generate_concat_file(segments, indices, base_url, output_path):
    """Generate FFmpeg concat demuxer file"""
    lines = ['ffconcat version 1.0']
    for i in indices:
        dur, uri = segments[i]
        full_url = base_url + uri
        lines.append(f"duration {dur}")
        lines.append(f"file '{full_url}'")
    with open(output_path, 'w') as f:
        f.write('\n'.join(lines))
```

### Step 5: Extract and Trim Each Clip

```bash
# First pass: concat the segments (wider than needed for safety)
ffmpeg -y -f concat -safe 0 -i concat_clip1.txt \
  -c:v libx264 -preset fast -crf 18 \
  -c:a aac -b:a 128k \
  rough_clip1.mp4 > /tmp/hls_render_clip1.log 2>&1

# Second pass: trim to exact word-boundary timestamps
ffmpeg -y -ss <exact_start> -i rough_clip1.mp4 \
  -t <exact_duration> -c copy \
  final_clip1.mp4 > /tmp/trim_clip1.log 2>&1
```

## Pitfalls

### HLS URL Expiry
The share page HLS URLs also expire (~24h). Extract all manifest data immediately after publishing. Save the master playlist, media playlist, and segment URLs to files before starting clip detection work.

### Segment Boundary Alignment
HLS segments typically don't align with word boundaries. The two-pass approach (concat wider → trim exact) handles this. Always include 2+ seconds of padding on each side to avoid clicking/popping at segment boundaries.

### Base URL Resolution
Segment URIs in the media playlist are often relative paths. Resolve them against the media playlist's base URL:

```bash
media_uri=$(grep -v '^#' master.m3u8 | head -1)
base_url=$(dirname "$media_url")/
```

If the segment URI starts with `/`, it's an absolute path on the same domain — use the domain root.

### CloudFront Rate Limiting
If you request too many segments quickly, CloudFront may throttle you. Space segment downloads 50-100ms apart. Better yet, use concat demuxer which lets FFmpeg manage the download pacing.

### No HLS in Raw Download URL
The `download_url` from Descript publish returns a direct MP4, not HLS. Only the **share page** (share.descript.com/view/<slug>) contains the HLS manifest. If you publish and get a share URL, use that — don't try to get HLS from the direct download endpoint.

## When to Use HLS vs Full Download

| Condition | Use Full Download | Use HLS Streaming |
|-----------|:-----------------:|:-----------------:|
| Source &lt; 500MB | ✅ | ❌ (slower for small files) |
| Source &gt; 1GB | ❌ (disk pressure) | ✅ |
| Many clips (8+) | ⚠️ (download once, render all) | ⚠️ (must fetch segments per clip) |
| Limited bandwidth | ❌ | ✅ |
| Need full source for editing | ✅ | ❌ |
| Clip count &lt; 10 | ⚠️ debatable | ✅