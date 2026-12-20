#!/usr/bin/env python3
"""Samatva v4: two voices (the man's inner voice + Krishna), new script.

  RES=1080 python3 -I scripts/final_v4.py [--plan|--captions|--audio]   -> Samatva_v4_preview_1080p.mp4
  RES=2160 python3 -I scripts/final_v4.py                               -> Samatva_v4_4K.mp4

Voice files: raw/vo4_final/{A1..A4,B1,B2,B3a,B3b,B4,P4}.mp3 (A = man "Laksh", B/P4 = Krishna "Amogh M").
Line spans below come from an energy scan (-38 dB from peak, gaps >= 120 ms) and were checked
against a word-level transcript.
Helpers (loudness, grades, bloom, logo) are shared with scripts/final.py.
"""
import json, os, re, subprocess, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import final as F                                   # noqa: E402  (also chdirs to the project root)

RES, W, H, FPS, SR = F.RES, F.W, F.H, F.FPS, F.SR
OUT = os.environ.get("OUT", "Samatva_v4_4K.mp4" if RES == 2160 else "Samatva_v4_preview_1080p.mp4")
B = "build/v4"
os.makedirs(B, exist_ok=True)
ff, run, load, lufs, write_wav = F.ff, F.run, F.load, F.lufs, F.write_wav
V = "raw/vo4_final"

# ----------------------------------------------------------------------------- voice
# id: (file, start, end, voice, fx, [(caption, split-after-raw-time or None), ...])
# voice "man" = inner voice (dry, close); "k" = Krishna (divine)
LINES = {
    "a1a": ("A1", 0.08, 4.12, "man", "inner", [("मैंने सबके लिए किया...\\Nबिना गिने, बिना कहे।", None)]),
    "a1b": ("A1", 4.82, 9.27, "man", "inner", [("और आज... जब मुझे किसी की ज़रूरत है...\\Nतो फ़ोन चुप है।", None)]),
    "a1c": ("A1", 9.99, 11.95, "man", "inner", [("मुझसे ही... क्या गलती हो गई?", None)]),
    "b1a": ("B1", 0.12, 3.24, "k", "divine", [("सुनो... तुमसे कोई गलती नहीं हुई।", None)]),
    "b1b": ("B1", 3.87, 10.83, "k", "divine", [("बस... जब भी तुमने किसी के लिए कुछ किया...", 7.30),
                                               ("मन में चुपके से एक {g}हिसाब{/g} भी लिख लिया।", None)]),
    "a2": ("A2", 0.10, 4.07, "man", "inner", [("\"मैंने इतना किया है...\\Nतो वो भी इतना करेगा।\"", None)]),
    "b2a": ("B2", 0.00, 4.16, "k", "divine", [("ये हिसाब सिर्फ़ तुम्हारे मन में था...\\Nउसे तो कभी पता भी नहीं चला।", None)]),
    "b2b": ("B2", 4.92, 8.22, "k", "divine", [("फिर जब हिसाब बराबर नहीं हुआ...\\Nतो दिल टूट गया।", None)]),
    "b2c": ("B2", 8.88, 12.38, "k", "divine", [("दिल उस इंसान ने नहीं तोड़ा...\\Nतुम्हारी {g}उम्मीद{/g} ने तोड़ा।", None)]),
    "a3": ("A3", 0.08, 2.96, "man", "inner", [("तो क्या करूँ?\\Nकिसी के लिए करना ही छोड़ दूँ?", None)]),
    "b3a": ("B3a", 0.04, 3.97, "k", "shloka", [("{s}कर्मण्येवाधिकारस्ते मा फलेषु कदाचन।{/s}", None)]),
    "b3b": ("B3b", 0.02, 4.80, "k", "shloka", [("{s}मा कर्मफलहेतुर्भूर्मा ते सङ्गोऽस्त्वकर्मणि॥{/s}", None)]),
    "b4a": ("B4", 0.07, 4.81, "k", "divine", [("कुरुक्षेत्र में... अर्जुन ने भी\\Nयही सोचकर अपना धनुष रख दिया था।", None)]),
    "b4b": ("B4", 5.47, 12.07, "k", "divine", [("तब मैंने उससे यही कहा था...", 7.15),
                                               ("तुम्हारा हक़ सिर्फ़ {g}करने{/g} पर है...\\Nबदले में क्या मिलेगा, उस पर नहीं।", None)]),
    "b4c": ("B4", 12.60, 16.74, "k", "divine", [("इसलिए करना कभी मत छोड़ना...\\Nबस {g}हिसाब रखना छोड़ दो।{/g}", None)]),
    "b4d": ("B4", 17.27, 20.62, "k", "divine", [("जो दिया, दिल से दिया...\\Nबात वहीं पूरी हो गई।", None)]),
    "b4e": ("B4", 21.16, 27.61, "k", "divine", [("कोई साथ दे तो मुस्कुराओ...", 23.05),
                                               ("न दे, तो भी खुद को मत खोओ।", 25.70),
                                               ("इसी को {g}समत्व{/g} कहते हैं।", None)]),
    "p4a": ("P4", 0.01, 3.10, "k", "divine", [("अभी... बस एक {g}गहरी सांस{/g} लो।", None)]),
    "p4b": ("P4", 3.79, 4.48, "k", "divine", [("थोड़ा रोको...", None)]),
    "p4c": ("P4", 5.23, 5.87, "k", "divine", [("और छोड़ दो।", None)]),
    "a4": ("A4", 0.04, 4.31, "man", "calm", [("बारिश अब भी हो रही है...\\Nपर अब वो शोर नहीं लगती।", None)]),
    "p4e": ("P4", 11.06, 11.86, "k", "whisper", [("{g}मैं यहीं हूँ।{/g}", None)]),
}
# Krishna is slowed a little and lowered ~0.8 semitone (formants kept): unhurried, deeper, warm
TEMPO = {"man": 1.0, "k": 0.95}
LEAD, TAIL = 0.06, 0.9

