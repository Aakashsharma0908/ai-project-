#!/usr/bin/env python3
"""Samatva, final divine edit.

  RES=1080 python3 scripts/final.py      # preview  -> Samatva_final_preview_1080p.mp4
  RES=2160 python3 scripts/final.py      # master   -> Samatva_final_4K.mp4

Stages: voice -> timeline -> captions -> overlay (particles / reveal glow / breath ring)
        -> soundtrack -> shots -> compose.  Shots are cached by their parameters.

Voice: lines 1-13 come from the v1 ElevenLabs take (audio/vo_clean.wav); the breath + ending
come from the v2 take Part 4 (raw/vo2/part4.mp3). When v2 Parts 1-3 arrive, add them to
SEGMENTS and the timeline follows.
"""
import json, os, re, subprocess, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
RES = int(os.environ.get("RES", "1080"))
W, H = (3840, 2160) if RES == 2160 else (1920, 1080)
FPS, SR = 24, 48000
OUT = os.environ.get("OUT", "Samatva_final_4K.mp4" if RES == 2160 else "Samatva_final_preview_1080p.mp4")
B = "build/final"
os.makedirs(B, exist_ok=True)


def run(cmd, **kw):
    return subprocess.run(cmd, check=True, **kw)


def ff(*args, **kw):
    return run(["ffmpeg", "-v", "error", "-y", *args], **kw)


# ----------------------------------------------------------------------------- voice
TM = json.load(open("audio/timings.json"))["lines"]           # line times in vo_clean.wav
RAW_START = [53.03, 58.15, 63.85, 69.71, 74.76, 78.85, 83.88, 88.20, 92.71, 97.19,
             103.46, 109.48, 114.00, 121.23]                    # same lines in the raw v1 file
# {g}..{/g} = gold word.  (text, raw-file split point after this chunk or None)
OLD_TEXT = {
    1: [("सच बताऊं? तुम उस इंसान से नहीं थके हो,\\Nजो तुम्हें छोड़कर गया।", None)],
    2: [("तुम उससे थके हो...\\Nजिससे तुमने बिना कहे {g}हज़ार उम्मीदें{/g} जोड़ ली थीं।", None)],
    3: [("कभी-कभी तुम सब कुछ ठीक करने की कोशिश करते हो,", 66.60), ("और फिर भी चीज़ें बिखर जाती हैं।", None)],
    4: [("मन भारी हो जाता है।", 70.89), ("लगता है जैसे गलती तुम्हारी ही थी।", None)],
    5: [("पर एक बार रुककर सोचो...", 76.14), ("क्या दुनिया सच में बिगड़ी है?", None)],
    6: [("या फिर सिर्फ़ वो तस्वीर टूटी है,\\Nजो तुमने अपने मन में बना रखी थी?", None)],
    7: [("मैं तुमसे ये नहीं कह रहा कि प्यार मत करो,\\Nया किसी से जुड़ो मत।", None)],
    8: [("खुलकर जियो। पूरी मेहनत करो।\\Nदिल से अपना काम करो।", None)],
    9: [("बस हर नतीजे को...\\Nअपने {g}चैन की शर्त{/g} मत बनाओ।", None)],
    10: [("जो चीज़ जैसी है, जब तुम उसे वैसे ही मान लेते हो...\\Nतो फिर कुछ तुम्हें हरा नहीं पाता।", None)],
    11: [("अच्छा समय आएगा, तुम मुस्कुराओगे।", 105.73), ("बुरा समय आएगा, थोड़ा ठहर जाओगे।", None)],
    12: [("बस इतना ही {g}समत्व{/g} है...", 111.03), ("किसी भी हाल में खुद को न खोना।", None)],
    13: [("सब कुछ अपने हाथ में रखने की ज़िद छोड़ दो।", 116.49),
         ("जो तुम्हारा है, वो शांत रहकर भी तुम्हारे पास ही रहेगा।", None)],
}
# Part 4 (v2 take): spoken spans in raw/vo2/part4.mp3, from silencedetect -40 dB
P4 = {"p4a": (0.00, 3.09, "अभी... बस एक {g}गहरी सांस{/g} लो।"),
      "p4b": (3.80, 4.46, "थोड़ा रोको..."),
      "p4c": (5.24, 5.81, "और छोड़ दो।"),
      "p4d": (6.64, 10.47, "बारिश अब भी हो रही है...\\Nपर अब वो शोर नहीं लगती।"),
      "p4e": (11.07, 12.04, "{g}मैं यहीं हूँ।{/g}")}
