#!/usr/bin/env python3
"""
Editor video otomatis — Kayumanis Modern Indonesia, Perth.
Gaya "Luxe": sinematik gelap & mewah, teks serif elegan tanpa kotak.

Urutan dalam video:
  0.0 s   fade-in dari hitam
  0.4 s   judul pembuka  : EYEBROW kecil berjarak  +  judul serif italic
  ~3.8 s  keterangan hidangan (kiri bawah): "Beef Rendang" / "PADANG, WEST SUMATRA"
  -3.5 s  kartu penutup  : layar menghitam -> Kayumanis / MODERN INDONESIAN · PERTH / CTA

Contoh:
  python3 edit_video.py masuk/v1.mp4 --eyebrow "Signature Series" --title "Slow-cooked. Deeply spiced." \
      --dish "Beef Rendang" --origin "West Sumatra" --cta "Reservations via the link in bio" \
      --music noir --out hasil/v1.mp4

  python3 edit_video.py masuk/v1.mp4 --preview     # lembar kontak 3x3 untuk ditinjau
"""
import argparse, json, os, subprocess, sys, tempfile, textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
F = lambda n: os.path.join(HERE, "aset/font", n)

# ---------- Identitas merek ----------
BRAND = "Kayumanis"
TAGLINE = "Modern Indonesian · Perth"
ADDRESS = "132 Terrace Road · Perth"            # tepi sungai, Perth CBD
LOGO = os.path.join(HERE, "aset/logo.png")       # logo bulat emerald-emas
SERIF_LIGHT = F("CormorantGaramond-Light.ttf")
SERIF_ITALIC = F("CormorantGaramond-Italic.ttf")
SERIF_MED = F("CormorantGaramond-Medium.ttf")
SANS_LIGHT = F("Jost-Light.ttf")
IVORY = "0xF3EBDD"
GOLD = "0xCFB57E"        # emas logo Kayumanis
EMERALD = "0x163E3A"     # hijau emerald logo Kayumanis (latar kartu penutup)
MUSIC = {
    "noir": "aset/musik/kayumanis_noir.m4a",      # signature dish, teaser — sinematik gelap
    "calm": "aset/musik/kayumanis_calm.m4a",      # close-up, plating, menu
    "groove": "aset/musik/kayumanis_groove.m4a",  # proses dapur
    "warm": "aset/musik/kayumanis_warm.m4a",      # suasana, tamu, staf
    "lounge": "aset/musik/kayumanis_lounge.m4a",  # event, perayaan, malam ramai
}
GRADES = {
    # gelap, kontras, bayangan sedikit teal, sorotan hangat keemasan, vignette, grain film
    "luxe": ["eq=contrast=1.10:brightness=-0.03:saturation=1.08:gamma=0.96",
             "colorbalance=rs=-0.02:bs=0.035:rh=0.045:gh=0.015:bh=-0.03",
             "curves=master='0/0 0.12/0.085 0.5/0.5 0.88/0.92 1/1'",
             "unsharp=5:5:0.45", "vignette=angle=PI/4.6", "noise=alls=3:allf=t"],
    "bright": ["eq=saturation=1.15:contrast=1.05:brightness=0.015", "unsharp=5:5:0.5"],
    "none": [],
}
W, H = 1080, 1920
END = 3.5  # durasi kartu penutup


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
    return {"w": w, "h": h, "dur": float(info["format"]["duration"]),
            "audio": any(s["codec_type"] == "audio" for s in info["streams"])}


def esc(path):
    return path.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")


def spaced(text):
    """Huruf kapital berjarak lebar: 'Signature Series' -> 'S I G N A T U R E    S E R I E S'."""
    return "    ".join(" ".join(w) for w in text.upper().split())


