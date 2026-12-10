# 16:9 game/film trailer workflow (learned from a 1:40 fan-trailer project)

Use this when the user wants a cinematic trailer (16:9, 60 fps), not a 9:16 reel.

## Structure
Cold open (dialogue, slow) -> hard cut to title on a music cut -> build ->
slam 1 (bosses / action) -> slam 2 (climax montage, ~1 s shots) ->
music peaks, everything stops (stinger) -> title card on the final hit, hold >= 3 s
-> optional "button" (one last beat, e.g. a sword slash) -> black.

## Rules that fixed real complaints
- **Music first.** Pick the track with the user before cutting. Reject stock beds if they dislike them.
- **Anchor music to measured cuts, never planned ones.** Segment encodes drift (short sources,
  rounding). Quantize shot lengths to whole frames (`round(d*fps)/fps`), pad short sources with
  `tpad=stop_mode=clone` instead of re-cutting earlier (re-cutting brought the HUD back), then
  measure real cut times (`measure_marks.py`) and place music hits on those.
- **Find impacts at 20 ms resolution** (RMS per window), not with onset detectors or beat grids;
  a real hit can sit 0.4 s off the grid.
- **Never jump to a different passage of the track at the ending.** Let the climax passage keep
  playing past the last cut and equal-power crossfade (~0.5 s, `acrossfade c1=qsin:c2=qsin`) into
  the final-hit passage, with the hit placed on a beat of the running passage (same BPM, phase
  matched). A hard jump reads as "different music".
- **Do not leave long silence.** Dialogue ducking windows in the bed can leave 3 s of dead air when
  shots are removed; re-measure RMS after every cut change. A deliberate stinger pause is <= 0.6 s.
- **Ending picture:** slow the last climax shot (`setpts=2.2*PTS`) and fade to black during the
  music build; snap the title in (0.12 s) on the hit. Avoid unrelated shots after the climax.
- **Render the music bed separately** (bed.wav) then mix; long video decodes + many adelayed
  streams in one graph produced silent music.
- **Dialogue audible:** speech windows -> duck music ~-15 dB, voices `highpass=110,acompressor,volume=1.6`,
  final `loudnorm=I=-14`.
- **No repeated shots**, keep HUD out (crop overlays, delogo capture pop-ups), keep story order.
- **Effects stay subtle:** few slash arcs, short and mostly transparent; flash only on slams.
- **Titles:** full game name, not "fan-made", on the big title; put the fan/tribute credit small
  (opening lower third or thumbnail corner). Never use the publisher's logo glyphs, platform badges
  or the word "Official" on fan work.

## Delivery
- YouTube: `libx264 -profile:v high -pix_fmt yuv420p -r 60 -crf 16 -g 30 -bf 2`, AAC 384k 48 kHz,
  `-movflags +faststart`. Warn that official soundtrack music will likely get a Content ID claim.
- Title/description: credit composer and developer, chapters from measured cut times (first at 0:00,
  >= 3 chapters, each >= 10 s).
- Thumbnail (`thumbnail.py`): sharp still frame (check for motion blur at 100 % crop), 1920x1080,
  cool/warm colour split, large spaced serif title with bigger initials, bold boxed label
  ("FAN TRAILER"), one diagonal slash accent. Lay text out with Pillow and measured widths;
  ffmpeg drawtext with hand positions overlapped words.

## Process
- Keep work on the drive the user chooses (here D:, never a full C:).
- Verify every render: duration, RMS around each cut, a frame grab of every title; say what was
  not checked (e.g. "not listened").