LEAD, TAIL = 0.06, 0.7     # keep 60 ms before a line, 0.7 s of reverb after it

# sequence: (id, gap before, voice fx).  INTRO is the book (visual only, 5.5 s).
SEQ = [("o1", 0.6, "intimate"), ("o2", 1.5, "intimate"), ("INTRO", 1.2, None),
       ("o3", 0.9, "intimate"), ("o4", 1.5, "intimate"), ("o5", 2.0, "intimate"),
       ("o6", 1.5, "intimate"), ("o7", 2.0, "intimate"), ("o8", 1.5, "intimate"),
       ("o9", 1.5, "intimate"), ("o10", 2.0, "intimate"),
       ("o11", 3.0, "divine"), ("o12", 1.5, "divine"), ("o13", 2.0, "divine"),
       ("p4a", 2.2, "divine"), ("p4b", 4.5, "divine"), ("p4c", 3.0, "divine"),
       ("p4d", 3.4, "intimate"), ("p4e", 1.8, "whisper")]
INTRO_LEN, OUTRO_TAIL = 5.5, 7.8
FX_WET = {"intimate": 0.10, "divine": 0.28, "whisper": 0.40}


def voice_fx(src, dst, wet, pre=""):
    """pitch -1 st (formants kept), warm EQ, hall reverb at `wet`"""
    if not os.path.exists("build/hall_ir.wav"):
        run(["python3", "-I", "scripts/make_hall_ir.py"])
    eq = "equalizer=f=180:t=q:w=0.8:g=2.5,equalizer=f=3200:t=q:w=1.2:g=-1.8,highshelf=f=9500:g=1.5"
    ff("-i", src, "-i", "build/hall_ir.wav", "-filter_complex",
       f"[0:a]{pre}aresample={SR},rubberband=pitch=0.944:formant=preserved:pitchq=quality,{eq},"
       f"aformat=channel_layouts=stereo,asplit[d][dd];[d][1:a]afir=dry=10:wet=10[w];"
       f"[w]volume={wet}[wv];[dd][wv]amix=inputs=2:normalize=0[o]", "-map", "[o]", "-ar", str(SR), dst)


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


def write_wav(path, x, codec="pcm_s24le"):
    ff("-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", codec, path,
       input=x.astype(np.float32).tobytes())


def stage_voice():
    """cut every segment from its fx-processed source -> dict id -> (audio, spoken_len, text chunks)"""
    srcs = {}
    for fx, wet in FX_WET.items():
        p = f"{B}/vo1_{fx}.wav"
        if not os.path.exists(p):
            voice_fx("audio/vo_clean.wav", p, wet)
        srcs[("old", fx)] = load(p)
        p = f"{B}/vo2p4_{fx}.wav"
        if not os.path.exists(p):
            voice_fx("raw/vo2/part4.mp3", p, wet, pre="highpass=f=80,deesser=i=0.4,")
        srcs[("p4", fx)] = load(p)
    # match the v2 take's loudness to v1 (same fx)
    ref = lufs(srcs[("old", "divine")])[0]
    for fx in FX_WET:
        g = 10 ** ((ref - lufs(srcs[("p4", "divine")])[0]) / 20)
        srcs[("p4", fx)] = srcs[("p4", fx)] * g
    segs = {}
    for sid, _, fx in SEQ:
        if sid == "INTRO":
            continue
        if sid.startswith("o"):
            i = int(sid[1:]) - 1
            a, b = TM[i]["start"], TM[i]["end"]
            chunks = [(t, None if s is None else s - RAW_START[i]) for t, s in OLD_TEXT[i + 1]]
            x = srcs[("old", fx)]
        else:
            a, b, txt = P4[sid]
            chunks = [(txt, None)]
            x = srcs[("p4", fx)]
        s0, s1 = int((a - LEAD) * SR), int((b + TAIL) * SR)
        seg = x[max(0, s0): s1].copy()
        n = len(seg); fade = int(0.45 * SR)
        seg[-fade:] *= np.linspace(1, 0, fade)[:, None]
        seg[: int(0.01 * SR)] *= np.linspace(0, 1, int(0.01 * SR))[:, None]
        segs[sid] = dict(audio=seg, spoken=b - a, chunks=chunks)
    return segs


# ----------------------------------------------------------------------------- timeline
def stage_timeline(segs):
    t, ev = 0.0, {}
    for sid, gap, fx in SEQ:
        t += gap
        d = INTRO_LEN if sid == "INTRO" else segs[sid]["spoken"]
        ev[sid] = dict(start=round(t, 3), end=round(t + d, 3), fx=fx)
        t += d
    end = ev["p4e"]["end"] + OUTRO_TAIL
    return ev, round(end, 3)