# sequence: (id, gap before).  INTRO = book (visual only).
SEQ = [("a1a", 0.8), ("a1b", 1.1), ("a1c", 1.1), ("INTRO", 1.3),
       ("b1a", 0.7), ("b1b", 1.2), ("a2", 1.6), ("b2a", 1.4), ("b2b", 1.0), ("b2c", 1.1),
       ("a3", 1.9),
       ("b3a", 3.4), ("b3b", 1.3),
       ("b4a", 2.4), ("b4b", 1.3), ("b4c", 1.6), ("b4d", 1.9), ("b4e", 1.6),
       ("p4a", 2.4), ("p4b", 4.5), ("p4c", 3.0), ("a4", 3.4), ("p4e", 1.8)]
INTRO_LEN, OUTRO_TAIL = 5.0, 7.8


def voice_chain(kind, fx):
    """ffmpeg filter for one segment (input already trimmed)."""
    if kind == "man":
        # inner voice: close and dry, slightly darker, a hint of room
        return ("highpass=f=95,deesser=i=0.3,equalizer=f=240:t=q:w=1:g=1.5,equalizer=f=3000:t=q:w=1.2:g=-1.0,"
                "lowpass=f=9800,acompressor=threshold=-24dB:ratio=2:attack=8:release=120:makeup=1.5"), \
               {"inner": 0.05, "calm": 0.09}[fx], 0.0
    # Krishna: slower, deeper, warm body, soft air, a faint doubled "aura", hall with pre-delay
    wet = {"divine": 0.26, "shloka": 0.50, "whisper": 0.42}[fx]
    pre = ("highpass=f=70,deesser=i=0.4,"
           f"aresample={SR},rubberband=tempo={TEMPO['k']}:pitch=0.955:formant=preserved:pitchq=quality,"
           "equalizer=f=150:t=q:w=0.9:g=2.8,equalizer=f=3300:t=q:w=1.3:g=-2.2,highshelf=f=9500:g=2.0")
    return pre, wet, 0.16          # 0.16 = level of the detuned double


