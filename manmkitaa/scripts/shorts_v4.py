#!/usr/bin/env python3
"""Two vertical Shorts (1080x1920) cut from the Samatva v4 film.

  python3 -I scripts/shorts_v4.py      (needs build/v4 from a RES=2160 run of final_v4.py)

Short 1 "हिसाब"  : the man's pain -> Krishna names the hidden ledger -> "your expectation broke it".
                   Ends on a card pointing to part 2.
Short 2 "उत्तर"  : "तो क्या करूँ?" -> Gita 2.47 -> "करना कभी मत छोड़ना, बस हिसाब रखना छोड़ दो" -> समत्व.

Each shot of the film is re-framed for 9:16 from the 4K shot renders (a fixed centre or a slow pan),
then the film's dissolves, VFX overlay, audio and captions are re-used, re-timed for each Short.
"""
import json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
B, S = "build/v4", "build/shorts"
os.makedirs(S, exist_ok=True)
VW, VH, FPS = 1080, 1920, 24
CW = 1216                                   # 9:16 crop width out of a 3840x2160 shot


def run(cmd):
    subprocess.run(cmd, check=True)


def ff(*a):
    run(["ffmpeg", "-v", "error", "-y", *a])


# per-shot horizontal framing (centre as a fraction of width): fixed, or a slow pan (from, to)
FRAME = {1: 0.45, 2: (0.44, 0.62), 3: 0.50, 4: 0.45, 5: 0.55, 6: (0.62, 0.44), 7: 0.42, 8: 0.45,
         9: 0.55, 10: 0.37, 11: 0.53, 12: 0.42, 13: 0.50, 14: 0.45, 15: 0.60, 16: (0.28, 0.58),
         17: 0.38, 18: 0.50}

SHORTS = [
    dict(out="Samatva_Short1_Hisaab.mp4",
         video=[(0.0, 15.0), (19.3, 53.3)], hold=3.4,            # hold = frozen last frame for the card
         audio=[(0.0, 15.0), (19.3, 53.3), (15.6, 19.3)],         # tail: intro music + bell under the card
         tag="भाग 1 · हिसाब",
         card=["भाग 2 में…", "{g}श्री कृष्ण का उत्तर{/g}"]),
    dict(out="Samatva_Short2_Uttar.mp4",
         video=[(54.3, 112.3)], hold=0.0,
         audio=[(54.3, 109.1), (112.7, 116.2)],                   # tail: bansuri + mist, no voice
         tag="भाग 2 · श्री कृष्ण का उत्तर",
         card=["पूरी कहानी — {g}मन की तह{/g}", "Subscribe करें"]),
]
XF_V, XF_A, XF_TAIL = 0.8, 0.8, 0.3


# ----------------------------------------------------------------------------- 1. reframe shots
def reframe(s):
    n = s["n"]
    out = f"{S}/v_shot{n:02d}.mp4"
    f = FRAME[n]
    c0, c1 = (f, f) if isinstance(f, float) else f
    key = json.dumps([c0, c1, CW, 1])
    if os.path.exists(out) and open(out + ".key").read() == key:
        return out
    L = s["len"]
    u = f"min(t/{L:.3f},1)"
    x = f"clip(({c0}+({c1 - c0:.3f})*(3*pow({u},2)-2*pow({u},3)))*iw-{CW // 2},0,iw-{CW})"
    ff("-i", f"{B}/shot{n:02d}_2160.mp4",
       "-vf", f"crop={CW}:2160:'{x}':0,scale={VW}:{VH}:flags=lanczos,cas=0.2",
       "-c:v", "libx264", "-preset", "medium", "-crf", "12", "-pix_fmt", "yuv420p", "-an", out)
    open(out + ".key", "w").write(key)
    return out


def vertical_film(shots, upto):
    """the film's picture, vertical, clean (no captions/logo), shots 1..upto"""
    out = f"{S}/film_vertical.mp4"
    use = [s for s in shots if s["n"] <= upto]
    files = [reframe(s) for s in use]
    end = use[-1]["start"] + use[-1]["len"]
    key = json.dumps([[s["n"], s["start"]] for s in use] + [FRAME])
    if os.path.exists(out) and open(out + ".key").read() == key:
        return out, end
    fc, prev = [], "[0:v]"
    for k in range(1, len(use)):
        fc.append(f"{prev}[{k}:v]xfade=transition=fade:duration={use[k]['dissolve_in']}:"
                  f"offset={use[k]['start']:.3f}[x{k}]")
        prev = f"[x{k}]"
    n = len(use)
    fc.append(f"[{n}:v]crop=304:540:328:0,scale={VW}:{VH}:flags=bicubic,format=rgba[ov]")
    fc.append(f"{prev}[ov]overlay=0:0:format=auto:shortest=1,trim=duration={end:.3f},format=yuv420p[v]")
    cmd = ["ffmpeg", "-v", "error", "-y"]
    for p in files:
        cmd += ["-i", p]
    cmd += ["-i", f"{B}/overlay.mov", "-filter_complex", ";".join(fc), "-map", "[v]",
            "-c:v", "libx264", "-preset", "medium", "-crf", "12", "-r", str(FPS), out]
    run(cmd)
    open(out + ".key", "w").write(key)
    return out, end


