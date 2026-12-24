# Review page with timestamped comments (short-form delivery)

A static HTML page on `review.example.com` for one review cut: HTML5 `<video>` player + the
canonical timestamped-comment widget. Reviewer plays, pauses where they want a note, clicks
**Add comment at m:ss** (anchors to the playhead), types, saves; **Copy JSON** at the bottom gives
the `video-review-comments` v1 payload that is pasted back in chat.

A working public-safe example (synthetic media, placeholder copy) lives in
`review-pages/index.html` beside this skill; copy its structure for a new review cut.

## Page contract

- Host at `/srv/review/clips/<slug>/index.html` so the **directory URL**
  `https://review.example.com/clips/<slug>/` serves the page (a static file server, with directory
  index enabled). The review mp4, `poster.jpg` and optional `preview.gif` sit in the same folder and
  are referenced by relative `src` so the page is portable beside the media.
- One `<section class="lesson row" data-lesson="example-1" data-title="…" data-video="<review filename>"`
  `data-dur="0:47.67" data-key="<slug>-comments-v1">` per short. `data-key` is the localStorage
  key — a new short gets a new key; never change a key once comments exist in a reviewer's browser.
- JS wires every `section.lesson`: `.add` button (its label is `Add comment at mm:ss` and updates on
  `timeupdate` / `seeked` / `loadedmetadata`), `.composer` (`.ctime`, `textarea`, `.save`, `.cancel`),
  `.clist`, `.empty`, `.count`. Comment objects are `{id, t, body}` (`t` = seconds, 2 decimals) stored
  as JSON in localStorage under `data-key`. Chips seek to `t`; Edit / Delete (2-step armed) work in
  place; Ctrl+Enter saves.
- `#payload` block is the ingest shape:
  `{type:"video-review-comments", version:1, lessons:[{lesson, title, video_file, duration, page_url,
  comments:[{n, timestamp:"m:ss", seconds, text}]}]}`, chronological per lesson; the Copy JSON
  button copies `JSON.stringify(payload, null, 2)`.
- Set `const PAGE` to the page's own URL. Write `poster.jpg` from a frame with the title visible
  (`ffmpeg -ss 1.0 -i <review.mp4> -frames:v 1 -q:v 3 poster.jpg`) and set `poster="poster.jpg"`.

## Publish

Build a manifest beside the page, then push the page and poster into the media folder:

```python
sha = hashlib.sha256(open(idx,'rb').read()).hexdigest()
man = {"files": [{"local": idx, "remote": "index.html"},
                {"local": poster, "remote": "poster.jpg"}],
       "index": idx, "index_sha256": sha}
```

Upload the manifest to the review host for `clips/<slug>/` — the review mp4 is already in that
subdir from the earlier upload, and adding `index.html` turns the directory URL from a file
listing into the page.

Verify: `curl -s https://review.example.com/clips/<slug>/` returns 200 `text/html`, its byte
count matches the local `index.html`, and a string unique to this page (the short's title) is in it.

## Verify the widget in a browser (not by reading the HTML)

Load the page; assert `document.querySelector('video')` has the expected relative
`src` + `poster`; click `.add` → `.composer` is shown and `.ctime` reads the timecode; set the
textarea; click `.save` → `.clist .citem` count grows, `localStorage[key]` holds `[{id,t,body}]`, and
`#payload` names the right `lesson` / `video_file` with the comment inside. Then clear the test row:
`localStorage.removeItem(key)` so the reviewer starts with zero comments.

**A `readyState 0` / `duration null` video in a headless browser is the harness, not the file.**
That Chromium build has no H.264 decoder — it reports the same for a public sample mp4 — while a
range fetch still returns 206 `video/mp4`. Prove the file with `ffprobe` and prove playback in the
desktop preview pane.

## Verify playback in the desktop preview pane

1. Open the page URL in the desktop app's preview pane.
2. Read the pane's element list — it lists the page's buttons/links (e.g. `Add comment at 0:00`).
3. Click the `video` element to start playback; wait a few seconds, then re-read the element list —
   the `.add` label changed to `Add comment at 0:XX`: the clock advanced, so the mp4 is playing
   inside the app's browser.
4. Pause with Space on the `video` element. Wait 2 s and re-read elements: unchanged label = paused.

## Why the page is the delivery route

Some desktop chat clients have no native video send — a `MEDIA:` video line is stripped from the
delivered message even though the file passes `verify.py` and the hosted URL serves 200/206. The
review page opened in the preview pane plays for a reviewer; the hosted URL in the first line of
the reply covers the browser case, and an animated GIF (fps 8, ~270 px wide, `palettegen` ~40
colours) is the last-resort in-chat preview.
