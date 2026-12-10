#!/usr/bin/env python3
"""Genera basi musicali "epiche" originali (libere da diritti) per i reel di Freesbee.

Uso: python generator/music_synth.py         -> crea generator/music/epic_01.m4a … epic_06.m4a

Ogni traccia (~48 s): intro con pad e tamburi lontani, crescendo con archi in staccato,
riser e colpo, parte piena con ottoni, taiko e cori sintetici. Tonalità, tempo, giro di
accordi e ritmo cambiano da traccia a traccia. Tutto è sintetizzato da zero (numpy/scipy).
"""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, fftconvolve, sosfilt

SR = 44100
OUT = Path(__file__).resolve().parent / "music"
MINOR = [0, 2, 3, 5, 7, 8, 10]

TRACKS = [  # (nome, nota base MIDI, bpm, giro (gradi della scala minore), ritmo taiko 16 passi, ostinato, seme)
    ("epic_01", 50, 100, [0, 5, 2, 6], "x...x.x.x...x.xx", [0, 12, 7, 12], 1),   # Re minore
    ("epic_02", 45, 92,  [0, 5, 3, 4], "x..x..x.x..x.x..", [0, 7, 12, 7], 2),    # La minore
    ("epic_03", 52, 108, [0, 3, 5, 4], "x.x.x...x.x.xxxx", [0, 12, 3, 7], 3),    # Mi minore
    ("epic_04", 48, 96,  [0, 6, 5, 4], "x...x..xx...x...", [0, 7, 3, 7], 4),     # Do minore
    ("epic_05", 47, 104, [0, 5, 6, 4], "x.xxx...x.xxx.x.", [0, 12, 7, 3], 5),    # Si minore
    ("epic_06", 53, 88,  [5, 6, 0, 0], "x.....x.x.....x.", [0, 7, 12, 15], 6),   # Fa minore
]


def hz(m: float) -> float:
    return 440.0 * 2 ** ((m - 69) / 12)


def lp(x, f, order=2):
    return sosfilt(butter(order, f, "low", fs=SR, output="sos"), x)


def hp(x, f, order=2):
    return sosfilt(butter(order, f, "high", fs=SR, output="sos"), x)


def saw(f, n, phase=0.0):
    t = np.arange(n) / SR
    return 2 * np.mod(f * t + phase, 1.0) - 1


def env_adsr(n, a, r):
    e = np.ones(n)
    na, nr = int(a * SR), int(r * SR)
    if na:
        e[:na] = np.linspace(0, 1, na)
    if nr:
        e[-nr:] *= np.linspace(1, 0, nr)
    return e


def add(buf, sig, start):
    s = int(start * SR)
    if s >= len(buf):
        return
    e = min(len(buf), s + len(sig))
    buf[s:e] += sig[: e - s]


def chord_notes(root, degree):
    sc = [root + MINOR[(degree + k) % 7] + 12 * ((degree + k) // 7) for k in (0, 2, 4)]
    return sc


def pad(notes, dur, rng, bright=2200):
    n = int(dur * SR)
    x = np.zeros(n)
    for m in notes:
        for det in (-0.12, 0.0, 0.11):
            x += saw(hz(m + det), n, rng.random())
    x = lp(x, bright) * env_adsr(n, min(0.6, dur / 3), min(0.6, dur / 3))
    return x / (len(notes) * 3)


def brass(notes, dur, rng):
    n = int(dur * SR)
    x = np.zeros(n)
    for m in notes:
        for det in (-0.06, 0.07):
            x += saw(hz(m + det), n, rng.random())
    sw = np.linspace(0.25, 1.0, n) ** 0.6  # apertura del filtro "a fiato"
    x = lp(x, 700) * 0.6 + lp(x, 2200) * 0.4 * sw
    return x * env_adsr(n, 0.12, 0.25) / (len(notes) * 2)


def pluck(m, dur):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = saw(hz(m), n) * 0.7 + np.sign(np.sin(2 * np.pi * hz(m) * t)) * 0.3
    return lp(x, 3200) * np.exp(-t / 0.11) * env_adsr(n, 0.004, 0.02)


def taiko(rng, pitch=1.0, dur=0.9):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = (55 + 90 * np.exp(-t / 0.04)) * pitch
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.28)
    skin = lp(rng.standard_normal(n), 900) * np.exp(-t / 0.03) * 0.5
    return np.tanh((body + skin) * 1.6)


def snare(rng, dur=0.35):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = hp(lp(rng.standard_normal(n), 6000), 900) * np.exp(-t / 0.09)
    return x + np.sin(2 * np.pi * 190 * t) * np.exp(-t / 0.05) * 0.4


def riser(rng, dur):
    n = int(dur * SR)
    t = np.linspace(0, 1, n)
    x = hp(lp(rng.standard_normal(n), 2000 + 6000 * 0.5), 1200) * t ** 4
    return x * 0.12


def boom(dur=2.5):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 30 + 70 * np.exp(-t / 0.15)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.9)


def reverb(x, rng, secs=2.4, mix=0.22):
    n = int(secs * SR)
    ir = rng.standard_normal(n) * np.exp(-np.arange(n) / SR / (secs / 6))
    ir = lp(ir, 5000)
    wet = fftconvolve(x, ir)[: len(x)]
    wet /= np.max(np.abs(wet)) + 1e-9
    return x * (1 - mix) + wet * mix * np.max(np.abs(x))


