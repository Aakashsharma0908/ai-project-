#!/usr/bin/env python3
"""Samatva edit: 14 shots synced to audio/vo_clean.wav.

  python3 scripts/build_edit.py --plan && python3 scripts/make_captions.py && python3 scripts/make_mix.py && python3 scripts/build_edit.py
  python3 scripts/build_edit.py --plan     # print the shot plan only

Needs raw/*.mp4 (see SHOTS), audio/vo_clean.wav, audio/timings.json,
audio/music_bed.wav (scripts/make_music.py) and build/captions.ass
(scripts/make_captions.py).
"""
import json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
FPS, W, H = 24, 1920, 1080
TAIL = 3.0                      # hold after the final word
OUTRO = 9.0                     # brand end card (YouTube end-screen space on the right)
INTRO_LOGO_T = None             # set in plan(): in the pause after line 1
OUT = os.environ.get("OUT", "Samatva_draft_v3.mp4")
AUDIO = os.environ.get("AUDIO", "audio/mix_v3.wav")

# grade presets -------------------------------------------------------------
# "indigo": nature clips that are already cool; nudge toward the Krishna look.
# "cool":   warm daylight clips with the man; pull hard into twilight indigo
#           while keeping skin and bokeh faintly golden (highlights stay warm).
# "krishna": Midjourney/Meta Krishna clips; only a soft highlight roll-off.
GRADES = {
    "indigo": "colorbalance=rs=-0.04:bs=0.06:rm=-0.02:bm=0.03:rh=0.02:bh=-0.01,"
              "eq=saturation=0.95:gamma=0.97,curves=all='0/0 0.75/0.70 1/0.92'",
    "cool":   "colorbalance=rs=-0.12:gs=-0.03:bs=0.14:rm=-0.08:gm=-0.02:bm=0.10:"
              "rh=0.03:bh=-0.04,eq=brightness=-0.04:saturation=0.82:gamma=0.88,"
              "curves=all='0/0 0.5/0.42 1/0.85'",
    "cooler": "colorbalance=rs=-0.16:gs=-0.04:bs=0.18:rm=-0.11:gm=-0.03:bm=0.13:"
              "rh=0.0:bh=-0.02,eq=brightness=-0.06:saturation=0.74:gamma=0.84,"
              "curves=all='0/0 0.5/0.40 1/0.82'",
    "krishna": "curves=all='0/0 0.8/0.77 1/0.94'",
}

# shot: (clip, src_in, src_out_max, grade, motion)
# motion: None | ("zoom", z0, z1) | ("zoom_fade", z0, z1)
SHOTS = [
    ("man_rain_window_night",0.0,  8.04,"indigo", None),   # 1  सच बताऊं?
    ("rain_glass",           0.0,  5.4, "indigo", None),   # 2  हज़ार उम्मीदें
    ("sand_fingers",         0.0,  8.04,"cool",   None),   # 3  बिखर जाती हैं
    ("man_dark_room_palm",   0.0,  8.04,"cool",   None),   # 4  मन भारी
    ("man_balcony_dusk_city",0.0,  8.04,"cool",   None),   # 5  क्या दुनिया बिगड़ी है?
    ("ripple_bowl",          2.0, 10.0, "indigo", None),   # 6  तस्वीर टूटी (distorted reflection)
    ("rain_glass",           5.4, 10.0, "indigo", None),   # 7  प्यार मत करो (warm gold drops)
    ("man_window_dust",      0.0,  8.04,"cool",   None),   # 8  खुलकर जियो
    ("man_balcony_hand_open",0.0,  8.04,"cooler", None),   # 9  शर्त मत बनाओ (letting go)
    ("lake_horizon_sunrise", 0.0, 10.0, "indigo", None),   # 10 जो चीज़ जैसी है
    ("krishna_ghat_medium",  0.0, 10.0, "krishna",("zoom", 1.00, 1.05)),  # 11
    ("krishna_closeup",      0.0, 10.0, "krishna",("zoom", 1.00, 1.04)),  # 12
    ("krishna_flute",        0.0, 10.0, "krishna",None),                  # 13 hold still
    ("krishna_mist_fade",    None, 8.6, "krishna",("zoom_fade", 1.04, 1.00)),  # 14
]
DISSOLVE = {k: 1.0 for k in range(2, 15)}
DISSOLVE[11] = 1.5              # Krishna reveal breathes longer