# shots: (covers events, clip, src_in, src_max, grade, bloom, motion, dissolve_in, anchor)
#   anchor = source time that lines up with the start of the first covered event
SHOTS = [
    (["o1"], "man_rain_window_night", 0.0, 8.04, "indigo", 0, None, 0.0, None),
    (["o2"], "rain_glass", 0.0, 5.4, "indigo", 0, None, 1.0, None),
    (["INTRO"], "intro_book_light", 0.0, 10.0, "book", 0.15, None, 0.8, 0.8),
    (["o3"], "sand_fingers", 0.0, 8.04, "cool", 0, None, 1.0, None),
    (["o4"], "man_dark_room_palm", 0.0, 8.04, "cool", 0, None, 1.0, None),
    (["o5"], "man_balcony_dusk_city", 0.0, 8.04, "cool", 0, None, 1.0, None),
    (["o6"], "ripple_bowl", 2.0, 10.0, "indigo", 0, None, 1.0, None),
    (["o7"], "rain_glass", 5.4, 10.0, "indigo", 0, None, 1.0, None),
    (["o8"], "man_window_dust", 0.0, 8.04, "cool", 0, None, 1.0, None),
    (["o9"], "man_balcony_hand_open", 0.0, 8.04, "cooler", 0, None, 1.0, None),
    (["o10"], "lake_horizon_sunrise", 0.0, 10.0, "indigo", 0, None, 1.0, None),
    (["o11"], "krishna_ghat_medium", 0.0, 10.0, "krishna", 0.22, ("zoom", 1.00, 1.05), 1.5, None),
    (["o12"], "krishna_closeup", 0.0, 10.0, "krishna", 0.22, ("zoom", 1.00, 1.04), 1.0, None),
    (["o13"], "krishna_flute", 0.0, 10.0, "krishna", 0.22, None, 1.0, None),
    (["p4a", "p4b", "p4c"], "krishna_mist_fade", 1.4, 8.6, "krishna", 0.22, ("zoom", 1.04, 1.00), 1.5, None),
    (["p4d"], "man_rain_window_night", 0.4, 8.04, "calm", 0, None, 1.2, None),
    (["p4e"], "outro_krishna_ghat_walk", 0.0, 10.0, "krishna", 0.22, None, 1.5, 0.3),
]

GRADES = {
    "indigo": "colorbalance=rs=-0.04:bs=0.06:rm=-0.02:bm=0.03:rh=0.02:bh=-0.01,"
              "eq=saturation=0.95:gamma=0.97,curves=all='0/0 0.75/0.70 1/0.92'",
    "cool": "colorbalance=rs=-0.12:gs=-0.03:bs=0.14:rm=-0.08:gm=-0.02:bm=0.10:rh=0.03:bh=-0.04,"
            "eq=brightness=-0.04:saturation=0.82:gamma=0.88,curves=all='0/0 0.5/0.42 1/0.85'",
    "cooler": "colorbalance=rs=-0.16:gs=-0.04:bs=0.18:rm=-0.11:gm=-0.03:bm=0.13:rh=0.0:bh=-0.02,"
              "eq=brightness=-0.06:saturation=0.74:gamma=0.84,curves=all='0/0 0.5/0.40 1/0.82'",
    "calm": "colorbalance=rs=-0.02:bs=0.04:rh=0.04:gh=0.02:bh=-0.03,"
            "eq=brightness=0.02:saturation=0.92:gamma=1.04,curves=all='0/0 0.75/0.72 1/0.94'",
    "krishna": "curves=all='0/0 0.8/0.77 1/0.94'",
    "book": "colorbalance=rs=-0.03:bs=0.05,curves=all='0/0 0.8/0.76 1/0.93'",
}


def plan_shots(ev, end):
    order = [s[0] for s in SHOTS]
    out = []
    for k, (cov, clip, a, bmax, grade, bloom, motion, dis, anchor) in enumerate(SHOTS):
        first, last = ev[cov[0]], ev[cov[-1]]
        b0 = 0.0 if k == 0 else (ev[order[k - 1][-1]]["end"] + first["start"]) / 2
        b1 = end if k == len(SHOTS) - 1 else (last["end"] + ev[order[k + 1][0]]["start"]) / 2
        dis_next = 0.0 if k == len(SHOTS) - 1 else SHOTS[k + 1][7]
        vis0 = b0 - dis / 2
        length = (b1 - b0) + dis / 2 + dis_next / 2
        if anchor is not None:
            a = max(0.0, anchor - (first["start"] - vis0))
        span = bmax - a
        speed = min(1.0, span / length)
        if speed == 1.0 and anchor is None:
            a += (span - length) / 2
        out.append(dict(n=k + 1, clip=clip, src_in=round(a, 3), speed=round(speed, 3), len=round(length, 3),
                        start=round(vis0, 3), dissolve_in=dis, grade=grade, bloom=bloom, motion=motion,
                        events=cov))
    return out


