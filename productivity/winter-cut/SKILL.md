---
name: winter-cut
description: Trims a video down to only the screen time of one person (default Winter from aespa) — keeps every shot she's in, drops everyone else — frame-accurately, stream-copying wherever possible and re-encoding only the few frames at cut edges. Use when the user gives a video (often Instagram/magazine reels like ellekorea_*.mp4 or marieclairekorea_*.mp4) and asks to cut it to just Winter / just her / remove the other people / keep only her parts. Works for any person the user names. Can also open a bundled visual editor (pre-filled with Claude's marks) when the user wants to check or adjust the cut by eye.
---

# Cut a video to one person's screen time

Default subject: **Winter (aespa)** unless the user names someone else. The user's priorities, in order:

1. **Never lose any of her.** Not one frame, not a quick 3-frame flash, not the end of a word she's saying. Cutting her early is the worst failure.
2. **Never show anyone else** (another member, a man, other guests).
3. **Re-encode as little as possible.** Copy untouched footage; re-encoding a few frames at the edges is fine.

Scripts in `${CLAUDE_SKILL_DIR}/scripts/` (Python 3 + PIL + ffmpeg). Always run with `python3 -I`. If `${CLAUDE_SKILL_DIR}` isn't expanded, use the absolute path of the folder this SKILL.md is in.
- `vcut.py`: probe / frames / cut / audio (the engine)
- `editor.py`: the winter-cut web editor, a local server on 127.0.0.1
- `seed_project.py`: saves marks into the editor so they show up when the video is opened there

Work dir: a fresh folder in the scratchpad. Frame numbers are 0-based, presentation order.

## Mode
Pick from what the user said; default **auto**.
- **auto**: steps 1–7 below. Claude finds her, cuts, verifies, and also saves the marks to the editor (step 7) so the user can review them there later.
- **ui** (they say "ui", "editor", "let me check", "I'll adjust it", etc.): do steps 1–4 to find the segments, but don't cut. Save them with `seed_project.py` (no `--exported`), then open the editor (see "Opening the editor"). The user checks the edges, adjusts, and exports from there; the editor runs the same cut and verification. Report the segments you marked and anything you were unsure about, so they know where to look.
- **ui, no marks** ("just open the editor"): open the editor on the video or folder without analysing anything.

## Steps

### 1. Probe
```bash
python3 -I "${CLAUDE_SKILL_DIR}/scripts/vcut.py" probe "IN.mp4" "$WORK"
```
Prints `probe.json`: fps, frame count, keyframes, `scene_cut_frames` (first frame of each new shot), `short_shots`, and contact sheets `sheet_NN.png` (one tile every ~0.5 s, each labelled `f<frame> <time>s`). **Read every sheet.** Videos are often 60 s+, so there are several.

### 2. Rough segments
From the sheets, list every shot where she's on screen. Use `scene_cut_frames` to map each shot to frames: a shot runs from one scene cut to the frame before the next one. Look for her in the background and in group shots too. If another person shares the frame with her, ask the user whether to keep those shots, unless they've already said.

### 3. Frame-by-frame at every edge (mandatory)
Never trust the sheet or scene detection for an exact boundary. For **every** segment, tile about 12 frames on each side of its start **and** its end:
```bash
python3 -I "${CLAUDE_SKILL_DIR}/scripts/vcut.py" frames "IN.mp4" "$WORK" "230-260,955-980,1040-1065" --name edges.png --cols 12
```
Read the image. A segment's first frame is the first frame she's visible. Its last frame is the last frame she's visible, before the other person appears. Watch for crossfades, where both people are partly visible: frames where she's still visible belong to her, but tell the user if the blend shows the other person clearly.

Also tile **every range in `short_shots`** (and any gap between sheet samples where a shot changed) to catch brief flashes of her that a 0.5 s sheet skips. When in doubt, look closer. The cost of an extra tile is tiny.

### 4. Speech at the cuts
For each segment end (and start), check whether she's **talking** right at the cut: subtitles on screen, mouth moving, or loud then a dip in:
```bash
python3 -I "${CLAUDE_SKILL_DIR}/scripts/vcut.py" audio "IN.mp4" <t-0.5> <t+0.6>
```
The `cut` command handles this automatically. When her speech runs past her last frame (or starts just before her first), it holds her edge frame on screen while her audio finishes, up to 0.4 s, stopping at the pause before the next speaker. It never holds for continuous music. Override per segment with `START-END@lead/tail` in seconds, e.g. `0-246@0/0.3`. Use `@0/0` if a hold would let the next person's voice in, or `--no-hold` for the whole video.

