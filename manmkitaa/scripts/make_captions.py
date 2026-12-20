#!/usr/bin/env python3
"""Hindi captions (script text, not ASR) timed to the cleaned VO.
Writes build/captions.ass (burned in) and Samatva_hindi.srt (YouTube upload).

  python3 scripts/make_captions.py
"""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

# raw-file line starts (same as build_vo.py) to map in-line pauses onto the new timeline
RAW_START = [53.03, 58.15, 63.85, 69.71, 74.76, 78.85, 83.88, 88.20, 92.71, 97.19,
             103.46, 109.48, 114.00, 121.23]
# line -> list of (text, raw split pause (start,end) after this chunk or None)
SCRIPT = [
    [("सच बताऊं? तुम उस इंसान से नहीं थके हो,\\Nजो तुम्हें छोड़कर गया।", None)],
    [("तुम उससे थके हो...\\Nजिससे तुमने बिना कहे हज़ार उम्मीदें जोड़ ली थीं।", None)],
    [("कभी-कभी तुम सब कुछ ठीक करने की कोशिश करते हो,", (66.60, 67.20)),
     ("और फिर भी चीज़ें बिखर जाती हैं।", None)],
    [("मन भारी हो जाता है।", (70.89, 71.56)), ("लगता है जैसे गलती तुम्हारी ही थी।", None)],
    [("पर एक बार रुककर सोचो...", (76.14, 76.80)), ("क्या दुनिया सच में बिगड़ी है?", None)],
    [("या फिर सिर्फ़ वो तस्वीर टूटी है,\\Nजो तुमने अपने मन में बना रखी थी?", None)],
    [("मैं तुमसे ये नहीं कह रहा कि प्यार मत करो,\\Nया किसी से जुड़ो मत।", None)],
    [("खुलकर जियो। पूरी मेहनत करो।\\Nदिल से अपना काम करो।", None)],
    [("बस हर नतीजे को...\\Nअपने चैन की शर्त मत बनाओ।", None)],
    [("जो चीज़ जैसी है, जब तुम उसे वैसे ही मान लेते हो...\\Nतो फिर कुछ तुम्हें हरा नहीं पाता।", None)],
    [("अच्छा समय आएगा, तुम मुस्कुराओगे।", (105.73, 106.32)),
     ("बुरा समय आएगा, थोड़ा ठहर जाओगे।", None)],
    [("बस इतना ही समत्व है...", (111.03, 111.53)), ("किसी भी हाल में खुद को न खोना।", None)],
    [("सब कुछ अपने हाथ में रखने की ज़िद छोड़ दो।", (116.49, 117.04)),
     ("जो तुम्हारा है, वो शांत रहकर भी तुम्हारे पास ही रहेगा।", None)],
    [("अभी... बस एक गहरी सांस लो।", None)],
]

tm = json.load(open("audio/timings.json"))["lines"]
events = []
for i, chunks in enumerate(SCRIPT):
    off = tm[i]["start"] - RAW_START[i]
    t0 = tm[i]["start"] - 0.1
    for text, split in chunks:
        if split:
            t1 = split[0] + off + 0.2
            events.append((t0, t1, text)); t0 = split[1] + off - 0.1
        else:
            events.append((t0, tm[i]["end"] + 0.5, text))


def ass_t(s):
    h, s = divmod(s, 3600); m, s = divmod(s, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def srt_t(s):
    ms = round(s * 1000); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


# cream text, no outline, soft wide shadow; small-medium at bottom centre
ass = """[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Brand,Noto Serif Devanagari,78,&H0060B8DC,&H0060B8DC,&H00000000,&H96000000,1,0,0,0,100,100,1,0,1,0,2,5,0,0,0,1
Style: BrandSub,Noto Serif,26,&H00A9D2E6,&H00A9D2E6,&H00000000,&H96000000,0,0,0,0,100,100,9,0,1,0,1.5,5,0,0,0,1
Style: Tag,Noto Sans Devanagari,38,&H00D5E8F2,&H00D5E8F2,&H00000000,&H96000000,0,0,0,0,100,100,0.5,0,1,0,2,5,0,0,0,1
Style: Cap,Noto Sans Devanagari,46,&H00D5E8F2,&H00D5E8F2,&H00000000,&H96000000,0,0,0,0,100,100,0.5,0,1,0.6,2.2,2,160,160,78,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
for a, b, text in events:
    ass += f"Dialogue: 0,{ass_t(a)},{ass_t(b)},Cap,,0,0,0,,{{\\fad(350,350)\\blur0.6}}{text}\n"
# outro card text (left third; the right side stays clear for YouTube end-screen elements)
edl = json.load(open("build/edl.json"))
o, T = edl["end"], edl["total"]
TAGLINE = "मन की हर तह में, थोड़ा सुकून।"
for st, a, txt, y in [("Brand", 1.4, "मन की तह", 680), ("BrandSub", 1.8, "MAN KI TEH", 752),
                      ("Tag", 2.6, TAGLINE, 830)]:
    ass += (f"Dialogue: 1,{ass_t(o + a)},{ass_t(T - 0.2)},{st},,0,0,0,,"
            f"{{\\pos(560,{y})\\fad(900,1000)}}{txt}\n")
os.makedirs("build", exist_ok=True)
open("build/captions.ass", "w").write(ass)

srt = ""
for n, (a, b, text) in enumerate(events, 1):
    srt += f"{n}\n{srt_t(a)} --> {srt_t(b)}\n{text.replace(chr(92) + 'N', chr(10))}\n\n"
open("Samatva_hindi.srt", "w").write(srt)
print(f"{len(events)} caption events")
