---
name: reel-templates
description: One-tap reel templates (like mobile editor template packs). Turns raw clips and photos, plus an optional script, into a finished 9:16 reel in one go - colour grade, beat-synced cuts, velocity ramps, zoom punches, shake, flash, glitch, light leaks, transitions, word-timed karaoke captions, hook title, AI voiceover, voice effects, music ducking, background removal, stickers/emoji, progress bar and cover image. Offers 3 matching templates (or a gallery) to pick from, or auto-picks by topic and script mood. Also cuts 16:9 cinematic/game trailers (see trailer/TRAILER.md). Trigger on "make a reel", "edit my video", "video edit", "reel edit", "make a short", "TikTok edit", "make a trailer", "generate a reel", "apply a template", "reel template", "edit this into a reel", /reel-templates.
---

# Reel templates

Files in this folder: `render.py` (renderer), `templates.json` (21 templates), `requirements.txt`.
Run everything as `python "<this folder>/render.py" ...`. `python render.py -h` lists every flag.

## Setup check (once per session)
- ffmpeg on PATH, or `pip install imageio-ffmpeg`.
- Optional extras: `pip install -r requirements.txt` (Whisper captions, background removal, neural voices, face reframe). Each feature falls back or reports clearly if its package is missing.

## Workflow

1. **Collect inputs**: clips and photos in order, a script (or write one from the topic: about one sentence per 2-3 s), a hook title, music, voiceover (a file, or `--tts` to generate one).
2. **Choose a template**:
   - Read the topic/script mood yourself, and run `--suggest "<script text>"` as a second opinion. Present the best 3 with AskUserQuestion: name, why it fits, what it does (grade, pace, captions, effects).
   - "You choose" / "auto": use the top pick (or `--auto`) and say which one and why in one line.
   - To see the options visually: `--gallery <scratchpad>/gallery.png clip1` (every template on one frame), or `--preview id1,id2,id3 -o <scratchpad>/previews ...` (short 540p clips). Show the image or give the absolute paths.
3. **Render**:
   `python render.py -t <id> -o <out.mp4> clips... --script s.txt --title "Hook" --music song.mp3 [--tts] [--cover] [--progress]`
   Default output: next to the first clip, named `<first-clip>-<template>.mp4`.
4. **Check**: extract 2-3 frames (ffmpeg `-ss T -frames:v 1`) and look at them before reporting. Report the path, template, duration and any fallbacks used.
5. **Offer tweaks**: another template, words per caption, speed, music volume, aspect ratio, effects.

## Feature to flag map
| Want | Flag / template field |
|---|---|
| Cuts on the beat, punches/flash/shake on beats | template `beat_sync` + `--music` |
| Captions timed to speech, karaoke highlight | `--captions auto` (default; Whisper), template `caption.highlight` |
| Captions from the script, evenly timed | `--captions script` |
| AI voiceover | `--tts` (offline Windows voice) or `--tts --tts-engine edge --tts-voice en-IN-NeerjaNeural` (online; sends the script to Microsoft, so ask first) |
| Voice effect | `--voice-fx robot/chipmunk/deep/echo/radio/megaphone` |
| Music under voice | automatic sidechain ducking, final loudness -14 LUFS |
| Background blur/replace (person cut-out) | `--bg blur` / `--bg "#101820"` / `--bg image.jpg` |
| Face-aware reframe to vertical | automatic (`--no-reframe` to centre) |
| Enhance / beauty smoothing | `--enhance`, `--beauty` |
| Stickers / emoji | `--sticker "file.png\|start\|end\|pos\|scale"`, `--emoji "🔥\|0.5\|3\|top-right\|0.2"` (pos: top-left, top-right, top, center, bottom, bottom-left, bottom-right) |
| Light-leak / film-burn video overlays | `--overlay leak.mp4` (screen blend) or a transparent `.png` |
| Aspect / length | `--aspect 9:16`, `4:5`, `1:1` or `16:9`; `--duration 15` |
| Progress bar, cover image | `--progress`, `--cover` |
| Photos | pass .jpg/.png as clips: Ken Burns push-in is automatic |

## Template fields (templates.json)
`grade` ffmpeg filter chain · `speed` · `ramp` (normal, then 3x, then slow-mo) · `smooth_slowmo` · `punch` (zoom every N s; on beats when beat-synced) · `beat_sync` · `max_clip` (seconds per clip) · `photo_len` · `kenburns` (push-in strength) · `shake` · `flash` · `glitch` (RGB split px) · `leak` (light-leak opacity) · `letterbox` · `vignette` · `grain` · `beauty` · `mute_clips` · `transition` (any ffmpeg xfade name) · `xfade_dur` · `caption` {font, size, color, highlight, outline, border, box, boxcolor, pos center/lower/upper, words, upper}. ASS colours are `&HAABBGGRR`.
Add a new template by copying one under a new id, and give it a good `mood` list so `--suggest` can find it.

## Not possible here (say so if asked)
Trending/licensed music library, live drag-and-drop editing, and generative AI effects (sky replacement, AI avatars, text-to-video).

## Trailers (16:9)
For a cinematic 16:9 trailer instead of a reel, follow `trailer/TRAILER.md` (structure, music sync
and ending rules, YouTube export, thumbnail). Helpers: `trailer/measure_marks.py` (real cut times),
`trailer/rms.py` (hits and dead air), `trailer/thumbnail.py`. `render.py --fps 60` for 60 fps output.