def stage_voice():
    if not os.path.exists("build/hall_ir.wav"):
        run(["python3", "-I", "scripts/make_hall_ir.py"])
    segs = {}
    for sid, (fn, a, b, kind, fx, chunks) in LINES.items():
        p = f"{B}/v_{sid}.wav"
        chain, wet, dbl = voice_chain(kind, fx)
        if not os.path.exists(p):
            fc = (f"[0:a]atrim=start={max(0, a - LEAD):.3f}:end={b + 0.04:.3f},asetpts=PTS-STARTPTS,"
                  f"{chain},aresample={SR},aformat=channel_layouts=stereo,apad=pad_dur={TAIL},asplit=3[d][dw][dd];")
            if dbl:
                fc += (f"[dd]adelay=24|31,rubberband=pitch=1.0035,volume={dbl}[db];"
                       f"[d][db]amix=inputs=2:normalize=0[dry];")
            else:
                fc += "[dd]anullsink;[d]anull[dry];"
            fc += (f"[dw][1:a]afir=dry=10:wet=10[w];[w]volume={wet}[wv];"
                   f"[dry][wv]amix=inputs=2:normalize=0[o]")
            ff("-i", f"{V}/{fn}.mp3", "-i", "build/hall_ir.wav", "-filter_complex", fc, "-map", "[o]",
               "-ar", str(SR), p)
        x = load(p)
        fade = int(0.5 * SR)
        x[-fade:] *= np.linspace(1, 0, fade)[:, None]
        x[: int(0.01 * SR)] *= np.linspace(0, 1, int(0.01 * SR))[:, None]
        tempo = TEMPO[kind]
        spoken = (b - a) / tempo
        chunks2 = [(t, None if s is None else (s - a) / tempo) for t, s in chunks]
        segs[sid] = dict(audio=x, spoken=spoken, chunks=chunks2, kind=kind, fx=fx)
    # loudness per voice: Krishna slightly forward, inner voice a touch softer
    for sid, s in segs.items():
        target = {"man": -19.5, "k": -18.0}[s["kind"]] + (-1.0 if s["fx"] == "whisper" else 0)
        s["audio"] *= 10 ** ((target - lufs(s["audio"])[0]) / 20)
    return segs


def stage_timeline(segs):
    t, ev = 0.0, {}
    for sid, gap in SEQ:
        t += gap
        d = INTRO_LEN if sid == "INTRO" else segs[sid]["spoken"]
        ev[sid] = dict(start=round(t, 3), end=round(t + d, 3))
        t += d
    return ev, round(ev["p4e"]["end"] + OUTRO_TAIL, 3)


# shots: (covers events, clip, src_in, src_max, grade, bloom, motion, dissolve_in, anchor)
#   motion = ("zoom", z0, z1[, cx, cy]) : push-in centred on (cx, cy) as a fraction of the frame
SHOTS = [
    (["a1a"], "man_rain_window_night", 0.0, 8.04, "indigo", 0, None, 0.0, None),
    (["a1b"], "man_phone_waiting_night", 0.0, 8.0, "indigo", 0, None, 1.0, 0.6),
    (["a1c"], "rain_glass", 0.0, 5.4, "indigo", 0, None, 1.0, None),
    (["INTRO", "b1a"], "intro_book_light", 0.0, 10.0, "book", 0.15, None, 0.8, 0.8),
    (["b1b"], "sand_fingers", 0.0, 8.04, "cool", 0, None, 1.0, None),
    (["a2"], "man_dark_room_palm", 0.0, 8.04, "cool", 0, None, 1.0, None),
    (["b2a"], "man_balcony_dusk_city", 0.0, 8.04, "cool", 0, None, 1.0, None),
    (["b2b"], "rain_glass", 5.4, 10.0, "indigo", 0, None, 1.0, None),
    (["b2c"], "ripple_bowl", 1.5, 10.0, "indigo", 0, None, 1.0, None),
    (["a3"], "man_window_dust", 0.0, 8.04, "cooler", 0, None, 1.0, None),
    (["b3a"], "krishna_ghat_medium", 0.0, 10.0, "krishna", 0.22, ("zoom", 1.00, 1.05), 1.5, None),
    (["b3b"], "krishna_closeup", 0.0, 10.0, "krishna", 0.22, ("zoom", 1.00, 1.04), 1.0, None),
    (["b4a"], "lake_horizon_sunrise", 0.0, 10.0, "dawn", 0.12, None, 1.2, None),
    (["b4b"], "krishna_flute", 0.0, 10.0, "krishna", 0.22, None, 1.0, None),
    (["b4c"], "krishna_ghat_medium", 2.5, 10.0, "krishna", 0.22, ("zoom", 1.30, 1.36, 0.46, 0.30), 1.0, None),
    (["b4d"], "man_balcony_hand_open", 0.0, 8.04, "calm", 0, None, 1.0, None),
    (["b4e"], "krishna_closeup", 0.0, 10.0, "krishna", 0.22, ("zoom", 1.16, 1.20, 0.62, 0.36), 1.0, None),
    (["p4a", "p4b", "p4c"], "krishna_mist_fade", 1.4, 8.6, "krishna", 0.22, ("zoom", 1.04, 1.00), 1.5, None),
    (["a4"], "man_rain_window_night", 0.4, 8.04, "calm", 0, None, 1.2, None),
    (["p4e"], "outro_krishna_ghat_walk", 0.0, 10.0, "krishna", 0.22, None, 1.5, 0.3),
]
GRADES = dict(F.GRADES)
GRADES["dawn"] = ("colorbalance=rs=-0.02:bs=0.05:rh=0.03:bh=-0.02,eq=saturation=0.95:gamma=0.98,"
                  "curves=all='0/0 0.8/0.76 1/0.93'")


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


