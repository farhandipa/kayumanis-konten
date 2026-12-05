#!/usr/bin/env python3
"""
Generator musik original "Modern Indonesian" untuk Kayumanis.
Gamelan-inspired metallophone (pelog-style scale: E F G B C) + modern lo-fi beat.
Semua bunyi disintesis dari nol -> 100% original, bebas royalti.

  python3 buat_musik.py            # membuat 3 lagu di aset/musik/
"""
import os, subprocess
import numpy as np
import scipy.signal as sg

SR = 44100
rng = np.random.default_rng(7)


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


PELOG = [0, 1, 3, 7, 8]  # E F G B C  (dari E)


def scale_notes(lo, hi, root=64):
    out = []
    for octv in range(-3, 4):
        for s in PELOG:
            n = root + 12 * octv + s
            if lo <= n <= hi:
                out.append(n)
    return sorted(out)


# ---------- instrumen ----------
def bell(freq, dur=2.5, bright=1.0, decay=0.9):
    t = np.arange(int(dur * SR)) / SR
    parts = [(1.0, 1.0, 1.0), (2.76, 0.30 * bright, 0.45), (5.40, 0.12 * bright, 0.25), (8.93, 0.05 * bright, 0.15)]
    att = np.minimum(t / 0.003, 1)
    L = sum(a * np.sin(2 * np.pi * freq * r * t) * np.exp(-t / (decay * d)) for r, a, d in parts)
    R = sum(a * np.sin(2 * np.pi * freq * 1.0045 * r * t + 0.3) * np.exp(-t / (decay * d)) for r, a, d in parts)  # "ombak"
    return np.stack([L * att, R * att], 1)


def gong(freq=midi(40), dur=6.0):
    t = np.arange(int(dur * SR)) / SR
    s = (np.sin(2 * np.pi * freq * t) + 0.5 * np.sin(2 * np.pi * freq * 1.006 * t)
         + 0.2 * np.sin(2 * np.pi * freq * 2.01 * t)) * np.exp(-t / 2.2)
    s *= np.minimum(t / 0.02, 1) * (1 + 0.25 * np.sin(2 * np.pi * 2.5 * t))
    return np.stack([s, s], 1)


def kick():
    t = np.arange(int(0.35 * SR)) / SR
    f = 45 + 80 * np.exp(-t * 32)
    s = np.sin(np.cumsum(2 * np.pi * f / SR)) * np.exp(-t * 9)
    return np.stack([s, s], 1)


def noise_hit(dur, lo, hi, rate):
    n = rng.standard_normal(int(dur * SR))
    b, a = sg.butter(2, [lo / (SR / 2), min(hi / (SR / 2), 0.99)], "band")
    s = sg.lfilter(b, a, n) * np.exp(-np.arange(len(n)) / SR * rate)
    return np.stack([s, s], 1)


def hat():
    return noise_hit(0.09, 6500, 16000, 55) * 0.6


def rim():
    return noise_hit(0.18, 1200, 5000, 28) * 0.9


def shaker():
    return noise_hit(0.07, 4000, 12000, 70) * 0.35


def bass(freq, dur):
    t = np.arange(int(dur * SR)) / SR
    s = np.sin(2 * np.pi * freq * t) + 0.25 * np.sin(4 * np.pi * freq * t)
    s = np.tanh(1.6 * s) * np.minimum(t / 0.01, 1) * np.exp(-t / (dur * 0.9))
    return np.stack([s, s], 1)


def pad(notes, dur):
    t = np.arange(int(dur * SR)) / SR
    s = np.zeros((len(t), 2))
    for n in notes:
        for det, ch in ((0.997, 0), (1.003, 1), (1.0, 0), (1.0, 1)):
            s[:, ch] += sg.sawtooth(2 * np.pi * midi(n) * det * t + rng.uniform(0, 6))
    b, a = sg.butter(2, 1100 / (SR / 2))
    s = sg.lfilter(b, a, s, axis=0)
    envl = np.minimum(t / 0.6, 1) * np.minimum((dur - t) / 0.6, 1)
    return s * envl[:, None] / len(notes)


