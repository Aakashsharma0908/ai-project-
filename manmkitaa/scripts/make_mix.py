#!/usr/bin/env python3
"""v2 soundtrack -> audio/mix_v2.wav (stereo 48k, -16 LUFS, -1.5 dBTP).

  VO      audio/vo_divine_B.wav (centred)
  Music   "Bloom and Decay" (poetri), nominal -28 LUFS, -5 dB under speech,
          +2 dB in pauses; carries through the outro, then fades out
  Drone   tanpura shifted C -> Bb to sit in the track's key, ~-37 LUFS
  SFX     temple bell: soft at the logo intro, fuller at Krishna's reveal

  python3 scripts/make_mix.py
"""
import json, os, re, subprocess
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
SR = 48000
cfg = json.load(open("build/edl.json"))          # written by build_edit.py --plan
TOTAL = cfg["total"]                              # incl. outro
VIDEO_END = cfg["end"]
INTRO_T, REVEAL_T = cfg["intro_logo_t"], cfg["shots"][10]["start"]
tm = json.load(open("audio/timings.json"))["lines"]
N = int(TOTAL * SR)
t = np.arange(N) / SR


def load(path, extra=""):
    af = f"aresample={SR},aformat=channel_layouts=stereo" + ("," + extra if extra else "")
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-af", af, "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64)


def lufs(x):
    p = subprocess.run(["ffmpeg", "-nostats", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-",
                        "-af", "ebur128=peak=true", "-f", "null", "-"],
                       input=x.astype(np.float32).tobytes(), capture_output=True)
    e = p.stderr.decode()
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", e)[-1]), float(re.findall(r"Peak:\s+(-?[\d.]+)", e)[-1])


def fit(x):
    out = np.zeros((N, 2)); out[: min(N, len(x))] = x[:N]; return out


def place(x, at, gain_db):
    out = np.zeros((N, 2)); i = int(at * SR); j = min(N, i + len(x))
    out[i:j] = x[: j - i] * 10 ** (gain_db / 20); return out


def smooth(env, sec):
    k = max(1, int(sec * SR))
    return np.convolve(np.pad(env, k, mode="edge"), np.ones(k) / k, "same")[k:-k]


def to_level(x, target, ref=None):
    """gain x so that `ref` (a representative slice) measures `target` LUFS"""
    return x * 10 ** ((target - lufs(x if ref is None else ref)[0]) / 20)


vo = fit(load("audio/vo_divine_B.wav"))

# MUSIC=bloom (v2) | bansuri (v3, default) | tarana
TRACKS = {  # file, start offset (s), tanpura pitch ratio or None
    "bloom":   ("raw/audio/bloom_and_decay_poetri.mp3", 0.0, 0.8909),   # Bb major; tanpura C->Bb
    "bansuri": ("raw/audio/bansuri_flute_poshpony.mp3", 0.0, None),     # E minor, solo flute
    "tarana":  ("raw/audio/tarana_raga_boopul.mp3", 0.0, 1.0),          # F major
}
CHOICE = os.environ.get("MUSIC", "bansuri")
OUTWAV = os.environ.get("OUTWAV", "audio/mix_v3.wav")
mfile, moff, tshift = TRACKS[CHOICE]
music = load(mfile)[int(moff * SR):]
music = to_level(music, -28.0, ref=music[: int(TOTAL * SR)])
music = fit(music)

if tshift:
    drone = load("raw/audio/tanpura_sankalp.wav", f"rubberband=pitch={tshift}:pitchq=quality")
    drone = to_level(fit(drone[5 * SR:]), -37.0)
else:                                  # the bansuri track carries its own drone
    drone = np.zeros((N, 2))

bell = load("raw/audio/bell_daitokuji_nahmandub.wav")
bell_intro = place(bell, INTRO_T - 0.05, 0)
bell_reveal = place(bell, REVEAL_T - 0.09, 0)
bell_intro = to_level(bell_intro, -40.0, ref=bell_intro[int(INTRO_T * SR): int((INTRO_T + 7) * SR)])
bell_reveal = to_level(bell_reveal, -33.0, ref=bell_reveal[int(REVEAL_T * SR): int((REVEAL_T + 7) * SR)])

# ducking: -5 dB under speech, +2 dB in pauses (music and drone)
duck = np.full(N, 2.0)
for ln in tm:
    duck[int((ln["start"] - 0.25) * SR): int((ln["end"] + 0.15) * SR)] = -5.0
duck = smooth(duck, 0.35)
# outro: music lifts slightly, then fades out over the last 3.5s
duck[t >= VIDEO_END] = 3.0
duck = smooth(duck, 0.8)
fade = np.clip((TOTAL - t) / 3.5, 0, 1)
g = 10 ** (duck / 20) * fade
drone_g = g * np.clip(t / 3.0, 0, 1)

mix = vo + music * g[:, None] + drone * drone_g[:, None] + bell_intro + bell_reveal
I, peak = lufs(mix)
mix *= 10 ** ((-16.0 - I) / 20)
# gentle peak safety: soft knee from -5 dBFS, ceiling -2 dBFS (true peak lands under -1.5)
knee, ceil = 10 ** (-5 / 20), 10 ** (-2 / 20)
a = np.abs(mix); over = a > knee
mix[over] = np.sign(mix[over]) * (knee + (ceil - knee) * np.tanh((a[over] - knee) / (ceil - knee)))
mix = np.clip(mix, -0.98, 0.98)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-",
                "-c:a", "pcm_s24le", OUTWAV], input=mix.astype(np.float32).tobytes(), check=True)
I2, P2 = lufs(mix)
print(f"{OUTWAV} [{CHOICE}]  {TOTAL:.2f}s  {I2:.1f} LUFS  peak {P2:.1f} dBFS")