def shot_by(shots, clip):
    return next(s for s in shots if s["clip"] == clip)


# ----------------------------------------------------------------------------- captions
def gold(t):
    return t.replace("{g}", "{\\c&H5CB8E0&}").replace("{/g}", "{\\c&HD5E8F2&}")


def stage_captions(segs, ev, end):
    def ts(s):
        h, s = divmod(max(0, s), 3600); m, s = divmod(s, 60)
        return f"{int(h)}:{int(m):02d}:{s:05.2f}"
    events = []
    for sid, _, _ in SEQ:
        if sid == "INTRO":
            continue
        e, chunks = ev[sid], segs[sid]["chunks"]
        t0 = e["start"] - 0.1
        for txt, split in chunks:
            if split is not None:
                events.append((t0, e["start"] + split + 0.2, txt)); t0 = e["start"] + split + 0.45
            else:
                t1 = e["end"] + 0.5
                if sid in ("p4a", "p4b"):          # breath: keep the cue up through the silence
                    nxt = {"p4a": "p4b", "p4b": "p4c"}[sid]
                    t1 = ev[nxt]["start"] - 0.25
                events.append((t0, t1, txt))
    ass = ("[Script Info]\nScriptType: v4.00+\nPlayResX: 1920\nPlayResY: 1080\nWrapStyle: 2\n"
           "ScaledBorderAndShadow: yes\n\n[V4+ Styles]\n"
           "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
           "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, "
           "Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
           "Style: Cap,Noto Sans Devanagari,46,&H00D5E8F2,&H00D5E8F2,&H00000000,&H96000000,0,0,0,0,100,100,"
           "0,0,1,0.6,2.2,2,160,160,78,1\n"
           "Style: Brand,Noto Serif Devanagari,60,&H005CB8E0,&H005CB8E0,&H00000000,&H96000000,1,0,0,0,100,100,"
           "0,0,1,0,2,5,0,0,0,1\n"
           "Style: Sub,Noto Sans Devanagari,36,&H00D5E8F2,&H00D5E8F2,&H00000000,&H96000000,0,0,0,0,100,100,"
           "0,0,1,0,2,5,0,0,0,1\n\n[Events]\n"
           "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
    for a, b, t in events:
        ass += f"Dialogue: 0,{ts(a)},{ts(b)},Cap,,0,0,0,,{{\\fad(400,400)\\blur0.6}}{gold(t)}\n"
    o = ev["p4e"]["end"] + 1.0                     # outro brand text, left third
    ass += f"Dialogue: 1,{ts(o + 0.4)},{ts(end - 0.1)},Brand,,0,0,0,,{{\\pos(420,640)\\fad(900,900)}}मन की तह\n"
    ass += f"Dialogue: 1,{ts(o + 1.2)},{ts(end - 0.1)},Sub,,0,0,0,,{{\\pos(420,712)\\fad(900,900)}}Subscribe करें\n"
    open(f"{B}/captions.ass", "w").write(ass)
    srt = ""
    for n, (a, b, t) in enumerate(events, 1):
        def st(s):
            ms = round(s * 1000); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
            return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
        clean = re.sub(r"\{/?g\}", "", t).replace("\\N", "\n")
        srt += f"{n}\n{st(a)} --> {st(b)}\n{clean}\n\n"
    open("Samatva_final_hindi.srt", "w").write(srt)
    return len(events)


# ----------------------------------------------------------------------------- overlay VFX
def stage_overlay(ev, shots, end):
    """RGBA layer at 960x540: golden particles (Krishna section), reveal glow, breath ring.
    Everything is alpha-composited (never additive), so highlights can't wash to white."""
    w, h = 960, 540
    n = int(round(end * FPS))
    rng = np.random.default_rng(11)
    reveal = shot_by(shots, "krishna_ghat_medium")["start"]          # dissolve into Krishna
    cb = shots[15]
    callback = (cb["start"], cb["start"] + cb["len"])
    inhale0, inhale1 = ev["p4a"]["end"] - 0.3, ev["p4b"]["start"]
    hold1 = ev["p4c"]["start"]
    exhale1 = ev["p4c"]["end"] + 3.0

    def particle_env(t):
        e = np.clip((t - reveal - 0.5) / 2.5, 0, 1)
        e *= 1 - 0.4 * ((t > inhale0 - 1) & (t < exhale1))           # quieter while breathing
        cb = np.clip(1 - np.minimum(np.abs(t - callback[0] - 0.5), np.abs(t - callback[1] + 0.5)) / 0.8, 0, 1)
        inside = (t > callback[0] + 0.5) & (t < callback[1] - 0.5)
        e = np.where(inside, 0, e * (1 - cb))                          # none on the rainy window
        return e

    P = 70
    px, py = rng.uniform(0, w, P), rng.uniform(0, h, P)
    vy, ph = rng.uniform(5, 13, P), rng.uniform(0, 6.28, P)
    rad, base = rng.uniform(0.7, 2.0, P), rng.uniform(0.35, 0.8, P)
    tw = rng.uniform(0.3, 0.9, P)
    sprites = {}
    for r in np.round(np.linspace(0.7, 2.0, 6), 2):
        k = int(np.ceil(r * 4)); yy, xx = np.mgrid[-k:k + 1, -k:k + 1]
        sprites[r] = np.exp(-(xx ** 2 + yy ** 2) / (2 * r * r))
    radbin = np.array(list(sprites.keys()))
    gold = np.array([255, 214, 150], np.float32)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    glow_d = np.hypot((xx - 480) / 330, (yy - 230) / 260)
    glow = np.exp(-glow_d ** 2 * 1.6)
    ring_c = (480, 255)
    rd = np.hypot(xx - ring_c[0], yy - ring_c[1])

    def ease(x):
        x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)

    proc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba",
                             "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-", "-c:v", "png",
                             f"{B}/overlay.mov"], stdin=subprocess.PIPE)
    breath_curve = []
    for f in range(n):
        t = f / FPS
        a = np.zeros((h, w), np.float32)
        pe = float(particle_env(np.array(t)))
        if pe > 0.01:
            x = (px + 14 * np.sin(0.15 * t + ph)) % w
            y = (py - vy * t) % h
            al = base * pe * (0.65 + 0.35 * np.sin(2 * np.pi * tw * t + ph))
            for i in range(P):
                r = radbin[np.argmin(np.abs(radbin - rad[i]))]; sp = sprites[r]; k = sp.shape[0] // 2
                xi, yi = int(x[i]), int(y[i])
                x0, x1, y0, y1 = max(0, xi - k), min(w, xi + k + 1), max(0, yi - k), min(h, yi + k + 1)
                if x1 <= x0 or y1 <= y0:
                    continue
                a[y0:y1, x0:x1] = np.maximum(a[y0:y1, x0:x1],
                                             al[i] * sp[y0 - yi + k:y1 - yi + k, x0 - xi + k:x1 - xi + k])
        # reveal glow: warm swell over 3.5 s
        g = 0.16 * np.exp(-((t - reveal - 1.2) / 1.1) ** 2)
        if g > 0.004:
            a = np.maximum(a, g * glow)
        # breath ring: grows on inhale, holds, shrinks on exhale
        r_norm = 0.0
        if inhale0 - 0.8 <= t <= exhale1 + 0.6:
            if t < inhale0:
                r_norm = 0.0
            elif t < inhale1:
                r_norm = ease((t - inhale0) / (inhale1 - inhale0))
            elif t < hold1:
                r_norm = 1.0
            else:
                r_norm = 1 - ease((t - hold1) / (exhale1 - hold1))
            vis = min(1.0, (t - (inhale0 - 0.8)) / 0.8, (exhale1 + 0.6 - t) / 0.6)
            R = 38 + 112 * r_norm + (2.5 * np.sin(2 * np.pi * t / 1.6) if inhale1 <= t < hold1 else 0)
            ring = np.exp(-((rd - R) / 2.6) ** 2) * 0.75 + np.exp(-(rd / max(R, 1)) ** 2 * 2.2) * 0.13
            a = np.maximum(a, ring * vis)
        breath_curve.append(r_norm)
        rgba = np.empty((h, w, 4), np.uint8)
        rgba[..., :3] = gold
        rgba[..., 3] = np.clip(a * 255, 0, 255).astype(np.uint8)
        proc.stdin.write(rgba.tobytes())
    proc.stdin.close(); proc.wait()
    return np.array(breath_curve)


