<p align="center"><img src="assets/banner.png" alt="Reel Maker: raw clips in, finished reel out. Six phones showing Food Close-up, Karaoke Talk, Cinematic, Epic Trailer, Luxury Gold and Retro Film templates above an editing timeline" width="100%"></p>

# Reel Maker: AI video editor skill for Claude Code

Edit reels, shorts and trailers by asking Claude. A [Claude Code](https://claude.com/claude-code) skill that turns raw clips and photos into a finished Instagram/TikTok reel with one template, the way mobile editor template packs work. Ask Claude to "make a reel from these clips" and it suggests three templates that fit your topic. Pick one, or let it choose, and it renders the reel.

Everything runs locally with ffmpeg. There's no watermark, no account, and no export limits.

Works for Instagram Reels, TikTok, YouTube Shorts and 16:9 YouTube trailers: auto captions, beat-synced cuts, transitions, color grading, voiceover and music ducking.

**Quick install:**
```bash
git clone https://github.com/faisaln-source/reel-maker ~/.claude/skills/reel-templates
pip install -r ~/.claude/skills/reel-templates/requirements.txt
```
Then ask Claude: *"make a reel from the clips in this folder"*.

## What a template applies

| | |
|---|---|
| **Look** | Colour grade, grain, vignette, letterbox, light leaks, beauty smoothing |
| **Pace** | Cuts snapped to the music's beats, velocity ramps (normal → 3x → slow-mo), clip length per template |
| **Motion** | Zoom punches, camera shake, white flash, RGB glitch, Ken Burns push-in on photos, 50+ transitions |
| **Captions** | Word-timed from speech (Whisper), karaoke word highlight, hook title for the first 2 s |
| **Audio** | AI voiceover from your script, voice effects, music ducked under the voice, loudness set to -14 LUFS |
| **Extras** | Person cut-out with blurred, colour or image background, face-aware vertical crop, stickers and emoji, video overlays, progress bar, cover image, 9:16, 4:5, 1:1 or 16:9 output |

## Templates

| ID | Best for |
|---|---|
| `punchy-hype` | Offers, launches, gym |
| `clean-minimal` | Tutorials, demos, business tips |
| `warm-vlog` | Food, restaurants, day-in-my-life |
| `cinematic-teal` | Story, travel, real estate |
| `retro-film` | Throwbacks, aesthetic edits |
| `moody-bw` | Quotes, reflective voiceovers |
| `bright-pop` | Comedy, unboxing, beauty |
| `night-glow` | Night city, events, music |
| `slow-dreamy` | Weddings, nature, wellness |
| `news-bold` | Facts, reviews, top-N lists |
| `velocity-edit` | Cars, sports, dance cut to music |
| `glitch-pulse` | Tech, gaming, reveals |
| `beat-flash` | Photo dumps, recaps |
| `karaoke-talk` | Talking-head advice and stories |
| `podcast-clip` | Podcast and interview cut-downs |
| `food-closeup` | Dish reveals, menu items |
| `travel-montage` | Trips, hotels, city tours |
| `luxury-gold` | Jewellery, premium products, fine dining |
| `photo-memories` | Birthdays, anniversaries, slideshows |
| `hook-shake` | Hot takes, shocking facts |

Each template is a block of settings in [`templates.json`](templates.json). To make your own, copy one under a new ID. [`SKILL.md`](SKILL.md) lists every field.

## Install

```bash
git clone https://github.com/faisaln-source/reel-maker ~/.claude/skills/reel-templates
pip install -r ~/.claude/skills/reel-templates/requirements.txt
```

It needs Python 3.10+ and ffmpeg. If ffmpeg isn't on your PATH, the `imageio-ffmpeg` package in the requirements supplies it. The other packages are optional. Without them, captions fall back to even timing, and background removal and face tracking are skipped.

## Use it

In Claude Code:

> Make a reel from `clip1.mp4 clip2.mp4 dish.jpg` for my restaurant's weekend biryani offer, with `song.mp3`.

Claude writes a short script, suggests three templates, renders the one you pick, and checks the frames before handing you the file.

Or run the renderer directly:

```bash
python render.py --list                                  # all templates
python render.py --suggest "fresh biryani every day"     # top 3 for a topic
python render.py --gallery gallery.png clip1.mp4         # every template on one frame
python render.py -t food-closeup -o reel.mp4 clip1.mp4 dish.jpg \
    --script script.txt --title "Weekend special" --music song.mp3 --tts --cover
```

Run `python render.py -h` for every flag.

## Limits

- No library of licensed or trending music. You bring your own.
- No live timeline editor. You compare templates with `--preview` clips or the `--gallery` image instead.
- No generative AI effects (sky replacement, avatars, text-to-video).
- The default voiceover uses the offline Windows voice. `--tts-engine edge` gives more natural voices but sends your script to Microsoft's service.

## Credits

The banner and its images were made for this project.

## Trailers (16:9)
Besides 9:16 reels, the skill now covers cinematic 16:9 trailers: see `trailer/TRAILER.md` for the
structure, music-sync and ending rules, YouTube export settings and a thumbnail generator.
`render.py` gained `--fps`, `--voice-at`, `--clip-vol` and `--music-vol`, and an `epic-trailer` template.

## License

MIT. See [LICENSE](LICENSE).
