"""Print real cut times of a concat list (sum of measured segment durations).
usage: python measure_marks.py list.txt [mark_index ...]"""
import re, subprocess, sys, imageio_ffmpeg
ff = imageio_ffmpeg.get_ffmpeg_exe(); t = 0.0
for i, line in enumerate(open(sys.argv[1], encoding="utf-8"), 1):
    if "'" not in line: continue
    f = line.split("'")[1]
    out = subprocess.run([ff, "-i", f, "-map", "0:v", "-f", "null", "-"], capture_output=True, text=True).stderr
    fr = int(re.findall(r"frame=\s*(\d+)", out)[-1]); fps = float(re.search(r"(\d+(?:\.\d+)?) fps", out).group(1))
    print(f"{i:3d} {t:9.3f}  {f}"); t += fr / fps
print(f"total {t:.3f}")
