#!/usr/bin/env python3
"""Placeholder music bed: soft tanpura-style drone + warm pad in D, with the
director's ducking baked in (nominal -28 LUFS, -5 dB under speech, +2 dB in
pauses, fade in at the top). Swap for a real bansuri track later: only the
ducking envelope needs reusing.

  python3 scripts/make_music.py
"""
import json, os, subprocess, re
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
SR = 48000
rng = np.random.default_rng(7)
tm = json.load(open("audio/timings.json"))["lines"]
END = tm[-1]["end"] + 3.0
N = int((END + 0.5) * SR)
t = np.arange(N) / SR

D3 = 146.83
NOTES = [D3 * 1.5 / 2, D3, D3, D3 / 2]          # Pa(low)  Sa  Sa  Sa(low)


def pluck(f0, dur):
    n = int(dur * SR); tt = np.arange(n) / SR
    sig = np.zeros(n)
    for h in range(1, 18):
        # jawari-like buzz: upper partials bloom slightly after the attack
        bloom = 1 - np.exp(-tt * (0.6 + 0.15 * h))
        env = np.exp(-tt / (3.2 - 0.12 * h)) * (bloom if h > 3 else 1)
        amp = 1 / h ** 1.1
        det = 1 + rng.normal(0, 0.0004)
        sig += amp * env * np.sin(2 * np.pi * f0 * h * det * tt + rng.uniform(0, 6.28))
    attack = np.minimum(tt / 0.02, 1)
    return sig * attack


L = np.zeros(N); R = np.zeros(N)
cycle, step = 4.8, 1.2
pos, k = 0.0, 0
while pos < END:
    p = pluck(NOTES[k % 4], 6.0) * 0.22
    i = int(pos * SR); j = min(N, i + len(p))
    pan = [0.35, 0.5, 0.6, 0.45][k % 4]
    L[i:j] += p[: j - i] * (1 - pan); R[i:j] += p[: j - i] * pan
    pos += step; k += 1

# warm pad: D3/A3/D4 sines, slow detune + breathing LFO
pad = np.zeros(N)
for f, a in [(D3, 0.5), (D3 * 1.5, 0.28), (D3 * 2, 0.22), (D3 / 2, 0.35)]:
    for det in (-0.6, 0.6):
        pad += a * np.sin(2 * np.pi * (f + det) * t + rng.uniform(0, 6.28))
pad *= 0.55 + 0.45 * np.sin(2 * np.pi * t / 11.0) ** 2
L += pad * 0.08; R += pad * 0.08

# soft "air": low-passed noise
air = np.convolve(rng.normal(0, 1, N), np.ones(400) / 400, mode="same")
L += air * 0.03; R += np.roll(air, 2000) * 0.03

# reverb: exponential-decay noise IR, 3s
irn = int(3.0 * SR); it = np.arange(irn) / SR
ir = rng.normal(0, 1, irn) * np.exp(-it / 0.9); ir /= np.abs(ir).sum() ** 0.5 * 40
def verb(x): return 0.65 * x + np.fft.irfft(np.fft.rfft(x, N + irn) * np.fft.rfft(ir, N + irn))[:N]
L, R = verb(L), verb(R)

st = np.stack([L, R], 1)
st /= np.abs(st).max() * 1.05


def write(path, x):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2",
                    "-i", "-", path], input=x.astype(np.float32).tobytes(), check=True)


def lufs(path):
    o = subprocess.run(["ffmpeg", "-nostats", "-i", path, "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", o)[-1])


os.makedirs("build", exist_ok=True)
write("build/music_raw.wav", st)
gain_db = -28.0 - lufs("build/music_raw.wav")

# ducking envelope (dB): -5 under speech, +2 in pauses, smoothed 0.35s
env = np.full(N, 2.0)
for ln in tm:
    a, b = int((ln["start"] - 0.25) * SR), int((ln["end"] + 0.15) * SR)
    env[a:b] = -5.0
k = int(0.35 * SR); env = np.convolve(np.pad(env, k, mode="edge"), np.ones(k) / k, "same")[k:-k]
lin = 10 ** ((env + gain_db) / 20)
lin *= np.minimum(t / 2.0, 1)                     # 2s fade-in under the first line
write("audio/music_bed.wav", st * lin[:, None])
print(f"bed gain {gain_db:+.1f} dB -> nominal -28 LUFS; bed measures {lufs('audio/music_bed.wav'):.1f} LUFS")