def track(root, bpm, prog, pattern, osti, seed):
    rng = np.random.default_rng(seed)
    beat = 60 / bpm
    bar = beat * 4
    intro, build, full, outro = 2, 6, 8, 2
    bars = intro + build + full + outro
    total = bars * bar + 3
    n = int(total * SR)
    L = {k: np.zeros(n) for k in ("pad", "osti", "brass", "drum", "fx", "bass")}

    for b in range(bars):
        t0 = b * bar
        deg = prog[b % len(prog)]
        ch = chord_notes(root, deg)
        sect = "intro" if b < intro else "build" if b < intro + build else "full" if b < intro + build + full else "outro"
        prog_in_build = (b - intro) / max(1, build - 1) if sect == "build" else 1.0

        # Pad (archi lunghi) sempre, più aperto nella parte piena
        add(L["pad"], pad([m + 12 for m in ch] + [ch[0] + 24], bar + 0.4, rng,
                          1400 if sect in ("intro", "outro") else 2600), t0)
        # Basso
        if sect != "intro":
            nb = int(bar * SR)
            tb = np.arange(nb) / SR
            bs = lp(saw(hz(ch[0] - 12), nb), 260) * env_adsr(nb, 0.02, 0.2)
            add(L["bass"], bs * (0.5 if sect == "build" else 0.8), t0)
        # Ostinato di archi in staccato (sedicesimi)
        if sect in ("build", "full"):
            step = beat / 4
            for k in range(16):
                m = ch[0] + 12 + osti[k % len(osti)]
                vel = (0.35 + 0.5 * prog_in_build) if sect == "build" else 0.9
                add(L["osti"], pluck(m, step * 0.9) * vel, t0 + k * step)
        # Ottoni nella parte piena: accordo a due battute
        if sect == "full" and (b - intro - build) % 2 == 0:
            add(L["brass"], brass([ch[0], ch[0] + 7, ch[0] + 12], bar * 2 - 0.1, rng), t0)
        # Tamburi
        step = beat / 4
        if sect == "intro":
            for k in (0, 8):
                add(L["drum"], taiko(rng, 0.8) * 0.35, t0 + k * step)
        elif sect == "build":
            for k, c in enumerate(pattern):
                if c == "x" and (k % 4 == 0 or prog_in_build > 0.4):
                    add(L["drum"], taiko(rng, 1.0 + 0.05 * (k % 3)) * (0.4 + 0.5 * prog_in_build), t0 + k * step)
        elif sect == "full":
            for k, c in enumerate(pattern):
                if c == "x":
                    add(L["drum"], taiko(rng, 1.0 + 0.06 * (k % 3)), t0 + k * step)
            for k in (4, 12):
                add(L["drum"], snare(rng) * 0.55, t0 + k * step)
            if b == bars - outro - 1:  # rullata finale
                for k in range(8, 16):
                    add(L["drum"], taiko(rng, 1.3) * (0.4 + k / 20), t0 + k * step)
        else:
            if b == bars - outro:
                add(L["drum"], taiko(rng, 0.9), t0)

    # Riser + colpo all'ingresso della parte piena, e uno piccolo dopo l'intro
    t_full = (intro + build) * bar
    add(L["fx"], riser(rng, bar * 2), t_full - bar * 2)
    add(L["fx"], boom() * 1.1, t_full)
    add(L["fx"], riser(rng, bar) * 0.5, intro * bar - bar)
    add(L["fx"], boom() * 0.6, intro * bar)
    add(L["fx"], boom() * 0.9, (bars - outro) * bar)

    mix = (L["pad"] * 0.55 + L["bass"] * 0.7 + L["osti"] * 0.33 + L["brass"] * 0.55
           + L["drum"] * 0.55 + L["fx"] * 0.5)
    mix = reverb(mix, rng)
    # Stereo: leggero allargamento con ritardo sugli archi
    d = int(0.012 * SR)
    side = np.concatenate([np.zeros(d), (L["pad"] * 0.2 + L["osti"] * 0.12)[:-d]])
    left, right = mix + side * 0.5, mix - side * 0.5
    st = np.stack([left, right], 1)
    st /= np.max(np.abs(st)) + 1e-9
    st = np.tanh(st * 1.1) / np.tanh(1.1)
    fade = int(2.5 * SR)
    st[-fade:] *= np.linspace(1, 0, fade)[:, None]
    return (st * 0.89).astype(np.float32)


def main() -> None:
    OUT.mkdir(exist_ok=True)
    tmp = Path(tempfile.mkdtemp())
    for name, root, bpm, prog, pat, osti, seed in TRACKS:
        audio = track(root, bpm, prog, pat, osti, seed)
        wav = tmp / f"{name}.wav"
        sf.write(wav, audio, SR)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-af", "loudnorm=I=-16:TP=-1.5",
                        "-c:a", "aac", "-b:a", "160k", str(OUT / f"{name}.m4a")], check=True)
        print(name, f"{len(audio) / SR:.1f}s")


if __name__ == "__main__":
    main()
