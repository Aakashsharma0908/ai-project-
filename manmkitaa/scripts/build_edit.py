#!/usr/bin/env python3
"""Samatva edit: 14 shots synced to audio/vo_clean.wav.

  python3 scripts/build_edit.py            # full render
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
    "krishna": "curves=all='0/0 0.8/0.77 1/0.94'",
}

# shot: (clip, src_in, src_out_max, grade, motion)
# motion: None | ("zoom", z0, z1) | ("zoom_fade", z0, z1)
SHOTS = [
    ("ripple_bowl",          0.0,  5.2, "indigo", None),   # 1  सच बताऊं?
    ("rain_glass",           0.0,  5.4, "indigo", None),   # 2  हज़ार उम्मीदें
    ("sand_fingers",         0.0,  8.04,"cool",   None),   # 3  बिखर जाती हैं
    ("man_dark_room_palm",   0.0,  8.04,"cool",   None),   # 4  मन भारी
    ("man_balcony_dusk_city",0.0,  8.04,"cool",   None),   # 5  क्या दुनिया बिगड़ी है?
    ("ripple_bowl",          5.2, 10.0, "indigo", None),   # 6  तस्वीर टूटी (distorted reflection)
    ("rain_glass",           5.4, 10.0, "indigo", None),   # 7  प्यार मत करो (warm gold drops)
    ("man_window_dust",      0.0,  8.04,"cool",   None),   # 8  खुलकर जियो
    ("man_balcony_hand_open",0.0,  8.04,"cool",   None),   # 9  शर्त मत बनाओ (letting go)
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
    return shots, end


def render_shot(s):
    out = f"build/shot{s['n']:02d}.mp4"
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
        # zoompan on a 4K upscale keeps the slow push sub-pixel smooth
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
    return out


def main():
    shots, end = plan()
    for s in shots:
        print(f"shot {s['n']:2d} {s['clip']:22s} start {s['start']:6.2f} len {s['len']:5.2f}"
              f" src_in {s['src_in']:5.2f} speed {s['speed']:.2f} dissolve {s['dissolve_in']}")
    print(f"total {end:.2f}s")
    if "--plan" in sys.argv:
        return
    os.makedirs("build", exist_ok=True)
    segs = [render_shot(s) for s in shots]

    # dissolve chain
    fc, prev = [], "[0:v]"
    for k in range(1, len(shots)):
        s = shots[k]
        lab = f"[x{k}]"
        fc.append(f"{prev}[{k}:v]xfade=transition=fade:duration={s['dissolve_in']}:"
                  f"offset={s['start']:.3f}{lab}")
        prev = lab
    fc.append(f"{prev}subtitles=build/captions.ass:fontsdir=/usr/share/fonts/truetype/noto,"
              f"trim=duration={end:.3f},format=yuv420p[v]")

    # audio: VO centred + ducked bed, clean fade to silence over the last 3.5s
    fc.append(f"[{len(segs)}:a]aformat=channel_layouts=stereo[vo]")
    fc.append(f"[{len(segs)+1}:a]aformat=channel_layouts=stereo[mu]")
    fc.append(f"[vo][mu]amix=inputs=2:normalize=0:duration=longest,"
              f"atrim=duration={end:.3f},afade=t=out:st={end-3.5:.3f}:d=3.5,"
              f"alimiter=limit=0.84:level=false[a]")
    cmd = ["ffmpeg", "-v", "error", "-y"]
    for p in segs:
        cmd += ["-i", p]
    cmd += ["-i", "audio/vo_clean.wav", "-i", "audio/music_bed.wav",
            "-filter_complex", ";".join(fc), "-map", "[v]", "-map", "[a]",
            "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-r", str(FPS),
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "320k", "-ar", "48000",
            "-movflags", "+faststart", "Samatva_draft_v1.mp4"]
    subprocess.run(cmd, check=True)
    json.dump({"shots": shots, "end": end}, open("build/edl.json", "w"), indent=1,
              ensure_ascii=False)
    print("wrote Samatva_draft_v1.mp4")


if __name__ == "__main__":
    main()
