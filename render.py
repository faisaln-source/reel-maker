"""Reel maker: one-tap templates for 9:16 reels (and 4:5, 1:1, 16:9).

Quick reference (all flags optional except clips):
  python render.py --list
  python render.py --suggest "script or topic text"            # top 3 templates as JSON
  python render.py --gallery out.png clip.mp4                  # one frame per template, labelled grid
  python render.py --preview id1,id2 -o previews/ clips...     # 540p short samples
  python render.py -t <id>|--auto -o reel.mp4 clips... \
      [--script s.txt] [--title "Hook text"] [--music song.mp3] \
      [--voice vo.wav | --tts [--tts-engine sapi|edge] [--tts-voice NAME]] [--voice-fx robot|chipmunk|deep|echo|radio|megaphone] \
      [--captions auto|script|none] [--bg blur|#112233|bg.jpg] [--enhance] [--beauty] \
      [--aspect 9:16|4:5|1:1|16:9] [--overlay leak.mp4] [--sticker "file.png|1|3|top-right|0.25"] \
      [--emoji "🔥|0.5|2|top-left|0.2"] [--progress] [--cover] [--mute-clips]
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATES = json.load(open(os.path.join(HERE, "templates.json"), encoding="utf-8"))["templates"]
IMG_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
ASPECTS = {"9:16": (1080, 1920), "4:5": (1080, 1350), "1:1": (1080, 1080), "16:9": (1920, 1080)}
SEG_MODEL_URL = "https://storage.googleapis.com/mediapipe-models/image_segmenter/selfie_segmenter/float16/latest/selfie_segmenter.tflite"
VOICE_FX = {
    "robot": "afftfilt=real='hypot(re,im)*sin(0)':imag='hypot(re,im)*cos(0)':win_size=512:overlap=0.75",
    "chipmunk": "asetrate=48000*1.35,aresample=48000,atempo=0.7407",
    "deep": "asetrate=48000*0.8,aresample=48000,atempo=1.25",
    "echo": "aecho=0.8:0.7:70:0.35",
    "radio": "highpass=f=300,lowpass=f=3200,acompressor=threshold=0.1:ratio=6",
    "megaphone": "highpass=f=500,lowpass=f=2500,volume=2.5,alimiter=limit=0.9",
}
POS = {  # overlay x:y for stickers, m = margin
    "top-left": "{m}:{m}", "top-right": "W-w-{m}:{m}", "bottom-left": "{m}:H-h-{m}*3",
    "bottom-right": "W-w-{m}:H-h-{m}*3", "center": "(W-w)/2:(H-h)/2", "top": "(W-w)/2:{m}*3", "bottom": "(W-w)/2:H-h-{m}*4",
}
FPS = 30
ENC = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p"]
FF = None
# Work folder for temp files and downloaded models (keeps big files off a full C: drive).
WORK = os.environ.get("REEL_WORK") or ("D:/reel-work" if os.path.isdir("D:/") else os.path.join(HERE, "work"))
os.makedirs(os.path.join(WORK, "tmp"), exist_ok=True)


# ---------- ffmpeg helpers ----------
def ffmpeg_bin():
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        sys.exit("ffmpeg not found. Run: winget install Gyan.FFmpeg  (or: pip install imageio-ffmpeg)")


def run(args, cwd=None):
    r = subprocess.run([FF, "-hide_banner", "-y", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        sys.exit("ffmpeg failed:\n" + r.stderr[-3000:])


def probe(path):
    if os.path.splitext(path)[1].lower() in IMG_EXT:
        return 0.0, False
    err = subprocess.run([FF, "-hide_banner", "-i", path], capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", err)
    return (int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3]) if m else 0.0), "Audio:" in err


def events(times, d):
    """ffmpeg expression that is 1 for d seconds after each time."""
    return "+".join(f"between(t,{x:.3f},{x + d:.3f})" for x in times[:300]) or "0"


# ---------- analysis ----------
def detect_beats(path, limit=600):
    import numpy as np
    sr, hop, n = 22050, 512, 1024
    raw = subprocess.run([FF, "-v", "error", "-i", path, "-t", str(limit), "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"], capture_output=True).stdout
    y = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    frames = (len(y) - n) // hop
    if frames < 50:
        return []
    idx = np.arange(n)[None, :] + hop * np.arange(frames)[:, None]
    spec = np.log1p(10 * np.abs(np.fft.rfft(y[idx] * np.hanning(n), axis=1)))
    flux = np.maximum(0, np.diff(spec, axis=0)).sum(1)
    flux = (flux - flux.mean()) / (flux.std() + 1e-9)
    fps = sr / hop
    ac = np.correlate(flux, flux, "full")[len(flux) - 1:]
    lo, hi = int(fps * 60 / 180), int(fps * 60 / 70)
    period = lo + int(np.argmax(ac[lo:hi]))
    phase = int(np.argmax([flux[p::period].sum() for p in range(period)]))
    beats, i = [], phase
    while i < len(flux):
        a, b = max(0, i - 3), min(len(flux), i + 4)
        beats.append((a + int(np.argmax(flux[a:b])) + 1) * hop / sr)
        i += period
    return beats


def face_center(path):
    """Median horizontal face position (0..1) for smart reframing; 0.5 if no face."""
    try:
        import cv2, numpy as np
    except ImportError:
        return 0.5
    cas = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    cap = cv2.VideoCapture(path)
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 1
    xs = []
    for k in range(8):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(n * (k + 0.5) / 8))
        ok, f = cap.read()
        if not ok:
            continue
        g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
        s = 480 / max(g.shape)
        g = cv2.resize(g, None, fx=s, fy=s)
        faces = cas.detectMultiScale(g, 1.1, 5, minSize=(24, 24))
        if len(faces):
            x, _, w, _ = max(faces, key=lambda r: r[2] * r[3])
            xs.append((x + w / 2) / g.shape[1])
    cap.release()
    return float(np.median(xs)) if xs else 0.5


def transcribe(audio, model):
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        print("faster-whisper not installed; captions fall back to even timing")
        return []
    import numpy as np
    raw = subprocess.run([FF, "-v", "error", "-i", audio, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True).stdout
    pcm = np.frombuffer(raw, np.int16).astype(np.float32) / 32768  # decode ourselves: avoids PyAV version clashes
    m = WhisperModel(model, device="cpu", compute_type="int8", download_root=os.path.join(WORK, "models", "whisper"))
    segs, _ = m.transcribe(pcm, word_timestamps=True, vad_filter=True)
    return [(w.word.strip(), w.start, w.end) for s in segs for w in (s.words or []) if w.word.strip()]


def suggest(text, k=3):
    words = {w for w in re.findall(r"[a-z]+", text.lower()) if len(w) > 2}

    def score(t):
        return sum(1 for m in t["mood"] if any(w.startswith(p) or (len(w) > 3 and p.startswith(w)) for p in m.split("-") for w in words))
    ranked = sorted(TEMPLATES.items(), key=lambda kv: -score(kv[1]))
    return [{"id": i, "name": t["name"], "score": score(t), "best_for": t["best_for"]} for i, t in ranked[:k]]


# ---------- generators ----------
def tts(text, out, engine, voice, tmp):
    if engine == "edge":  # online Microsoft neural voices (sends the script text to Microsoft)
        import asyncio, edge_tts
        asyncio.run(edge_tts.Communicate(text, voice or "en-US-AndrewNeural").save(out))
        return
    txt = os.path.join(tmp, "tts.txt")
    open(txt, "w", encoding="utf-8").write(text)
    q = lambda s: s.replace("'", "''")
    sel = f"$s.SelectVoice('{q(voice)}');" if voice else ""
    ps = (f"Add-Type -AssemblyName System.Speech; $s=New-Object System.Speech.Synthesis.SpeechSynthesizer; {sel}"
          f"$s.SetOutputToWaveFile('{q(out)}'); $s.Speak([IO.File]::ReadAllText('{q(txt)}')); $s.Dispose()")
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True)


def emoji_png(ch, out, px=256):
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.truetype("seguiemj.ttf", 109)
    im = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((80, 80), ch, font=font, embedded_color=True, anchor="mm")
    im.crop(im.getbbox() or (0, 0, 160, 160)).resize((px, px)).save(out)


def remove_bg(src, dst, mode, is_img):
    """Person segmentation (MediaPipe) then blur / colour / image background."""
    import cv2, numpy as np, mediapipe as mp
    from mediapipe.tasks.python import vision, BaseOptions
    model = os.path.join(HERE, "models", "selfie_segmenter.tflite")
    if not os.path.exists(model):
        os.makedirs(os.path.dirname(model), exist_ok=True)
        urllib.request.urlretrieve(SEG_MODEL_URL, model)
    seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
        base_options=BaseOptions(model_asset_path=model), running_mode=vision.RunningMode.VIDEO, output_confidence_masks=True))
    cap = cv2.VideoCapture(src)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    ok, f = cap.read()
    s = min(1.0, 1920 / max(f.shape[:2]))
    w, h = int(f.shape[1] * s) // 2 * 2, int(f.shape[0] * s) // 2 * 2
    bg_img = cv2.resize(cv2.imread(mode), (w, h)) if os.path.isfile(mode) else None
    if mode.startswith("#"):
        c = mode.lstrip("#")
        bg_col = (int(c[4:6], 16), int(c[2:4], 16), int(c[0:2], 16))

    def comp(frame, i):
        frame = cv2.resize(frame, (w, h))
        r = seg.segment_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)), int(i * 1000 / fps))
        m = cv2.GaussianBlur(r.confidence_masks[-1].numpy_view(), (0, 0), 2)[..., None]
        if bg_img is not None:
            bg = bg_img
        elif mode.startswith("#"):
            bg = np.full_like(frame, bg_col)
        else:
            bg = cv2.GaussianBlur(frame, (0, 0), 25)
        return (frame * m + bg * (1 - m)).astype(np.uint8)

    if is_img:
        cv2.imwrite(dst, comp(f, 0))
        return
    p = subprocess.Popen([FF, "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
                          "-i", src, "-map", "0:v", "-map", "1:a?", *ENC, "-c:a", "aac", "-shortest", dst], stdin=subprocess.PIPE)
    i = 0
    while ok:
        p.stdin.write(comp(f, i).tobytes())
        i += 1
        ok, f = cap.read()
    p.stdin.close()
    p.wait()


# ---------- captions ----------
def chunk(words, n, upper):
    out, cur = [], []
    for w in words:
        cur.append((w[0].upper() if upper else w[0], w[1], w[2]))
        gap = len(cur) > 1 and cur[-1][1] - cur[-2][2] > 0.6
        if len(cur) >= n or w[0][-1:] in ".!?," or gap:
            out.append(cur)
            cur = []
    return out + ([cur] if cur else [])


def write_ass(path, W, H, groups, c, title, dur, title_dur=2.2):
    align, margin = {"center": (5, 0), "lower": (2, int(H * 0.2)), "upper": (8, int(H * 0.16))}[c["pos"]]
    box = c.get("box")
    outline = c.get("boxcolor", "&H90000000") if box else c["outline"]
    hl = c.get("highlight")  # karaoke: words switch to this colour as they are spoken
    prim, sec = (hl, c["color"]) if hl else (c["color"], c["color"])
    ts = lambda s: f"{int(s // 3600)}:{int(s % 3600 // 60):02d}:{max(0, s) % 60:05.2f}"
    L = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 0", "",
         "[V4+ Styles]",
         "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV",
         f"Style: R,{c['font']},{c['size']},{prim},{sec},{outline},&H80000000,1,{3 if box else 1},{c['border'] or (14 if box else 0)},0,{align},80,80,{margin}",
         f"Style: T,{c['font']},{int(c['size'] * 1.25)},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,1,1,7,0,8,70,70,{int(H * 0.12)}",
         "", "[Events]", "Format: Layer, Start, End, Style, Text"]
    if title:
        L.append(f"Dialogue: 1,{ts(0)},{ts(min(title_dur, dur))},T,{{\\fad(120,250)\\fscx70\\fscy70\\t(0,180,\\fscx100\\fscy100)}}{title.upper()}")
    pop = r"{\fscx80\fscy80\t(0,110,\fscx100\fscy100)}"
    for n, g in enumerate(groups):
        nxt = groups[n + 1][0][1] if n + 1 < len(groups) else g[-1][2] + 0.6
        start, end = g[0][1], max(g[-1][2], min(nxt, g[-1][2] + 1.2), g[0][1] + 0.4)  # hold until next line: no blank gaps
        if hl:
            text = " ".join(f"{{\\k{max(1, round((w[2] - w[1]) * 100))}}}{w[0]}" for w in g)
        else:
            text = " ".join(w[0] for w in g)
        L.append(f"Dialogue: 0,{ts(start)},{ts(end)},R,{pop}{text}")
    open(path, "w", encoding="utf-8").write("\n".join(L))


# ---------- pipeline ----------
def natural_len(c, t, max_clip):
    if c["img"]:
        return t.get("photo_len", 2.5)
    d = c["dur"]
    d = 0.35 * d + 0.3 * d / 3 + 0.35 * d / 0.7 if t.get("ramp") else d / t["speed"]
    return min(d, max_clip) if max_clip else d


def plan_lengths(clips, t, voice_dur, beats, fixed_total):
    xd = t["xfade_dur"]
    max_clip = None if (voice_dur or fixed_total) else t.get("max_clip")
    lens = [natural_len(c, t, max_clip) for c in clips]
    n = len(lens)
    target = voice_dur + 0.5 if voice_dur else fixed_total
    if target:
        f = (target + (n - 1) * xd) / sum(lens)
        lens = [l * f for l in lens]
    if beats and t.get("beat_sync") and n > 1:  # snap every cut onto the nearest beat
        offs, acc, prev = [], 0.0, 0.0
        for i in range(n - 1):
            acc += lens[i] - xd
            cands = [b for b in beats if b > prev + 0.5]
            o = min(cands, key=lambda b: abs(b - acc)) if cands else acc
            offs.append(o)
            prev = o
        lens = [offs[0] + xd] + [offs[i] - offs[i - 1] + xd for i in range(1, n - 1)] + [lens[-1]]
    return [max(l, 2 * xd + 0.2) for l in lens]


def segment(c, dst, t, W, H, L, opt):
    src, sp = c["path"], t["speed"]
    vf = []
    if not c["img"]:
        if t.get("ramp"):  # velocity ramp: normal -> 3x fast -> slow-mo
            d = c["dur"]
            a, b = 0.35 * d, 0.65 * d
            vf.append(f"setpts='if(lt(T,{a:.3f}),T,if(lt(T,{b:.3f}),{a:.3f}+(T-{a:.3f})/3,{a + (b - a) / 3:.3f}+(T-{b:.3f})/0.7))/TB'")
        elif sp != 1:
            vf.append(f"setpts=PTS/{sp}")
        if sp < 0.9 and t.get("smooth_slowmo"):
            vf.append(f"minterpolate=fps={FPS}:mi_mode=blend")
    vf += [f"scale={W}:{H}:force_original_aspect_ratio=increase",
           f"crop={W}:{H}:x='max(0,min(iw-ow,iw*{c['cx']:.3f}-ow/2))':y='(ih-oh)/2'"]
    kb = t.get("kenburns") or (0.08 if c["img"] else 0)
    if kb:  # slow push-in
        z = f"(1+{kb}*t/{L:.2f})"
        vf += [f"scale=w='trunc({W}*{z}/2)*2':h='trunc({H}*{z}/2)*2':eval=frame", f"crop={W}:{H}"]
    if opt.enhance:
        vf.append("hqdn3d=2:2:4:4,unsharp=5:5:0.9")
    if opt.beauty or t.get("beauty"):
        vf.append("bilateral=sigmaS=6:sigmaR=0.06,eq=brightness=0.03")
    vf += [t["grade"], f"fps={FPS}", "format=yuv420p", "setsar=1", f"tpad=stop_mode=clone:stop_duration={L:.2f}"]
    keep = c["audio"] and not (t.get("mute_clips") or t.get("ramp") or opt.mute_clips)
    args = (["-loop", "1", "-framerate", str(FPS), "-t", f"{L:.3f}"] if c["img"] else []) + ["-i", src]
    if keep:
        args += ["-vf", ",".join(vf), "-af", f"atempo={sp},aresample=48000,apad"]
    else:
        args += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-vf", ",".join(vf), "-map", "0:v", "-map", "1:a"]
    run(args + ["-t", f"{L:.3f}", *ENC, "-c:a", "aac", "-ac", "2", "-ar", "48000", dst])


def join(segs, lens, t, dst):
    if len(segs) == 1:
        shutil.copy(segs[0], dst)
        return lens[0], []
    d = t["xfade_dur"]
    fc, v, a, off, cuts = [], "[0:v]", "[0:a]", 0.0, []
    for i in range(1, len(segs)):
        off += lens[i - 1] - d
        cuts.append(off)
        fc.append(f"{v}[{i}:v]xfade=transition={t['transition']}:duration={d}:offset={off:.3f}[v{i}]")
        fc.append(f"{a}[{i}:a]acrossfade=d={d}[a{i}]")
        v, a = f"[v{i}]", f"[a{i}]"
    run(sum((["-i", s] for s in segs), []) + ["-filter_complex", ";".join(fc), "-map", v, "-map", a, *ENC, "-c:a", "aac", dst])
    return off + lens[-1], cuts


def finish(src, dst, dur, cuts, beats, t, W, H, opt, groups, title, voice, tmp, base_wh):
    inputs, g = [["-i", os.path.abspath(src)]], []
    cur, k = "[0:v]", 0

    def add(chain):
        nonlocal cur, k
        k += 1
        g.append(f"{cur}{chain}[x{k}]")
        cur = f"[x{k}]"

    def add_graph(text):  # text uses {cur} and ends with an output label [x{k}]
        nonlocal cur, k
        k += 1
        g.append(text.format(cur=cur, k=k) + f"[x{k}]")
        cur = f"[x{k}]"

    use_beats = [b for b in beats if b < dur] if (beats and t.get("beat_sync")) else []
    ev_times = use_beats or cuts
    if use_beats or t["punch"]:  # zoom punch on beats, or on a fixed interval
        zexpr = events(use_beats, 0.12) if use_beats else f"lt(mod(t,{t['punch']}),0.12)"
        z = f"(1+0.08*({zexpr}))"
        add(f"scale=w='trunc({W}*{z}/2)*2':h='trunc({H}*{z}/2)*2':eval=frame,crop={W}:{H}")
    if t.get("shake") and ev_times:
        A, E = t["shake"] * W / 100, events(ev_times, 0.25)
        add(f"scale={int(W * 1.08) // 2 * 2}:{int(H * 1.08) // 2 * 2},crop={W}:{H}:x='(iw-ow)/2+{A:.1f}*sin(t*45)*({E})':y='(ih-oh)/2+{A:.1f}*cos(t*38)*({E})'")
    if t.get("flash") and ev_times:
        add(f"eq=brightness='{t['flash']}*({events(ev_times, 0.07)})':eval=frame")
    if t.get("glitch") and ev_times:
        gl = t["glitch"]
        add_graph("{cur}split[ga{k}][gb{k}];[gb{k}]rgbashift=rh=" + str(gl) + ":bh=-" + str(gl) + ":gv=4,hue=h=25[gc{k}];"
                  "[ga{k}][gc{k}]overlay=enable='" + events(ev_times, 0.15) + "'")
    if t.get("leak"):  # procedural drifting light leak
        add_graph(f"nullsrc=s=54x96:r={FPS}:d={dur:.2f},format=rgba,geq=r='255':g='150+60*sin(T*0.9)':b='70':"
                  f"a='clip(230*exp(-(pow(X-27-24*sin(T*0.6),2)+pow(Y-40-34*cos(T*0.45),2))/350),0,255)',"
                  f"scale={W}:{H},colorchannelmixer=aa={t['leak']}[lk{{k}}];{{cur}}[lk{{k}}]overlay=format=auto")
    for ov in opt.overlay or []:
        i = len(inputs)
        if ov.lower().endswith(".png"):
            inputs.append(["-loop", "1", "-i", os.path.abspath(ov)])
            add_graph(f"[{i}:v]scale={W}:{H}[o{i}];{{cur}}[o{i}]overlay=shortest=1")
        else:
            inputs.append(["-stream_loop", "-1", "-i", os.path.abspath(ov)])
            add_graph(f"[{i}:v]scale={W}:{H},format=gbrp[o{i}];{{cur}}format=gbrp[b{i}];[b{i}][o{i}]blend=all_mode=screen:shortest=1,format=yuv420p")
    stickers = list(opt.sticker or [])
    for j, e in enumerate(opt.emoji or []):
        ch, *rest = e.split("|")
        png = os.path.join(tmp, f"emoji{j}.png")
        emoji_png(ch, png)
        stickers.append("|".join([png, *rest]))
    for s in stickers:
        p = s.split("|") + [""] * 5
        path, st, en = p[0], float(p[1] or 0), float(p[2] or dur)
        pos, sc = p[3] or "top-right", float(p[4] or 0.25)
        i = len(inputs)
        inputs.append(["-loop", "1", "-i", os.path.abspath(path)])
        xy = POS.get(pos, POS["top-right"]).format(m=int(W * 0.05))
        add_graph(f"[{i}:v]scale={int(W * sc)}:-1,format=rgba[s{i}];{{cur}}[s{i}]overlay={xy}:enable='between(t,{st},{en})':shortest=1")
    if t.get("letterbox"):
        add(f"drawbox=y=0:w=iw:h={H // 10}:color=black:t=fill,drawbox=y=ih-{H // 10}:w=iw:h={H // 10}:color=black:t=fill")
    if t["vignette"]:
        add("vignette=PI/5")
    if t["grain"]:
        add(f"noise=alls={t['grain']}:allf=t")
    if opt.progress:
        add_graph(f"color=c=white@0.9:s={W}x{max(6, H // 180)}:r={FPS}:d={dur:.2f}[pb{{k}}];{{cur}}[pb{{k}}]overlay=x='-w+w*t/{dur:.2f}':y=H-h")
    if groups or title:
        write_ass(os.path.join(tmp, "cap.ass"), *base_wh, groups, t["caption"], title, dur)
        add("subtitles=cap.ass")  # relative path: ffmpeg runs with cwd=tmp (avoids Windows path escaping)
    add("format=yuv420p,setsar=1")

    # audio: clip sound + voiceover + music (ducked under the voice), loudness-normalised for Reels
    cv = opt.clip_vol if opt.clip_vol is not None else (0.3 if voice else 1)
    mix, names = [f"[0:a]volume={cv}[ca]"], ["[ca]"]
    if voice:
        i = len(inputs)
        inputs.append(["-i", os.path.abspath(voice)])
        fx = (VOICE_FX[opt.voice_fx] + ",") if opt.voice_fx else ""
        delay = int((opt.voice_at or 0) * 1000)
        mix.append(f"[{i}:a]{fx}aresample=48000,volume=1.4,adelay={delay}|{delay},apad,asplit[vo][vsc]")
        names.append("[vo]")
    if opt.music:
        i = len(inputs)
        inputs.append(["-stream_loop", "-1", "-i", os.path.abspath(opt.music)])
        clips_silent = t.get("mute_clips") or t.get("ramp") or opt.mute_clips
        mv = opt.music_vol if opt.music_vol is not None else (0.35 if voice else (0.9 if clips_silent else 0.3))
        mix.append(f"[{i}:a]aresample=48000,volume={mv},afade=t=in:d=1.5,afade=t=out:st={max(0, dur - 3):.2f}:d=3[mu]")
        if voice:
            mix.append("[mu][vsc]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=300[mud]")
            names.append("[mud]")
        else:
            names.append("[mu]")
    elif voice:
        mix.append("[vsc]anullsink")
    mix.append(f"{''.join(names)}amix=inputs={len(names)}:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[aout]")
    run(sum(inputs, []) + ["-filter_complex", ";".join(g + mix), "-map", cur, "-map", "[aout]", "-t", f"{dur:.3f}",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                           "-movflags", "+faststart", os.path.abspath(dst)], cwd=tmp)


def render(tid, clip_paths, out, opt, W, H, preview=False):
    t = TEMPLATES[tid]
    base_wh = ASPECTS[opt.aspect]
    with tempfile.TemporaryDirectory(dir=os.path.join(WORK, "tmp")) as tmp:
        clips = []
        for i, p in enumerate(clip_paths):
            p = os.path.abspath(p)
            img = os.path.splitext(p)[1].lower() in IMG_EXT
            if opt.bg:
                nb = os.path.join(tmp, f"bg{i}" + (".png" if img else ".mp4"))
                remove_bg(p, nb, opt.bg, img)
                p = nb
            dur, aud = probe(p)
            clips.append({"path": p, "img": img, "dur": dur, "audio": aud, "cx": 0.5 if opt.no_reframe else face_center(p)})
        script, voice = opt.script_text, opt.voice
        if opt.tts and script and not voice:
            voice = os.path.join(tmp, "tts.mp3" if opt.tts_engine == "edge" else "tts.wav")
            tts(script, voice, opt.tts_engine, opt.tts_voice, tmp)
        voice_dur = probe(voice)[0] if voice else 0
        beats = detect_beats(opt.music) if (opt.music and t.get("beat_sync")) else []
        lens = plan_lengths(clips, t, voice_dur, beats, opt.duration)
        if preview:
            lens = [min(l, 3.0) for l in lens]
        segs = []
        for i, (c, L) in enumerate(zip(clips, lens)):
            segs.append(os.path.join(tmp, f"s{i}.mp4"))
            segment(c, segs[-1], t, W, H, L, opt)
        joined = os.path.join(tmp, "joined.mp4")
        dur, cuts = join(segs, lens, t, joined)

        groups = []
        if opt.captions != "none":
            words = []
            clips_silent = t.get("mute_clips") or t.get("ramp") or opt.mute_clips
            if opt.captions == "auto" and not preview:
                src_audio = voice or (joined if any(c["audio"] for c in clips) and not clips_silent else None)
                if src_audio:
                    words = transcribe(src_audio, opt.whisper_model)
            if not words and script:
                ws = script.split()
                step = min(voice_dur or dur, dur) / max(1, len(ws))
                words = [(w, i * step, (i + 1) * step) for i, w in enumerate(ws)]
            groups = chunk(words, t["caption"]["words"], t["caption"].get("upper"))
        finish(joined, out, dur, cuts, beats, t, W, H, opt, groups, opt.title, voice, tmp, base_wh)
        if opt.cover and not preview:
            cover = os.path.splitext(out)[0] + "-cover.jpg"
            ct = opt.title or (re.split(r"[.!?\n]", script)[0][:60] if script else "")
            write_ass(os.path.join(tmp, "cover.ass"), *base_wh, [], t["caption"], ct, 9999, title_dur=9999)
            run(["-i", os.path.abspath(out), "-ss", f"{min(1.0, dur / 2):.2f}", "-frames:v", "1", "-vf", "subtitles=cover.ass", "-q:v", "2", os.path.abspath(cover)], cwd=tmp)
            print(f"cover: {cover}")
    print(f"done: {out}  [{t['name']}, {dur:.1f}s{', beat-synced' if beats else ''}]")


def gallery(clip, out, ids, W=360, H=640):
    clip = os.path.abspath(clip)
    dur, _ = probe(clip)
    with tempfile.TemporaryDirectory(dir=os.path.join(WORK, "tmp")) as tmp:
        for n, tid in enumerate(ids):
            t = TEMPLATES[tid]
            open(os.path.join(tmp, f"l{n}.ass"), "w", encoding="utf-8").write(
                f"[Script Info]\nPlayResX: {W}\nPlayResY: {H}\n\n[V4+ Styles]\n"
                "Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BorderStyle, Outline, Alignment, MarginV\n"
                "Style: L,Arial,26,&H00FFFFFF,&HA0000000,3,8,2,20\n\n[Events]\nFormat: Layer, Start, End, Style, Text\n"
                f"Dialogue: 0,0:00:00.00,9:00:00.00,L,{tid}\n")
            vf = [f"scale={W}:{H}:force_original_aspect_ratio=increase", f"crop={W}:{H}", t["grade"]]
            if t["vignette"]:
                vf.append("vignette=PI/5")
            if t.get("letterbox"):
                vf.append(f"drawbox=y=0:w=iw:h={H // 10}:color=black:t=fill,drawbox=y=ih-{H // 10}:w=iw:h={H // 10}:color=black:t=fill")
            vf.append(f"subtitles=l{n}.ass")
            run((["-ss", f"{dur / 2:.2f}"] if dur else []) + ["-i", clip, "-frames:v", "1", "-vf", ",".join(vf), f"g{n:02d}.png"], cwd=tmp)
        cols = 5
        run(["-framerate", "1", "-i", "g%02d.png", "-vf", f"tile={cols}x{-(-len(ids) // cols)}:padding=6:color=0x1a1a1a",
             "-frames:v", "1", os.path.abspath(out)], cwd=tmp)
    print(f"gallery: {out}")


def main():
    global FF
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("clips", nargs="*", help="videos and/or photos, in order")
    p.add_argument("-t", "--template")
    p.add_argument("--auto", action="store_true", help="pick the best template from script/title/filenames")
    p.add_argument("-o", "--out", default="reel.mp4")
    p.add_argument("--script", help="text file: spoken script / caption text")
    p.add_argument("--title", help="hook title shown for the first 2 seconds")
    p.add_argument("--music")
    p.add_argument("--voice", help="voiceover audio file")
    p.add_argument("--voice-at", type=float, help="seconds into the video where the voiceover starts")
    p.add_argument("--clip-vol", type=float, help="volume of the clips' own sound (default 1, or 0.3 under a voice)")
    p.add_argument("--music-vol", type=float)
    p.add_argument("--tts", action="store_true", help="generate a voiceover from --script")
    p.add_argument("--tts-engine", default="sapi", choices=["sapi", "edge"], help="sapi = offline Windows voice; edge = online neural voice")
    p.add_argument("--tts-voice")
    p.add_argument("--voice-fx", choices=list(VOICE_FX))
    p.add_argument("--captions", default="auto", choices=["auto", "script", "none"])
    p.add_argument("--whisper-model", default="base")
    p.add_argument("--bg", help="background: blur | #RRGGBB | image path (person cut-out)")
    p.add_argument("--enhance", action="store_true")
    p.add_argument("--beauty", action="store_true")
    p.add_argument("--aspect", default="9:16", choices=list(ASPECTS))
    p.add_argument("--fps", type=int, default=30, help="output frame rate (60 for smooth gameplay)")
    p.add_argument("--duration", type=float, help="force total length in seconds")
    p.add_argument("--overlay", action="append", help="overlay video (screen blend) or transparent PNG")
    p.add_argument("--sticker", action="append", help='"file.png|start|end|position|scale"')
    p.add_argument("--emoji", action="append", help='"🔥|start|end|position|scale"')
    p.add_argument("--progress", action="store_true", help="progress bar along the bottom")
    p.add_argument("--cover", action="store_true", help="also export a cover image")
    p.add_argument("--mute-clips", action="store_true")
    p.add_argument("--no-reframe", action="store_true", help="centre crop instead of face-aware crop")
    p.add_argument("--preview", help="comma list of template ids: quick 540p samples into the -o folder")
    p.add_argument("--gallery", help="write a labelled PNG grid of every template applied to the first clip")
    p.add_argument("--suggest", help="text (or path to a text file): print top 3 templates")
    p.add_argument("--list", action="store_true")
    a = p.parse_args()

    if a.list:
        for k, t in TEMPLATES.items():
            print(f"{k:18} {t['name']:26} {t['best_for']}")
        return
    if a.suggest:
        txt = open(a.suggest, encoding="utf-8").read() if os.path.isfile(a.suggest) else a.suggest
        print(json.dumps(suggest(txt), indent=2))
        return
    if not a.clips:
        p.error("give at least one clip or photo")
    FF = ffmpeg_bin()
    global FPS
    FPS = a.fps
    if a.gallery:
        gallery(a.clips[0], a.gallery, list(TEMPLATES))
        return
    a.script_text = open(a.script, encoding="utf-8").read().strip() if a.script else ""
    W, H = ASPECTS[a.aspect]
    if a.preview:
        os.makedirs(a.out, exist_ok=True)
        for tid in a.preview.split(","):
            tid = tid.strip()
            render(tid, a.clips, os.path.join(a.out, f"preview-{tid}.mp4"), a, W // 4 * 2, H // 4 * 2, preview=True)
        return
    if a.auto:
        top = suggest(" ".join([a.script_text, a.title or "", *map(os.path.basename, a.clips)]))[0]
        a.template = top["id"]
        print(f"auto-picked: {top['name']}")
    if a.template not in TEMPLATES:
        p.error(f"unknown template; choose from: {', '.join(TEMPLATES)}")
    render(a.template, a.clips, a.out, a, W, H)


if __name__ == "__main__":
    main()