def plan():
    tm = json.load(open("audio/timings.json"))["lines"]
    end = tm[-1]["end"] + TAIL
    b = [0.0] + [(tm[k-1]["end"] + tm[k]["start"]) / 2 for k in range(1, 14)] + [end]
    d = [0.0] + [DISSOLVE[k] for k in range(2, 15)] + [0.0]   # d[i]: into shot i (0-based)
    shots = []
    for i, (clip, a, bmax, grade, motion) in enumerate(SHOTS):
        length = (b[i+1] - b[i]) + d[i]/2 + d[i+1]/2
        if a is None:                       # end-aligned (outro fades to black in-clip)
            a = max(0.0, bmax - length)
        span = bmax - a
        speed = min(1.0, span / length)
        used = length * speed
        a += (span - used) / 2 if speed == 1.0 and SHOTS[i][1] is not None else 0
        shots.append(dict(n=i+1, clip=clip, src_in=round(a, 3), speed=round(speed, 3),
                          len=round(length, 3), start=round(b[i] - d[i]/2, 3),
                          dissolve_in=d[i], grade=grade, motion=motion))
    return shots, end, tm



def render_shot(s):
    out = f"build/shot{s['n']:02d}.mp4"
    key = json.dumps({k: s[k] for k in ("clip", "src_in", "speed", "len", "grade", "motion")}
                     | {"g": GRADES[s["grade"]]})
    if os.path.exists(out) and os.path.exists(out + ".key") and open(out + ".key").read() == key:
        return out                                      # unchanged since last render
    n_frames = round(s["len"] * FPS)
    src_span = s["len"] * s["speed"] + 0.2
    f = [f"trim=start={s['src_in']}:duration={src_span:.3f}", "setpts=PTS-STARTPTS"]
    if s["speed"] < 0.995:
        f += [f"setpts=PTS/{s['speed']}",
              f"minterpolate=fps={FPS}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1"]
    f += [f"fps={FPS}"]
    m = s["motion"]
    if m:
        z0, z1 = m[1], m[2]
        f += [f"scale=3840:2160:flags=lanczos",
              f"zoompan=z='{z0}+({z1}-{z0})*on/{n_frames-1}':"
              f"x='(iw-iw/zoom)/2':y='(ih-ih/zoom)/2':d=1:s={W}x{H}:fps={FPS}"]
    else:
        f += [f"scale={W}:{H}:flags=lanczos"]
    f += [GRADES[s["grade"]], "setsar=1", f"trim=end_frame={n_frames}"]
    if m and m[0] == "zoom_fade":
        f += [f"fade=t=out:st={s['len']-2.5:.3f}:d=2.5"]
    f += ["format=yuv420p"]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"raw/{s['clip']}.mp4",
                    "-vf", ",".join(f), "-an", "-c:v", "libx264", "-preset", "fast",
                    "-crf", "12", "-r", str(FPS), out], check=True)
    open(out + ".key", "w").write(key)
    return out


def make_logo():
    """round-masked logo from brand/ (original if present, else the screenshot crop)"""
    src = "brand/logo.png" if os.path.exists("brand/logo.png") else "brand/logo_from_screenshot.png"
    for size in (220, 280):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-vf",
                        f"crop='min(iw,ih)':'min(iw,ih)',scale={size}:{size}:flags=lanczos,format=rgba,"
                        f"geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':"
                        f"a='255*clip((W/2-1.5-hypot(X-W/2,Y-H/2))/1.5,0,1)'",
                        f"build/logo_{size}.png"], check=True)