# ---------- mixing ----------
class Bus:
    def __init__(self, sec):
        self.x = np.zeros((int(sec * SR) + SR * 8, 2))

    def add(self, sig, at, gain=1.0, pan=0.0):
        i = int(at * SR)
        n = min(len(sig), len(self.x) - i)
        if n <= 0:
            return
        g = np.array([np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)]) * np.sqrt(2)
        self.x[i:i + n] += sig[:n] * gain * g


def reverb(x, seconds=2.4, damp=5000):
    t = np.arange(int(seconds * SR)) / SR
    ir = rng.standard_normal((len(t), 2)) * np.exp(-t / (seconds / 4.5))[:, None]
    b, a = sg.butter(1, damp / (SR / 2))
    ir = sg.lfilter(b, a, ir, axis=0)
    ir /= np.abs(ir).sum(0) ** 0.5 * 25
    return np.stack([sg.fftconvolve(x[:, c], ir[:, c])[:len(x)] for c in range(2)], 1)


PROG = [  # Em - Cmaj7 - Fmaj9(no3) - Em   (nuansa pelog/phrygian)
    dict(root=40, pad=[52, 55, 59], tones=[64, 67, 71, 76]),
    dict(root=36, pad=[48, 52, 55, 59], tones=[60, 64, 67, 71, 72]),
    dict(root=41, pad=[53, 60, 64, 67], tones=[65, 72, 76, 79]),
    dict(root=40, pad=[52, 55, 59, 64], tones=[64, 67, 71, 76]),
]