**When there's music under the speech, auto-detection stays off.** It can't separate her voice from the music, so you decide. If she's mid-sentence at her last frame (subtitle still showing, mouth open) and the bars dip shortly after the cut, set the tail by hand to end at that dip, e.g. `0-187@0/0.13`. If there's no dip within 0.4 s, her voice runs straight into the next speaker's: don't hold, and say so in the report. Same logic for lead-ins.

### 5. Cut
```bash
python3 -I "${CLAUDE_SKILL_DIR}/scripts/vcut.py" cut "IN.mp4" "OUT.mp4" "0-246,968-1052"
```
Output name: `<prefix>_winter_only.mp4` next to the original, where `<prefix>` is the leading letters of the file name (e.g. `marieclairekorea_1796…mp4` → `marieclairekorea_winter_only.mp4`). If that name exists, use `<prefix>_winter_only_2.mp4`, then `_3`, and so on (the same names the editor picks). Never overwrite the original. Pass `--force` only when the user asked you to replace that output.

What it does: re-encodes only what can't be copied. At a segment's start, the frames before its first keyframe are re-encoded, because they depend on a keyframe that's cut away. From that keyframe on, everything is stream-copied bit-exact up to the last frame that decodes cleanly without later frames, which is usually her last frame or 1–3 frames before it. Only those few frames get re-encoded (x264, CRF 12, separate SPS/PPS ids so both coexist). Every piece gets the same decode delay so joins have clean timestamps. It also adds any held frames and re-encodes the audio once as AAC with exact trims so sync can't drift across joins. Copied pieces are hash-checked against the source and re-encoded if they don't match. Segments that touch (`0-100,101-200`) are joined into one run before planning, so splitting a run costs nothing.

### 6. Verify (all of these, every time)
- The JSON report must say `"ok": true`. That means frame count matches, no decode errors in software or VideoToolbox, per-frame SSIM vs source > 0.97 (normally > 0.99), and A/V durations within 60 ms. If not ok, fix it; don't deliver.
- Decode through Apple's stack (what QuickTime and Photos use) and tile the output around each join and at the end:
  ```bash
  avconvert --source OUT.mp4 --output "$WORK/av.mov" --preset PresetAppleProRes422LPCM
  ffprobe -v error -select_streams v -count_frames -show_entries stream=nb_read_frames -of csv=p=0 "$WORK/av.mov"
  python3 -I "${CLAUDE_SKILL_DIR}/scripts/vcut.py" frames "$WORK/av.mov" "$WORK" "<j-8>-<j+8>,..." --name out_edges.png --cols 17
  ```
  `join_frames_in_output` in the report gives each `j`. Read the image: every frame must be her.

### 7. Save the marks to the editor
```bash
python3 -I "${CLAUDE_SKILL_DIR}/scripts/seed_project.py" "IN.mp4" "0-246,968-1052@0/0.13" --exported "OUT.mp4"
```
Same segment string you passed to `cut`. This lets the user open the video in the editor later, see your marks, and see it as ✓ exported in the folder menu. If it prints `"ok": false` because the video already has different marks (the user marked it in the editor before), leave theirs alone and mention it. Only pass `--force` if the user asked to replace them.

### 8. Report
Keep it short: output path, which parts of the original were kept (times), any held frames for speech and why, how many frames were re-encoded vs copied, and what was verified. Mention anything you weren't sure about, such as a crossfade or a shot where someone else is in frame with her.

## Opening the editor
```bash
python3 -I "${CLAUDE_SKILL_DIR}/scripts/editor.py" "IN.mp4" --no-browser    # or a folder: opens its first unexported video
```
It's a server that keeps running, so start it in the background (not with `&`/`nohup` if your shell tool has its own background mode) and read the `winter-cut running at http://127.0.0.1:<port>/` line from its output. Open that URL in the browser the user prefers (their instructions may name one, e.g. terminal-browser in supported terminals; otherwise `open <url>`). Tell the user the main keys: `I`/`O` start/end a section, `[`/`]` set the edge on this frame, `P` previews the cut, `⌘↩` exports, `?` lists everything. Leave the server running; they quit it when done.

## Notes
- Non-H.264 sources (e.g. HEVC) get fully re-encoded with x264 CRF 12. Say so.
- The script assumes a single video stream. For VFR sources the frame index still works, because it uses real packet timestamps.
- If `avconvert` is missing (non-macOS), skip that check and say so.
- `scripts/winter_cut/` is a copy of the winter-cut app (`~/Documents/code/winter-cut`), which is the source of truth. Don't edit the copy; change the app and run `./sync-from-app.sh` in this skill's folder. `SYNCED_FROM` records the commit.
