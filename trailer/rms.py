"""RMS dB per window, to find hits and dead air. usage: python rms.py file start dur [win=0.1]"""
import subprocess, sys, imageio_ffmpeg
f, s, d = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]); w = float(sys.argv[4]) if len(sys.argv) > 4 else 0.1
af = f"aresample=48000,asetnsamples={int(48000*w)},astats=metadata=1:reset=1,ametadata=print:key=lavfi.astats.Overall.RMS_level"
err = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-ss", str(s), "-t", str(d), "-i", f, "-vn", "-af", af, "-f", "null", "-"], capture_output=True, text=True).stderr
vals = [l.split("=")[1] for l in err.splitlines() if "RMS_level=" in l]
print(" ".join(f"{s+i*w:.2f}:{float(v):.0f}" if v not in ("-inf", "inf") else f"{s+i*w:.2f}:-inf" for i, v in enumerate(vals)))
