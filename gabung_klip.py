#!/usr/bin/env python3
"""
Gabungkan beberapa klip mentah menjadi satu video vertikal 1080x1920 (bahan untuk edit_video.py).

Setiap klip boleh dipotong: path@mulai-akhir  (detik). Contoh:
  python3 gabung_klip.py masuk/a.mp4@2-6 masuk/b.mov@0-4.5 masuk/c.mp4 --out masuk/gabung.mp4

Opsi per klip:
  path@mulai-akhir*0.8   slow motion untuk klip itu saja
  path@mulai-akhir~0     volume suara asli klip itu (0 = bisu, 1.5 = lebih keras). Boleh digabung: @2-6*0.8~0
Opsi umum:
  --xfade 0.3  durasi transisi halus antar-klip (0 = potongan langsung)
"""
import argparse, json, os, subprocess, sys, tempfile

W, H = 1080, 1920


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("ffmpeg gagal:\n" + r.stderr[-3000:])
    return r.stdout


def probe(path):
    info = json.loads(run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path]))
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    w, h = int(v["width"]), int(v["height"])
    rot = 0
    for sd in v.get("side_data_list", []):
        rot = abs(int(sd.get("rotation", 0)))
    rot = rot or abs(int(v.get("tags", {}).get("rotate", 0)))
    if rot in (90, 270):
        w, h = h, w
    return w, h, float(info["format"]["duration"]), any(s["codec_type"] == "audio" for s in info["streams"])


def parse(spec):
    speed, vol = 1.0, 1.0
    if "~" in spec.rsplit("@", 1)[-1]:
        spec, v = spec.rsplit("~", 1)
        vol = float(v)
    if "*" in spec.rsplit("@", 1)[-1]:
        spec, sp = spec.rsplit("*", 1)
        speed = float(sp)
    path, start, end = spec, 0.0, None
    if "@" in spec:
        path, rng = spec.rsplit("@", 1)
        a, _, b = rng.partition("-")
        start, end = float(a or 0), (float(b) if b else None)
    return path, start, end, speed, vol


def normalise(spec, out):
    path, start, end, speed, vol = parse(spec)
    w, h, dur, has_a = probe(path)
    end = min(end or dur, dur)
    if h / w >= 1.3:
        vf = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}"
    else:  # landscape: latar blur
        vf = (f"split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=40:5,"
              f"eq=brightness=-0.15[bg];[b]scale={W}:-2[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2")
    vf = f"setpts=PTS/{speed},fps=30,{vf},setsar=1,format=yuv420p"
    cmd = ["ffmpeg", "-y", "-v", "error", "-ss", str(start), "-to", str(end), "-i", path]
    if not has_a:
        cmd += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
    at = f"atempo={speed}," if 0.5 <= speed <= 2 and speed != 1 else ""
    af = f"[{0 if has_a else 1}:a]{at}aresample=48000,aformat=channel_layouts=stereo,volume={vol}[a]"
    cmd += ["-filter_complex", f"[0:v]{vf}[v];{af}", "-map", "[v]", "-map", "[a]",
            "-t", f"{(end - start) / speed:.3f}", "-c:v", "libx264", "-crf", "16", "-preset", "fast",
            "-c:a", "aac", "-b:a", "192k", out]
    run(cmd)
    return (end - start) / speed


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("clips", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--xfade", type=float, default=0.0)
    a = ap.parse_args()

    tmp = tempfile.mkdtemp()
    parts, durs = [], []
    for i, c in enumerate(a.clips):
        o = os.path.join(tmp, f"{i}.mp4")
        durs.append(normalise(c, o))
        parts.append(o)

    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    if len(parts) == 1:
        os.replace(parts[0], a.out)
    elif a.xfade <= 0:
        lst = os.path.join(tmp, "list.txt")
        open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
        run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", a.out])
    else:
        cmd = ["ffmpeg", "-y", "-v", "error"]
        for p in parts:
            cmd += ["-i", p]
        f, lv, la, off = [], "0:v", "0:a", 0.0
        for i in range(1, len(parts)):
            off += durs[i - 1] - a.xfade
            f.append(f"[{lv}][{i}:v]xfade=transition=fade:duration={a.xfade}:offset={off:.3f}[v{i}]")
            f.append(f"[{la}][{i}:a]acrossfade=d={a.xfade}[a{i}]")
            lv, la = f"v{i}", f"a{i}"
        cmd += ["-filter_complex", ";".join(f), "-map", f"[{lv}]", "-map", f"[{la}]",
                "-c:v", "libx264", "-crf", "16", "-preset", "fast", "-c:a", "aac", "-b:a", "192k", a.out]
        run(cmd)
    total = sum(durs) - a.xfade * (len(parts) - 1)
    print(f"Gabungan: {a.out}  ({len(parts)} klip, {total:.1f} dtk)")


if __name__ == "__main__":
    main()