# ----------------------------------------------------------------------------- soundtrack
def stage_mix(segs, ev, shots, end, breath):
    N = int(end * SR); t = np.arange(N) / SR

    def place(x, at, gain_db=0.0, length=None, fin=0.3, fout=0.8):
        out = np.zeros((N, 2)); i = int(at * SR)
        if length is not None:
            x = x[: int(length * SR)]
        x = x.copy()
        fi, fo = int(fin * SR), int(fout * SR)
        if fi: x[:fi] *= np.linspace(0, 1, min(fi, len(x)))[:, None][: len(x[:fi])]
        if fo: x[-fo:] *= np.linspace(1, 0, min(fo, len(x)))[:, None][-len(x[-fo:]):]
        j = min(N, i + len(x)); out[i:j] = x[: j - i] * 10 ** (gain_db / 20)
        return out

    def level(x, target):
        body = x[np.abs(x).max(1) > 1e-4]
        return x * 10 ** ((target - lufs(body if len(body) > SR else x)[0]) / 20)

    vo = np.zeros((N, 2))
    for sid in segs:
        vo += place(segs[sid]["audio"], ev[sid]["start"] - LEAD, 0, fin=0, fout=0)

    # ducking: -5 dB under speech, +2 dB in gaps, +3 dB over the intro
    duck = np.full(N, 2.0)
    for sid in segs:
        duck[int((ev[sid]["start"] - 0.25) * SR): int((ev[sid]["end"] + 0.15) * SR)] = -5.0
    i0, i1 = int(ev["INTRO"]["start"] * SR), int(ev["INTRO"]["end"] * SR)
    duck[i0:i1] = 3.0
    k = int(0.35 * SR); duck = np.convolve(np.pad(duck, k, mode="edge"), np.ones(k) / k, "same")[k:-k]
    # breath: music rises with the inhale, falls with the exhale
    br = np.interp(t, np.arange(len(breath)) / FPS, breath)
    duck = duck + 3.0 * br
    # reveal: music falls silent for ~1 s, the bell rings in the clarity
    reveal = shot_by(shots, "krishna_ghat_medium")["start"]
    sil = np.clip(np.minimum((t - (reveal - 1.6)) / 0.6, (reveal + 0.2 - t) / 0.01), 0, 1)
    gate = 1 - np.where((t > reveal - 1.6) & (t < reveal + 0.2), sil, 0)
    back = np.clip((t - reveal - 0.2) / 2.5, 0, 1)
    gate = np.where(t >= reveal + 0.2, back, gate)
    g = 10 ** (duck / 20) * gate

    outro0 = shots[16]["start"]
    bansuri = level(load("raw/audio/bansuri_flute_poshpony.mp3"), -28.0)
    bansuri = place(bansuri, 0, 0, length=outro0 + 2.5, fin=1.5, fout=2.5)
    bloom = level(load("raw/audio/gentle_bloom_olele44.mp3")[int(8 * SR):], -27.5)
    bloom = place(bloom, outro0 - 0.5, 0, length=end - outro0 + 0.5, fin=2.5, fout=3.5)
    tanpura = level(load("raw/audio/tanpura_sankalp.wav", "rubberband=pitch=1.2599:pitchq=quality")[5 * SR:], -38.5)
    tanpura = place(tanpura, reveal + 0.2, 0, length=outro0 + 1.0 - reveal, fin=3.0, fout=2.0)
    music = (bansuri + tanpura) * g[:, None] + bloom * (10 ** (np.clip(duck, -5, 0) / 20))[:, None]

    def sfx(name, extra=""):
        return load(f"raw/sfx/{name}.mp3", extra)
    s = shots
    amb = np.zeros((N, 2))
    rain = level(sfx("rain_on_window")[30 * SR: 60 * SR], -33)
    amb += place(rain, 0, 0, length=ev["INTRO"]["start"] + 0.4, fin=0.8, fout=1.2)
    amb += place(rain, s[15]["start"], 0.5, length=s[15]["len"] + 0.6, fin=1.0, fout=1.2)
    amb += place(level(sfx("sand_pouring"), -37), s[3]["start"] + 0.5, 0, fin=0.4, fout=1.5)
    for k in (5, 9):
        amb += place(level(sfx("wind_soft"), -39), s[k]["start"] + 0.3, 0, fin=1.2, fout=2.0)
    drop = sfx("water_drop"); drop *= 10 ** (-17 / 20) / np.abs(drop).max()
    amb += place(drop, s[6]["start"] + 0.6, 0, fin=0, fout=0.6)
    river = level(sfx("river_calm_flowing"), -37)
    river = np.concatenate([river, river[::-1]])           # long enough for the whole section
    amb += place(river, reveal, 0, length=end - reveal, fin=2.5, fout=3.0)
    crick = level(sfx("crickets_night"), -42)
    amb += place(crick, reveal + 0.5, 0, length=end - reveal - 0.5, fin=3.0, fout=3.0)
    k_ghat = shots.index(shot_by(shots, "krishna_ghat_medium"))
    fire = level(sfx("campfire_crackle", "acompressor=threshold=-30dB:ratio=6:attack=2:release=80,"
                                          "alimiter=limit=0.25"), -42)
    amb += place(fire, s[k_ghat]["start"], 0,
                 length=s[k_ghat + 2]["start"] + s[k_ghat + 2]["len"] - s[k_ghat]["start"], fin=1.5, fout=2.0)
    amb *= g[:, None] ** 0.6                                # ambience ducks a little under the voice

    page = sfx("page_turn"); page *= 10 ** (-15 / 20) / np.abs(page).max()
    bell = load("raw/audio/bell_daitokuji_nahmandub.wav")
    logo_t = ev["INTRO"]["start"] + 3.8
    fx = place(page, ev["INTRO"]["start"] + 1.15, 0, fin=0, fout=0.1)
    fx += place(level(bell, -40), logo_t - 0.1, 0, fin=0, fout=1.0)
    fx += place(level(bell, -33), reveal + 0.1, 0, fin=0, fout=1.0)

    mix = vo + music + amb + fx
    I, _ = lufs(mix)
    mix *= 10 ** ((-16.0 - I) / 20)
    knee, ceil = 10 ** (-5 / 20), 10 ** (-2 / 20)
    a = np.abs(mix); over = a > knee
    mix[over] = np.sign(mix[over]) * (knee + (ceil - knee) * np.tanh((a[over] - knee) / (ceil - knee)))
    write_wav(f"{B}/soundtrack.wav", mix)
    I2, P2 = lufs(mix)
    print(f"soundtrack {end:.2f}s  {I2:.1f} LUFS  peak {P2:.1f} dBFS")