def shot_of(shots, sid):
    return next(s for s in shots if sid in s["events"])


# ----------------------------------------------------------------------------- captions
def fmt(t):
    t = t.replace("{g}", "{\\c&H5CB8E0&}").replace("{/g}", "{\\c&HD5E8F2&}")
    return t.replace("{s}", "").replace("{/s}", "")


def stage_captions(segs, ev, end):
    def ts(s):
        h, s = divmod(max(0, s), 3600); m, s = divmod(s, 60)
        return f"{int(h)}:{int(m):02d}:{s:05.2f}"
    events = []
    for sid, _ in SEQ:
        if sid == "INTRO":
            continue
        e, chunks, kind = ev[sid], segs[sid]["chunks"], segs[sid]["kind"]
        style = "Man" if kind == "man" else ("Shloka" if segs[sid]["fx"] == "shloka" else "Cap")
        t0 = e["start"] - 0.1
        for txt, split in chunks:
            if split is not None:
                events.append((t0, e["start"] + split + 0.2, txt, style)); t0 = e["start"] + split + 0.45
            else:
                t1 = e["end"] + (0.9 if style == "Shloka" else 0.5)
                if sid in ("p4a", "p4b"):
                    t1 = ev[{"p4a": "p4b", "p4b": "p4c"}[sid]]["start"] - 0.25
                events.append((t0, t1, txt, style))
    head = ("[Script Info]\nScriptType: v4.00+\nPlayResX: 1920\nPlayResY: 1080\nWrapStyle: 2\n"
            "ScaledBorderAndShadow: yes\n\n[V4+ Styles]\n"
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
            "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, "
            "Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
            # Krishna: warm cream
            "Style: Cap,Noto Sans Devanagari,46,&H00D5E8F2,&H00D5E8F2,&H00000000,&H60000000,0,0,0,0,100,100,"
            "0,0,1,0.9,3.0,2,160,160,78,1\n"
            # the man's inner voice: cooler grey-blue, a touch smaller
            "Style: Man,Noto Sans Devanagari,43,&H00E6D8C8,&H00E6D8C8,&H00000000,&H60000000,0,0,0,0,100,100,"
            "0,0,1,0.9,3.0,2,160,160,78,1\n"
            # Sanskrit: gold serif
            "Style: Shloka,Noto Serif Devanagari,54,&H005CB8E0,&H005CB8E0,&H00000000,&H96000000,1,0,0,0,100,100,"
            "0,0,1,0.6,2.6,2,120,120,84,1\n"
            "Style: Brand,Noto Serif Devanagari,60,&H005CB8E0,&H005CB8E0,&H00000000,&H96000000,1,0,0,0,100,100,"
            "0,0,1,0,2,5,0,0,0,1\n"
            "Style: Sub,Noto Sans Devanagari,36,&H00D5E8F2,&H00D5E8F2,&H00000000,&H96000000,0,0,0,0,100,100,"
            "0,0,1,0,2,5,0,0,0,1\n\n[Events]\n"
            "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
    ass = head
    for a, b, t, st in events:
        fad = "\\fad(700,700)" if st == "Shloka" else "\\fad(400,400)"
        ass += f"Dialogue: 0,{ts(a)},{ts(b)},{st},,0,0,0,,{{{fad}\\blur0.6}}{fmt(t)}\n"
    o = ev["p4e"]["end"] + 1.0
    ass += f"Dialogue: 1,{ts(o + 0.4)},{ts(end - 0.1)},Brand,,0,0,0,,{{\\pos(420,640)\\fad(900,900)}}मन की तह\n"
    ass += f"Dialogue: 1,{ts(o + 1.2)},{ts(end - 0.1)},Sub,,0,0,0,,{{\\pos(420,712)\\fad(900,900)}}Subscribe करें\n"
    open(f"{B}/captions.ass", "w").write(ass)
    srt = ""
    for n, (a, b, t, _) in enumerate(events, 1):
        def st(s):
            ms = round(s * 1000); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
            return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
        clean = re.sub(r"\{/?[gs]\}", "", t).replace("\\N", "\n")
        srt += f"{n}\n{st(a)} --> {st(b)}\n{clean}\n\n"
    open("Samatva_v4_hindi.srt", "w").write(srt)
    return len(events)


# ----------------------------------------------------------------------------- overlay VFX
def stage_overlay(ev, shots, end):
    """RGBA 960x540: golden particles from the reveal, reveal glow, a soft shloka halo, breath ring.
    Alpha-composited only, so nothing can wash to white."""
    w, h = 960, 540
    n = int(round(end * FPS))
    rng = np.random.default_rng(11)
    reveal = shot_of(shots, "b3a")["start"]
    cb = shot_of(shots, "a4"); callback = (cb["start"], cb["start"] + cb["len"])
    hand = shot_of(shots, "b4d"); handw = (hand["start"], hand["start"] + hand["len"])
    lake = shot_of(shots, "b4a"); lakew = (lake["start"], lake["start"] + lake["len"])
    inhale0, inhale1 = ev["p4a"]["end"] - 0.3, ev["p4b"]["start"]
    hold1 = ev["p4c"]["start"]
    exhale1 = ev["p4c"]["end"] + 3.0
    shl0, shl1 = ev["b3a"]["start"], ev["b3b"]["end"] + 0.8

    def window_off(t, w0, w1, edge=0.8):
        inside = (t > w0 + 0.4) & (t < w1 - 0.4)
        near = np.clip(1 - np.minimum(np.abs(t - w0 - 0.4), np.abs(t - w1 + 0.4)) / edge, 0, 1)
        return np.where(inside, 0.0, 1 - near)

    def particle_env(t):
        e = np.clip((t - reveal - 0.5) / 2.5, 0, 1)
        e *= 1 - 0.4 * ((t > inhale0 - 1) & (t < exhale1))
        e *= window_off(t, *callback)                    # none on the rainy window
        e *= 0.35 + 0.65 * window_off(t, *handw)         # few on the man's hand
        e *= 0.6 + 0.4 * window_off(t, *lakew)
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
    glow = np.exp(-np.hypot((xx - 480) / 330, (yy - 230) / 260) ** 2 * 1.6)
    halo = np.exp(-np.hypot((xx - 450) / 300, (yy - 150) / 220) ** 2 * 1.4)     # around Krishna's head
    rd = np.hypot(xx - 480, yy - 255)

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
        g = 0.16 * np.exp(-((t - reveal - 1.2) / 1.1) ** 2)
        if g > 0.004:
            a = np.maximum(a, g * glow)
        # shloka: a slow breathing halo, very low
        if shl0 - 1 < t < shl1 + 1.5:
            env = min(1.0, (t - shl0 + 1) / 1.5, (shl1 + 1.5 - t) / 1.5)
            hv = env * (0.07 + 0.025 * np.sin(2 * np.pi * t / 4.0))
            a = np.maximum(a, hv * halo)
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
            ring = np.exp(-((rd - R) / 2.6) ** 2) * 0.6 + np.exp(-(rd / max(R, 1)) ** 2 * 2.2) * 0.11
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

    duck = np.full(N, 2.0)
    for sid in segs:
        duck[int((ev[sid]["start"] - 0.25) * SR): int((ev[sid]["end"] + 0.15) * SR)] = \
            -6.0 if segs[sid]["kind"] == "man" else -5.0
    i0, i1 = int(ev["INTRO"]["start"] * SR), int(ev["INTRO"]["end"] * SR)
    duck[i0:i1] = 3.0
    k = int(0.35 * SR); duck = np.convolve(np.pad(duck, k, mode="edge"), np.ones(k) / k, "same")[k:-k]
    br = np.interp(t, np.arange(len(breath)) / FPS, breath)
    duck = duck + 3.0 * br
    # reveal: the music thins away under the man's question and falls silent, the bell rings,
    # then only the tanpura carries the shloka
    reveal = shot_of(shots, "b3a")["start"]
    sil = np.clip(np.minimum((t - (reveal - 2.2)) / 1.2, (reveal + 0.2 - t) / 0.01), 0, 1)
    gate = 1 - np.where((t > reveal - 2.2) & (t < reveal + 0.2), sil, 0)
    sh_end = ev["b3b"]["end"] + 0.8
    back = np.clip((t - sh_end) / 3.0, 0, 1)                       # bansuri returns after the shloka
    gate = np.where(t >= reveal + 0.2, back, gate)
    g = 10 ** (duck / 20) * gate

    outro0 = shot_of(shots, "p4e")["start"]
    bansuri = level(load("raw/audio/bansuri_flute_poshpony.mp3"), -28.0)
    bansuri = np.concatenate([bansuri, bansuri[::-1]])
    bansuri = place(bansuri, 0, 0, length=outro0 + 2.5, fin=1.5, fout=2.5)
    bloom = level(load("raw/audio/gentle_bloom_olele44.mp3")[int(8 * SR):], -27.5)
    bloom = place(bloom, outro0 - 0.5, 0, length=end - outro0 + 0.5, fin=2.5, fout=3.5)
    tanpura = level(load("raw/audio/tanpura_sankalp.wav", "rubberband=pitch=1.2599:pitchq=quality")[5 * SR:], -36.5)
    tanpura = np.concatenate([tanpura, tanpura[::-1]])
    tanpura = place(tanpura, reveal + 0.2, 0, length=outro0 + 1.0 - reveal, fin=3.0, fout=2.0)
    tgain = 10 ** (np.clip(duck, -4, 2) / 20)                      # tanpura is never gated
    music = bansuri * g[:, None] + tanpura * tgain[:, None] + bloom * (10 ** (np.clip(duck, -5, 0) / 20))[:, None]

    def sfx(name, extra=""):
        return load(f"raw/sfx/{name}.mp3", extra)
    amb = np.zeros((N, 2))
    rain = level(sfx("rain_on_window")[30 * SR: 60 * SR], -33)
    amb += place(rain, 0, 0, length=ev["INTRO"]["start"] + 0.4, fin=0.8, fout=1.2)
    cb = shot_of(shots, "a4")
    amb += place(rain, cb["start"], 0.5, length=cb["len"] + 0.6, fin=1.0, fout=1.2)
    rg = shot_of(shots, "b2b")
    amb += place(rain, rg["start"], -3, length=rg["len"] + 0.4, fin=0.8, fout=1.0)
    amb += place(level(sfx("sand_pouring"), -37), shot_of(shots, "b1b")["start"] + 0.5, 0, fin=0.4, fout=1.5)
    for sid in ("b2a", "a3"):
        amb += place(level(sfx("wind_soft"), -39), shot_of(shots, sid)["start"] + 0.3, 0, fin=1.2, fout=2.0)
    drop = sfx("water_drop"); drop *= 10 ** (-17 / 20) / np.abs(drop).max()
    amb += place(drop, shot_of(shots, "b2c")["start"] + 0.6, 0, fin=0, fout=0.6)
    river = level(sfx("river_calm_flowing"), -37)
    river = np.concatenate([river, river[::-1], river])
    amb += place(river, reveal, 0, length=end - reveal, fin=2.5, fout=3.0)
    crick = level(sfx("crickets_night"), -42)
    crick = np.concatenate([crick, crick[::-1]])
    amb += place(crick, reveal + 0.5, 0, length=end - reveal - 0.5, fin=3.0, fout=3.0)
    fire = level(sfx("campfire_crackle", "acompressor=threshold=-30dB:ratio=6:attack=2:release=80,"
                                         "alimiter=limit=0.25"), -43)
    fs = shot_of(shots, "b4b")
    amb += place(fire, fs["start"], 0, length=fs["len"] + 0.5, fin=1.5, fout=2.0)
    pre_gate = 1 - np.where((t > reveal - 2.2) & (t < reveal + 0.2), sil, 0)
    pre_gate = np.maximum(pre_gate, np.clip((t - reveal) / 1.5, 0, 1) * (t >= reveal))
    amb *= ((10 ** (np.clip(duck, -5, 2) / 20)) ** 0.6 * pre_gate)[:, None]

    page = sfx("page_turn"); page *= 10 ** (-15 / 20) / np.abs(page).max()
    bell = load("raw/audio/bell_daitokuji_nahmandub.wav")
    logo_t = ev["INTRO"]["start"] + 3.8
    fx = place(page, ev["INTRO"]["start"] + 1.15, 0, fin=0, fout=0.1)
    fx += place(level(bell, -40), logo_t - 0.1, 0, fin=0, fout=1.0)
    fx += place(level(bell, -32), reveal + 0.1, 0, fin=0, fout=1.0)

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
def render_shot(s):
    out = f"{B}/shot{s['n']:02d}_{RES}.mp4"
    key = json.dumps({k: s[k] for k in ("clip", "src_in", "speed", "len", "grade", "bloom", "motion")}
                     | {"g": GRADES[s["grade"]], "v": 4})
    if os.path.exists(out) and os.path.exists(out + ".key") and open(out + ".key").read() == key:
        return out
    nf = round(s["len"] * FPS)
    f = [f"trim=start={s['src_in']}:duration={s['len'] * s['speed'] + 0.25:.3f}", "setpts=PTS-STARTPTS",
         "hqdn3d=1.2:1.2:2.5:2.5"]
    if s["speed"] < 0.93:
        f += [f"setpts=PTS/{s['speed']}",
              f"minterpolate=fps={FPS}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1"]
    elif s["speed"] < 0.999:
        f += [f"setpts=PTS/{s['speed']}"]
    f += [f"fps={FPS}"]
    m = s["motion"]
    if m:
        z0, z1 = m[1], m[2]
        cx, cy = (m[3], m[4]) if len(m) > 3 else (0.5, 0.5)
        z = f"({z0}+({z1}-{z0})*on/{max(nf - 1, 1)})"
        f += [f"scale={W * 2}:{H * 2}:flags=lanczos",
              f"zoompan=z='{z}':x='max(0,min(iw-iw/zoom,iw*{cx}-iw/zoom/2))':"
              f"y='max(0,min(ih-ih/zoom,ih*{cy}-ih/zoom/2))':d=1:s={W}x{H}:fps={FPS}"]
    else:
        f += [f"scale={W}:{H}:flags=lanczos"]
    f += ["cas=0.35", GRADES[s["grade"]]]
    if s["bloom"]:
        f += [F.bloom_chain(s["bloom"], 22 * W // 1920)]
    f += ["setsar=1", f"trim=end_frame={nf}", "format=yuv420p"]
    ff("-i", f"raw/{s['clip']}.mp4", "-vf", ",".join(f), "-an", "-c:v", "libx264", "-preset", "fast",
       "-crf", "12" if RES == 1080 else "14", "-r", str(FPS), out)
    open(out + ".key", "w").write(key)
    return out


def stage_compose(shots, ev, end):
    segs = [render_shot(s) for s in shots]
    sc = W / 1920
    logo_i, logo_o = F.make_logo(int(230 * sc)), F.make_logo(int(250 * sc))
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
    fc.append(f"[{n + 2}:v]format=rgba,fade=t=in:st=0:d=1.2:alpha=1,setpts=PTS+{outro_logo_t:.3f}/TB[lo]")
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