class Text:
    def __init__(self, tmp):
        self.tmp, self.n, self.layers = tmp, 0, []

    def add(self, text, font, size, start, end, y, x="(w-text_w)/2", color=IVORY,
            align="C", wrap=26, alpha=1.0, fade=0.45):
        if not text:
            return
        self.n += 1
        if wrap:  # potong per kalimat dulu, lalu per lebar
            import re
            parts = [x for x in re.split(r"(?<=[.!?])\s+", text) if x]
            lines = "\n".join(l for part in parts for l in textwrap.wrap(part, width=wrap))
        else:
            lines = text
        f = os.path.join(self.tmp, f"t{self.n}.txt")
        open(f, "w", encoding="utf-8").write(lines)
        a = (f"{alpha}*if(lt(t,{start}+{fade}),(t-{start})/{fade},"
             f"if(gt(t,{end}-{fade}),({end}-t)/{fade},1))")
        self.layers.append(
            f"drawtext=fontfile='{esc(font)}':textfile='{esc(f)}':fontsize={size}:fontcolor={color}"
            f":line_spacing={int(size*0.25)}:text_align={align}:shadowcolor=black@0.55:shadowx=0:shadowy=2"
            f":alpha='{a}':x={x}:y={y}:enable='between(t,{start:.2f},{end:.2f})'")