def render_outro():
    """navy radial-gradient card + logo; text comes from captions.ass"""
    import numpy as np
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.hypot((x - 560) / W, (y - 470) / H)
    c0, c1 = np.array([28, 34, 78]), np.array([5, 6, 18])         # indigo -> near-black
    k = np.clip(r / 0.75, 0, 1)[..., None] ** 1.2
    img = (c0 * (1 - k) + c1 * k).astype(np.uint8)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                    "-i", "-", "build/outro_bg.png"], input=img.tobytes(), check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-t", str(OUTRO), "-i", "build/outro_bg.png",
                    "-loop", "1", "-t", str(OUTRO), "-i", "build/logo_280.png", "-filter_complex",
                    f"[1:v]fade=t=in:st=0.6:d=1.2:alpha=1[l];[0:v][l]overlay=x=560-140:y=300,"
                    f"fade=t=in:st=0:d=0.8,fade=t=out:st={OUTRO-1.2}:d=1.2,fps={FPS},format=yuv420p",
                    "-c:v", "libx264", "-preset", "fast", "-crf", "12", "-r", str(FPS),
                    "build/outro.mp4"], check=True)
    return "build/outro.mp4"


def main():
    shots, end, tm = plan()
    intro_t = round(tm[0]["end"] + 0.15, 3)
    total = end + OUTRO
    for s in shots:
        print(f"shot {s['n']:2d} {s['clip']:22s} start {s['start']:6.2f} len {s['len']:5.2f}"
              f" src_in {s['src_in']:5.2f} speed {s['speed']:.2f} dissolve {s['dissolve_in']}")
    print(f"film {end:.2f}s + outro {OUTRO}s = {total:.2f}s; logo intro at {intro_t}s")
    os.makedirs("build", exist_ok=True)
    json.dump({"shots": shots, "end": end, "total": total, "intro_logo_t": intro_t},
              open("build/edl.json", "w"), indent=1, ensure_ascii=False)
    if "--plan" in sys.argv:
        return
    make_logo()
    segs = [render_shot(s) for s in shots]
    outro = render_outro()

    fc, prev = [], "[0:v]"
    for k in range(1, len(shots)):
        s = shots[k]
        fc.append(f"{prev}[{k}:v]xfade=transition=fade:duration={s['dissolve_in']}:"
                  f"offset={s['start']:.3f}[x{k}]")
        prev = f"[x{k}]"
    n = len(segs)
    fc.append(f"{prev}trim=duration={end:.3f},setpts=PTS-STARTPTS[film]")
    fc.append(f"[film][{n}:v]concat=n=2:v=1:a=0[cut]")
    # logo intro: 2.6s in the pause after line 1, fades in/out over the picture
    fc.append(f"[{n+1}:v]format=rgba,fade=t=in:st=0:d=0.7:alpha=1,"
              f"fade=t=out:st=1.8:d=0.8:alpha=1,setpts=PTS+{intro_t}/TB[lg]")
    fc.append(f"[cut][lg]overlay=x=(W-w)/2:y=(H-h)/2-60:eof_action=pass,"
              f"ass=build/captions.ass:shaping=complex:fontsdir=/usr/share/fonts/truetype/noto,"
              f"trim=duration={total:.3f},format=yuv420p[v]")
    cmd = ["ffmpeg", "-v", "error", "-y"]
    for p in segs + [outro]:
        cmd += ["-i", p]
    cmd += ["-loop", "1", "-t", "2.6", "-i", "build/logo_220.png", "-i", AUDIO,
            "-filter_complex", ";".join(fc), "-map", "[v]", "-map", f"{n+2}:a",
            "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-r", str(FPS),
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "320k", "-ar", "48000",
            "-t", f"{total:.3f}", "-movflags", "+faststart", OUT]
    subprocess.run(cmd, check=True)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