# ----------------------------------------------------------------------------- shots
def bloom_chain(op, sigma):
    return (f"split[ba][bb];[bb]format=gbrp,curves=all='0/0 0.58/0 1/1',gblur=sigma={sigma},"
            f"colorchannelmixer=rr=1:gg=0.82:bb=0.55[bg];[ba]format=gbrp[bf];"
            f"[bf][bg]blend=all_mode=screen:all_opacity={op}")


def render_shot(s):
    out = f"{B}/shot{s['n']:02d}_{RES}.mp4"
    key = json.dumps({k: s[k] for k in ("clip", "src_in", "speed", "len", "grade", "bloom", "motion")}
                     | {"g": GRADES[s["grade"]], "v": 3})
    if os.path.exists(out) and os.path.exists(out + ".key") and open(out + ".key").read() == key:
        return out
    nf = round(s["len"] * FPS)
    f = [f"trim=start={s['src_in']}:duration={s['len'] * s['speed'] + 0.25:.3f}", "setpts=PTS-STARTPTS",
         "hqdn3d=1.2:1.2:2.5:2.5"]                                   # light, keeps texture
    if s["speed"] < 0.93:
        f += [f"setpts=PTS/{s['speed']}",
              f"minterpolate=fps={FPS}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1"]
    elif s["speed"] < 0.999:
        f += [f"setpts=PTS/{s['speed']}"]
    f += [f"fps={FPS}"]
    m = s["motion"]
    if m:
        z0, z1 = m[1], m[2]
        f += [f"scale={W * 2}:{H * 2}:flags=lanczos",
              f"zoompan=z='{z0}+({z1}-{z0})*on/{nf - 1}':x='(iw-iw/zoom)/2':y='(ih-ih/zoom)/2':"
              f"d=1:s={W}x{H}:fps={FPS}"]
    else:
        f += [f"scale={W}:{H}:flags=lanczos"]
    f += ["cas=0.35", GRADES[s["grade"]]]
    if s["bloom"]:
        f += [bloom_chain(s["bloom"], 22 * W // 1920)]
    f += ["setsar=1", f"trim=end_frame={nf}", "format=yuv420p"]
    ff("-i", f"raw/{s['clip']}.mp4", "-vf", ",".join(f), "-an", "-c:v", "libx264", "-preset", "fast",
       "-crf", "12" if RES == 1080 else "14", "-r", str(FPS), out)
    open(out + ".key", "w").write(key)
    return out


def make_logo(size):
    p = f"{B}/logo_{size}.png"
    src = "brand/logo.png" if os.path.exists("brand/logo.png") else "brand/logo_from_screenshot.png"
    ff("-i", src, "-vf", f"crop='min(iw,ih)':'min(iw,ih)',scale={size}:{size}:flags=lanczos,format=rgba,"
       f"geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='255*clip((W/2-1.5-hypot(X-W/2,Y-H/2))/1.5,0,1)'", p)
    return p


# ----------------------------------------------------------------------------- compose
def stage_compose(shots, ev, end):
    segs = [render_shot(s) for s in shots]
    sc = W / 1920
    logo_i, logo_o = make_logo(int(230 * sc)), make_logo(int(250 * sc))
    logo_t = ev["INTRO"]["start"] + 3.8
    outro_logo_t = ev["p4e"]["end"] + 0.4
    n = len(segs)
    fc, prev = [], "[0:v]"
    for k in range(1, n):
        fc.append(f"{prev}[{k}:v]xfade=transition=fade:duration={shots[k]['dissolve_in']}:"
                  f"offset={shots[k]['start']:.3f}[x{k}]")
        prev = f"[x{k}]"
    fc.append(f"[{n}:v]scale={W}:{H}:flags=bicubic,format=rgba[ov]")
    fc.append(f"{prev}[ov]overlay=0:0:format=auto[v1]")
    fc.append(f"[{n + 1}:v]format=rgba,fade=t=in:st=0:d=0.9:alpha=1,fade=t=out:st=1.0:d=0.7:alpha=1,"
              f"setpts=PTS+{logo_t:.3f}/TB[li]")
    fc.append(f"[v1][li]overlay=x=(W-w)/2:y=H*0.30-h/2:eof_action=pass[v2]")
    fc.append(f"[{n + 2}:v]format=rgba,fade=t=in:st=0:d=1.2:alpha=1,"
              f"setpts=PTS+{outro_logo_t:.3f}/TB[lo]")
    fc.append(f"[v2][lo]overlay=x={int(420 * sc)}-w/2:y={int(430 * sc)}-h/2:eof_action=pass[v3]")
    fc.append(f"[v3]ass={B}/captions.ass:shaping=complex:fontsdir=/usr/share/fonts/truetype/noto,"
              f"vignette=angle=0.42,noise=c0s={5 if RES == 1080 else 6}:c0f=t,"
              f"fade=t=out:st={end - 1.4:.3f}:d=1.4,trim=duration={end:.3f},format=yuv420p[v]")
    cmd = ["ffmpeg", "-v", "error", "-y"]
    for p in segs:
        cmd += ["-i", p]
    cmd += ["-i", f"{B}/overlay.mov",
            "-loop", "1", "-t", f"{ev['INTRO']['end'] + 0.6 - logo_t:.2f}", "-i", logo_i,
            "-loop", "1", "-t", f"{end - outro_logo_t:.2f}", "-i", logo_o,
            "-i", f"{B}/soundtrack.wav",
            "-filter_complex", ";".join(fc), "-map", "[v]", "-map", f"{n + 3}:a",
            "-c:v", "libx264", "-preset", "slow", "-crf", "17" if RES == 1080 else "18",
            "-profile:v", "high", "-r", str(FPS), "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "320k", "-ar", str(SR), "-t", f"{end:.3f}", "-movflags", "+faststart", OUT]
    run(cmd)
    print("wrote", OUT)


def main():
    segs = stage_voice()
    ev, end = stage_timeline(segs)
    shots = plan_shots(ev, end)
    for s in shots:
        print(f"shot {s['n']:2d} {s['clip']:24s} start {s['start']:6.2f} len {s['len']:5.2f} "
              f"src {s['src_in']:5.2f} speed {s['speed']:.2f} dis {s['dissolve_in']} {s['grade']}"
              f"{' bloom' if s['bloom'] else ''}")
    print(f"total {end:.2f}s ({int(end // 60)}:{end % 60:04.1f})")
    json.dump({"events": ev, "shots": shots, "end": end}, open(f"{B}/plan.json", "w"), indent=1,
              ensure_ascii=False)
    if "--plan" in sys.argv:
        return
    print(stage_captions(segs, ev, end), "caption events")
    if "--captions" in sys.argv:
        return
    breath = stage_overlay(ev, shots, end)
    stage_mix(segs, ev, shots, end, breath)
    if "--audio" in sys.argv:
        return
    stage_compose(shots, ev, end)


if __name__ == "__main__":
    main()