def preview(src, out):
    p = probe(src)
    step = max(p["dur"] / 9, 0.1)
    run(["ffmpeg", "-y", "-v", "error", "-i", src, "-vf",
         f"fps=1/{step:.3f},scale=360:-2,tile=3x3:padding=6:color=white", "-frames:v", "1", out])
    print(f"Lembar kontak: {out}  (durasi {p['dur']:.1f} dtk, {p['w']}x{p['h']}, audio={'ya' if p['audio'] else 'tidak'})")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src")
    ap.add_argument("--out")
    ap.add_argument("--eyebrow", default="", help="teks kecil berjarak di atas judul, mis. 'Signature Series'")
    ap.add_argument("--title", default="", help="judul pembuka (serif italic)")
    ap.add_argument("--dish", default="", help="nama hidangan (kiri bawah)")
    ap.add_argument("--origin", default="", help="asal daerah / keterangan, mis. 'Padang, West Sumatra'")
    ap.add_argument("--cta", default="Reservations via the link in bio")
    ap.add_argument("--no-endcard", action="store_true")
    ap.add_argument("--start", type=float, default=0)
    ap.add_argument("--end", type=float)
    ap.add_argument("--speed", type=float, default=1.0, help="<1 = slow motion, >1 = lebih cepat")
    ap.add_argument("--fit", choices=["auto", "crop", "blur"], default="auto")
    ap.add_argument("--grade", choices=list(GRADES), default="luxe")
    ap.add_argument("--music", help="noir | calm | groove | warm | lounge, atau path file audio")
    ap.add_argument("--music-vol", type=float, default=0.22, help="volume musik bila ada suara asli")
    ap.add_argument("--orig-vol", type=float, default=1.0, help="volume suara asli (mis. 0.4 = kecilkan obrolan dapur)")
    ap.add_argument("--mute", action="store_true", help="buang suara asli")
    ap.add_argument("--logo", default=LOGO if os.path.exists(LOGO) else None, help="PNG transparan untuk kartu penutup")
    ap.add_argument("--no-logo", action="store_true", help="kartu penutup teks saja")
    ap.add_argument("--preview", action="store_true")
    a = ap.parse_args()

    base = os.path.splitext(os.path.basename(a.src))[0]
    if a.preview:
        preview(a.src, a.out or os.path.join(HERE, f"hasil/{base}_preview.jpg"))
        return

    out = a.out or os.path.join(HERE, f"hasil/{base}_final.mp4")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    p = probe(a.src)
    end = min(a.end or p["dur"], p["dur"])
    clip = (end - a.start) / a.speed
    endcard = not a.no_endcard
    dur = clip + (1.5 if endcard else 0)      # kartu penutup sedikit melewati klip (frame terakhir dibekukan)
    ec = dur - END                            # mulai kartu penutup

    fit = a.fit if a.fit != "auto" else ("crop" if p["h"] / p["w"] >= 1.3 else "blur")
    tmp = tempfile.mkdtemp()
    inputs = ["-ss", str(a.start), "-to", str(end), "-i", a.src]
    pad = f",tpad=stop_mode=clone:stop_duration={dur - clip + 0.1:.2f}" if endcard else ""
    v = f"[0:v]setpts=PTS/{a.speed},fps=30{pad},"
    if fit == "crop":
        chain = [v + f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1[base]"]
    else:
        chain = [v + "split[a][b]",
                 f"[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=40:5,eq=brightness=-0.15[bg]",
                 f"[b]scale={W}:-2[fg]", "[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1[base]"]

    T = Text(tmp)
    t_end = min(3.8, ec - 0.3) if endcard else min(3.8, dur)
    T.add(spaced(a.eyebrow) if a.eyebrow else "", SANS_LIGHT, 30, 0.4, t_end, "h*0.19", color=GOLD, wrap=0)
    T.add(a.title, SERIF_ITALIC, 92, 0.6, t_end, "h*0.19+72", wrap=20)
    d_start, d_end = t_end + 0.3, (ec - 0.2 if endcard else dur - 0.3)
    if d_end - d_start > 1.5:
        dish_lines = max(1, len(textwrap.wrap(a.dish, width=16))) if a.dish else 0
        T.add(a.dish, SERIF_MED, 54, d_start, d_end, "h*0.70", x="90", align="L", wrap=16)
        T.add(spaced(a.origin) if a.origin else "", SANS_LIGHT, 26, d_start + 0.15, d_end,
              f"h*0.70+{20 + 70 * dish_lines}", x="92", align="L", color=GOLD, wrap=0)
    look = GRADES[a.grade] + ["fade=t=in:st=0:d=0.6"]
    chain.append("[base]" + ",".join(look) + "[g]")
    last = "g"
    idx = 1

    # bayangan gelap lembut di belakang teks agar selalu terbaca (judul atas & nama hidangan bawah)
    def shade(name, cy, sigma, strength, x_fade=False):
        import numpy as np
        from PIL import Image
        yy = np.arange(H)[:, None] / H
        a = strength * np.exp(-((yy - cy) / sigma) ** 2) * np.ones((1, W))
        if x_fade:  # lebih gelap di kiri (teks rata kiri)
            a *= np.clip(1.25 - np.arange(W)[None, :] / W, 0, 1)
        img = np.zeros((H, W, 4), np.uint8)
        img[..., 3] = np.clip(a * 255, 0, 255).astype(np.uint8)
        f = os.path.join(tmp, name + ".png")
        Image.fromarray(img, "RGBA").save(f)
        return f

    shades = []
    if a.title or a.eyebrow:
        shades.append((shade("sh_top", 0.255, 0.11, 0.55), 0.3, t_end))
    if (a.dish or a.origin) and d_end - d_start > 1.5:
        shades.append((shade("sh_bot", 0.725, 0.07, 0.50, x_fade=True), d_start - 0.1, d_end))
    for f, st, en in shades:
        inputs += ["-loop", "1", "-t", f"{dur:.2f}", "-i", f]
        chain.append(f"[{idx}:v]format=yuva420p,fade=t=in:st={st:.2f}:d=0.4:alpha=1,"
                     f"fade=t=out:st={max(en-0.4, st+0.4):.2f}:d=0.4:alpha=1[sh{idx}]")
        chain.append(f"[{last}][sh{idx}]overlay=0:0[s{idx}]")
        last, idx = f"s{idx}", idx + 1

    if a.no_logo:
        a.logo = None
    if endcard:   # layar perlahan berubah jadi hijau emerald khas Kayumanis
        inputs += ["-f", "lavfi", "-i", f"color={EMERALD}:s={W}x{H}:r=30:d={dur:.2f}"]
        chain.append(f"[{idx}:v]vignette=angle=PI/3.5,format=yuva420p,fade=t=in:st={ec:.2f}:d=0.9:alpha=1[blk]")
        chain.append(f"[{last}][blk]overlay=0:0[ov]")
        last, idx = "ov", idx + 1
        if a.logo:   # logo bulat + alamat + CTA
            inputs += ["-loop", "1", "-t", f"{dur:.2f}", "-i", a.logo]
            chain.append(f"[{idx}:v]scale=440:-1,format=yuva420p,fade=t=in:st={ec+0.4:.2f}:d=0.8:alpha=1[lg]")
            chain.append(f"[{last}][lg]overlay=(W-w)/2:H*0.27[lgo]")
            last, idx = "lgo", idx + 1
            y0 = "h*0.27+500"
            T.add(spaced(ADDRESS), SANS_LIGHT, 28, ec + 0.9, dur + 1, y0, color=GOLD, wrap=0)
            T.add(a.cta, SERIF_ITALIC, 48, ec + 1.2, dur + 1, f"{y0}+80", wrap=38)
        else:
            y0 = "h*0.42"
            T.add(BRAND, SERIF_LIGHT, 120, ec + 0.6, dur + 1, y0, wrap=0)
            T.add(spaced(TAGLINE), SANS_LIGHT, 28, ec + 0.9, dur + 1, f"{y0}+175", color=GOLD, wrap=0)
            T.add(a.cta, SERIF_ITALIC, 46, ec + 1.2, dur + 1, f"{y0}+300", wrap=38)
            T.layers.append(f"drawbox=x=(iw-90)/2:y=ih*0.42+148:w=90:h=1:color={GOLD}@0.8:t=fill:enable='gte(t,{ec+0.9:.2f})'")
    chain.append(f"[{last}]" + ",".join(T.layers + ["format=yuv420p"]) + "[vout]" if T.layers
                 else f"[{last}]format=yuv420p[vout]")

    # ---------- audio ----------
    atempo = f"atempo={a.speed}," if a.speed != 1 and 0.5 <= a.speed <= 2 else ""
    fin = f"afade=t=in:d=0.4,afade=t=out:st={max(dur-1.8,0):.2f}:d=1.8"
    norm = "loudnorm=I=-14:TP=-1.5:LRA=11"
    has_orig = p["audio"] and not a.mute and a.speed >= 0.5
    if a.music in MUSIC:
        a.music = os.path.join(HERE, MUSIC[a.music])
    aout = None
    if a.music:
        inputs += ["-stream_loop", "-1", "-i", a.music]
        chain.append(f"[{idx}:a]atrim=0:{dur:.2f},volume={a.music_vol if has_orig else 1.0}[mus]")
        if has_orig:
            chain.append(f"[0:a]{atempo}aresample=48000,volume={a.orig_vol},apad[orig]")
            chain.append(f"[orig][mus]amix=inputs=2:duration=shortest:dropout_transition=0:normalize=0,{fin},{norm}[aout]")
        else:
            chain.append(f"[mus]{fin},{norm}[aout]")
        aout = "[aout]"
    elif has_orig:
        chain.append(f"[0:a]{atempo}volume={a.orig_vol},apad,{fin},{norm}[aout]")
        aout = "[aout]"

    cmd = ["ffmpeg", "-y", "-v", "error"] + inputs + ["-filter_complex", ";".join(chain), "-map", "[vout]"]
    if aout:
        cmd += ["-map", aout, "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
    cmd += ["-t", f"{dur:.2f}", "-c:v", "libx264", "-preset", "medium", "-crf", "19",
            "-profile:v", "high", "-movflags", "+faststart", out]
    run(cmd)

    cover = os.path.splitext(out)[0] + "_cover.jpg"
    run(["ffmpeg", "-y", "-v", "error", "-ss", "2.2", "-i", out, "-frames:v", "1", "-q:v", "2", cover])
    print(f"Selesai: {out}  ({dur:.1f} dtk, mode {fit}, grade {a.grade})\nCover : {cover}")


if __name__ == "__main__":
    main()