def song(name, bpm, length=66, style="calm", swing=0.0):
    beat = 60 / bpm
    bar = beat * 4
    s16 = beat / 4
    nbars = int(np.ceil(length / bar))
    dry, wet = Bus(length), Bus(length)
    mel = scale_notes(64, 88)
    prev = 71

    def when(b, step):
        tt = b * bar + step * s16
        if step % 2 == 1:
            tt += swing * s16
        return tt

    for b in range(nbars):
        ch = PROG[b % 4]
        intro = b < 2
        outro = b == nbars - 1
        padn = [n - 12 for n in ch["pad"]] if style == "noir" else ch["pad"]
        wet.add(pad(padn, bar + 0.6), b * bar, {"groove": 0.14, "noir": 0.30, "lounge": 0.16}.get(style, 0.20))
        if style == "noir":  # drone rendah sinematik
            dry.add(bass(midi(ch["root"] - 12), bar * 1.05) * 0.8, b * bar, 0.35)
        if b % 4 == 0:
            wet.add(gong(), b * bar, 0.55)
            dry.add(gong(), b * bar, 0.25)

        # melodi metalofon (lead)
        steps = {"calm": [0, 6, 10, 14], "warm": [0, 3, 8, 11, 14], "groove": [0, 4, 7, 10, 12],
                 "noir": [0, 10], "lounge": [0, 6, 12]}[style]
        if rng.random() < 0.5:
            steps = steps[:-1]
        for st in steps:
            cand = [n for n in mel if abs(n - prev) <= 7] or mel
            if st in (0, 8):
                cand = [n for n in cand if n % 12 in [t % 12 for t in ch["tones"]]] or cand
            n = int(rng.choice(cand))
            prev = n
            sig = bell(midi(n), {"calm": 2.8, "noir": 4.5}.get(style, 1.8), bright=0.8 if style == "noir" else 1.0)
            pan = rng.uniform(-0.35, 0.35)
            dry.add(sig, when(b, st), 0.16, pan)
            wet.add(sig, when(b, st), 0.14, pan)

        # kotekan: dua bagian saling mengisi (khas gamelan Bali), untuk groove
        if style == "groove" and not intro:
            base_i = mel.index(min(mel, key=lambda m: abs(m - ch["tones"][0])))
            for st in range(16):
                part = 0 if st % 2 == 0 else 1
                idx = base_i + [0, 1, 2, 1][st % 4] + part
                n = mel[min(idx, len(mel) - 1)] - 12
                sig = bell(midi(n), 0.6, bright=1.3, decay=0.35)
                dry.add(sig, when(b, st), 0.07, -0.6 if part == 0 else 0.6)
                wet.add(sig, when(b, st), 0.03)

        if intro or outro:
            continue
        # drum & bass modern
        if style == "noir":  # dentuman sinematik + detak halus
            dry.add(kick(), b * bar, 0.9)
            wet.add(kick(), b * bar, 0.5)
            for st in range(0, 16, 2):
                dry.add(hat(), when(b, st), 0.06 + 0.03 * (st % 4 == 0), 0.3)
            if b % 2 == 1:
                wet.add(rim(), when(b, 12), 0.18)
            continue
        if style == "lounge":  # deep house mewah untuk event & perayaan
            for st in (0, 4, 8, 12):
                dry.add(kick(), when(b, st), 0.8)
            for st in (4, 12):
                dry.add(rim(), when(b, st), 0.26)
                wet.add(rim(), when(b, st), 0.12)
            for st in (2, 6, 10, 14):
                dry.add(noise_hit(0.22, 6000, 15000, 14) * 0.5, when(b, st), 0.22, 0.2)
            for st in range(16):
                dry.add(shaker(), when(b, st), 0.3 + 0.2 * (st % 2), -0.3)
            f = midi(ch["root"])
            for st in (2, 6, 10, 14):
                dry.add(bass(f, s16 * 1.6), when(b, st), 0.32)
            continue
        if style == "calm":
            kicks, rims, hats = [0, 10], [8], [2, 6, 10, 14]
        elif style == "warm":
            kicks, rims, hats = [0, 7, 10], [4, 12], list(range(0, 16, 2))
        else:
            kicks, rims, hats = [0, 4, 8, 12], [4, 12], [2, 6, 10, 14]
        for st in kicks:
            dry.add(kick(), when(b, st), 0.75)
        for st in rims:
            dry.add(rim(), when(b, st), 0.22)
            wet.add(rim(), when(b, st), 0.10)
        for st in hats:
            dry.add(hat(), when(b, st), 0.18 + 0.05 * rng.random(), 0.25)
        if style != "calm":
            for st in range(1, 16, 2):
                dry.add(shaker(), when(b, st), 0.5, -0.3)
        f = midi(ch["root"])
        bsteps = [0, 6, 10] if style != "calm" else [0, 8]
        for i, st in enumerate(bsteps):
            nxt = (bsteps[i + 1] if i + 1 < len(bsteps) else 16) - st
            dry.add(bass(f * (2 if (style == "groove" and st == 10) else 1), nxt * s16 * 0.95), when(b, st), 0.30)

    # akhir: gong penutup
    end = nbars * bar
    wet.add(gong(), end - bar, 0.6)
    dry.add(gong(), end - bar, 0.3)

    mix = dry.x + reverb(wet.x) * 1.4 + wet.x * 0.4
    b, a = sg.butter(2, 30 / (SR / 2), "high")
    mix = sg.lfilter(b, a, mix, axis=0)[: int((end + 3) * SR)]
    fade = np.ones(len(mix))
    fl = int(3 * SR)
    fade[-fl:] = np.linspace(1, 0, fl)
    mix *= fade[:, None]
    mix /= np.abs(mix).max()
    mix = np.tanh(1.5 * mix) / np.tanh(1.5) * 0.9

    os.makedirs("aset/musik", exist_ok=True)
    wav = f"aset/musik/{name}.wav"
    from scipy.io import wavfile
    wavfile.write(wav, SR, (mix * 32767).astype(np.int16))
    out = f"aset/musik/{name}.m4a"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", wav, "-af", "loudnorm=I=-14:TP=-1.5",
                    "-ar", "44100", "-c:a", "aac", "-b:a", "192k", out], check=True)
    os.remove(wav)
    print(f"{out}  ({bpm} BPM, {len(mix)/SR:.0f} s)")


TRACKS = {
    "calm": dict(bpm=80),                 # close-up / plating / promo elegan
    "groove": dict(bpm=104),              # proses dapur / behind the scenes
    "warm": dict(bpm=90, swing=0.35),     # suasana, tamu, staf
    "noir": dict(bpm=68),                 # sinematik gelap & mewah: signature dish, teaser
    "lounge": dict(bpm=118),              # deep house: event, perayaan, malam ramai
}

if __name__ == "__main__":
    import sys
    for name in (sys.argv[1:] or TRACKS):
        song(f"kayumanis_{name}", style=name, **TRACKS[name])