# ----------------------------------------------------------------------------- 2. captions
def master_captions():
    ev = []
    for ln in open(f"{B}/captions.ass", encoding="utf-8"):
        m = re.match(r"Dialogue: \d+,([\d:.]+),([\d:.]+),(\w+),,0,0,0,,(.*)", ln.rstrip("\n"))
        if not m or m.group(3) not in ("Cap", "Man", "Shloka"):
            continue
        t = lambda s: sum(float(x) * k for x, k in zip(s.split(":"), (3600, 60, 1)))
        txt = re.sub(r"\{\\fad\(\d+,\d+\)\\blur0\.6\}", "", m.group(4))
        ev.append((t(m.group(1)), t(m.group(2)), m.group(3), txt))
    return ev


def ts(s):
    h, s = divmod(max(0, s), 3600); m, s = divmod(s, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


GOLD, CREAM = "{\\c&H5CB8E0&}", "{\\c&HD5E8F2&}"


def short_captions(sh, total, path):
    head = ("[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 0\n"
            "ScaledBorderAndShadow: yes\n\n[V4+ Styles]\n"
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
            "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, "
            "Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
            "Style: Cap,Noto Sans Devanagari,60,&H00D5E8F2,&H00D5E8F2,&H00000000,&H70000000,0,0,0,0,100,100,"
            "0,0,1,1.2,3.5,2,90,90,560,1\n"
            "Style: Man,Noto Sans Devanagari,57,&H00E6D8C8,&H00E6D8C8,&H00000000,&H70000000,0,0,0,0,100,100,"
            "0,0,1,1.2,3.5,2,90,90,560,1\n"
            "Style: Shloka,Noto Serif Devanagari,64,&H005CB8E0,&H005CB8E0,&H00000000,&H96000000,1,0,0,0,100,"
            "100,0,0,1,0.8,3.0,2,80,80,560,1\n"
            "Style: Tag,Noto Sans Devanagari,44,&H00D5E8F2,&H00D5E8F2,&H00000000,&H96000000,0,0,0,0,100,100,"
            "0,0,1,0.8,2.5,8,80,80,330,1\n"
            "Style: Card,Noto Serif Devanagari,66,&H00D5E8F2,&H00D5E8F2,&H00000000,&H96000000,1,0,0,0,100,"
            "100,0,0,1,0,2.5,5,60,60,0,1\n"
            "Style: Card2,Noto Sans Devanagari,48,&H00D5E8F2,&H00D5E8F2,&H00000000,&H96000000,0,0,0,0,100,"
            "100,0,0,1,0,2.2,5,60,60,0,1\n\n[Events]\n"
            "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
    # map master time -> short time through the video pieces
    maps, o = [], 0.0
    for k, (a, b) in enumerate(sh["video"]):
        maps.append((a, b, o - a))
        o += (b - a) - (XF_V if k < len(sh["video"]) - 1 else 0)
    body = ""
    card_t = total - 3.4
    for a, b, st, txt in master_captions():
        for pa, pb, off in maps:
            if pa - 0.3 <= a < pb:
                s0, s1 = max(a, pa) + off, min(b, pb) + off
                s1 = min(s1, card_t - 0.1)
                if s1 - s0 > 0.4:
                    fad = "\\fad(700,700)" if st == "Shloka" else "\\fad(300,350)"
                    body += f"Dialogue: 0,{ts(s0)},{ts(s1)},{st},,0,0,0,,{{{fad}\\blur0.6}}{txt}\n"
                break
    body += f"Dialogue: 1,{ts(0.25)},{ts(4.2)},Tag,,0,0,0,,{{\\fad(500,700)}}{sh['tag']}\n"
    l1, l2 = [c.replace("{g}", GOLD).replace("{/g}", CREAM) for c in sh["card"]]
    body += f"Dialogue: 1,{ts(card_t + 0.5)},{ts(total)},Card2,,0,0,0,,{{\\pos(540,1070)\\fad(600,0)}}{l1}\n"
    body += f"Dialogue: 1,{ts(card_t + 0.9)},{ts(total)},Card,,0,0,0,,{{\\pos(540,1160)\\fad(600,0)}}{l2}\n"
    open(path, "w", encoding="utf-8").write(body and head + body)


# ----------------------------------------------------------------------------- 3. assemble
def lufs_of(path):
    e = subprocess.run(["ffmpeg", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", e)[-1]), float(re.findall(r"Peak:\s+(-?[\d.]+)", e)[-1])


def make_logo(size):
    p = f"{S}/logo_{size}.png"
    ff("-i", "brand/logo_from_screenshot.png", "-vf",
       f"crop='min(iw,ih)':'min(iw,ih)',scale={size}:{size}:flags=lanczos,format=rgba,"
       f"geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='255*clip((W/2-1.5-hypot(X-W/2,Y-H/2))/1.5,0,1)'", p)
    return p


def build_short(sh, film):
    name = os.path.splitext(sh["out"])[0]
    # audio: pieces from the film's soundtrack, crossfaded, then -14 LUFS for Shorts
    aw = f"{S}/{name}_a.wav"
    cmd, fc = ["ffmpeg", "-v", "error", "-y"], []
    for k, (a, b) in enumerate(sh["audio"]):
        cmd += ["-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", f"{B}/soundtrack.wav"]
    prev = "[0:a]"
    for k in range(1, len(sh["audio"])):
        d = XF_TAIL if k == len(sh["audio"]) - 1 else XF_A
        fc.append(f"{prev}[{k}:a]acrossfade=d={d}:c1=qsin:c2=qsin[a{k}]")
        prev = f"[a{k}]"
    fc.append(f"{prev}afade=t=in:d=0.25[a]")
    run(cmd + ["-filter_complex", ";".join(fc), "-map", "[a]", "-c:a", "pcm_s24le", aw])
    i, _ = lufs_of(aw)
    an = f"{S}/{name}_an.wav"
    ff("-i", aw, "-af", f"volume={-14.0 - i:.2f}dB,alimiter=limit=0.83:attack=3:release=60:level=false,"
       f"areverse,afade=t=in:d=1.6,areverse", "-c:a", "pcm_s24le", an)
    alen = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                 "csv=p=0", an], capture_output=True, text=True).stdout)

    # picture
    vlen = sum(b - a for a, b in sh["video"]) - XF_V * (len(sh["video"]) - 1) + sh["hold"]
    total = min(vlen, alen)
    ass = f"{S}/{name}.ass"
    short_captions(sh, total, ass)
    logo = make_logo(300)
    cmd, fc = ["ffmpeg", "-v", "error", "-y"], []
    for a, b in sh["video"]:
        cmd += ["-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", film]
    nv = len(sh["video"])
    prev, o = "[0:v]", sh["video"][0][1] - sh["video"][0][0]
    for k in range(1, nv):
        fc.append(f"{prev}[{k}:v]xfade=transition=fade:duration={XF_V}:offset={o - XF_V:.3f}[x{k}]")
        prev = f"[x{k}]"
        o += sh["video"][k][1] - sh["video"][k][0] - XF_V
    card_t = total - 3.4
    fc.append(f"{prev}tpad=stop_mode=clone:stop_duration={sh['hold'] + 0.1:.2f},setpts=PTS-STARTPTS[pic]")
    fc.append(f"color=black:s={VW}x{VH}:r={FPS}:d={total:.3f},format=rgba,colorchannelmixer=aa=0.62,"
              f"fade=t=in:st={card_t:.3f}:d=1.0:alpha=1[dim]")
    fc.append("[pic][dim]overlay=0:0:format=auto[p1]")
    fc.append(f"[{nv}:v]format=rgba,fade=t=in:st=0:d=0.9:alpha=1,setpts=PTS+{card_t + 0.2:.3f}/TB[lg]")
    fc.append("[p1][lg]overlay=x=(W-w)/2:y=760-h/2:eof_action=pass[p2]")
    fc.append(f"[p2]ass={ass}:shaping=complex:fontsdir=/usr/share/fonts/truetype/noto,"
              f"vignette=angle=0.38,noise=c0s=5:c0f=t,fade=t=in:d=0.3,"
              f"fade=t=out:st={total - 0.6:.3f}:d=0.6,trim=duration={total:.3f},format=yuv420p[v]")
    cmd += ["-loop", "1", "-t", "3.4", "-i", logo, "-i", an,
            "-filter_complex", ";".join(fc), "-map", "[v]", "-map", f"{nv + 1}:a",
            "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-profile:v", "high", "-r", str(FPS),
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "320k", "-t", f"{total:.3f}",
            "-movflags", "+faststart", sh["out"]]
    run(cmd)
    print(f"wrote {sh['out']}  {total:.1f}s  audio {lufs_of(sh['out'])}")


def main():
    plan = json.load(open(f"{B}/plan.json"))
    shots = plan["shots"]
    upto = max(s["n"] for s in shots if s["start"] < max(b for sh in SHORTS for _, b in sh["video"]))
    film, end = vertical_film(shots, upto)
    print("vertical film", film, f"{end:.1f}s")
    for sh in SHORTS:
        if len(sys.argv) > 1 and sys.argv[1] not in sh["out"]:
            continue
        build_short(sh, film)


if __name__ == "__main__":
    main()
