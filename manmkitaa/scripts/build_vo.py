#!/usr/bin/env python3
"""Cut the 14 script lines out of the raw ElevenLabs file, drop the
prompt read-out (0-53s), and rebuild the VO with the director's pauses.
Writes vo_clean.wav and timings.json (line start/end on the new timeline)."""
import json, subprocess, sys
src, outdir = sys.argv[1], sys.argv[2]

# (start, end) of each line in the RAW file, from silencedetect -40dB/0.5s
LINES = [(53.03,57.33),(58.15,62.89),(63.85,68.85),(69.71,73.84),(74.76,78.22),
         (78.85,82.97),(83.88,87.58),(88.20,92.00),(92.71,96.50),(97.19,102.74),
         (103.46,108.74),(109.48,113.37),(114.00,120.57),(121.23,124.10)]
PAUSE = [1.5,2.0,1.5,2.0,1.5,2.0,1.5,1.5,2.0,2.0,1.5,2.0,2.0,0.0]
LEAD, PAD = 0.5, 0.06          # VO enters at 0.5s; keep 60ms around each cut

parts, t, timings = [], LEAD, []
f = [f"anullsrc=r=48000:cl=mono:d={LEAD}[lead]"]
labels = ["[lead]"]
for i,((a,b),p) in enumerate(zip(LINES,PAUSE)):
    a, b = a-PAD, b+PAD
    d = b-a
    f.append(f"[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS,aresample=48000,"
             f"afade=t=in:d=0.02,afade=t=out:st={d-0.04}:d=0.04[l{i}]")
    labels.append(f"[l{i}]")
    timings.append({"line":i+1,"start":round(t+PAD,3),"end":round(t+d-PAD,3)})
    t += d
    if p:
        f.append(f"anullsrc=r=48000:cl=mono:d={p-2*PAD}[p{i}]"); labels.append(f"[p{i}]")
        t += p-2*PAD
f.append("".join(labels)+f"concat=n={len(labels)}:v=0:a=1,"
         "highpass=f=80,deesser=i=0.4,"
         "loudnorm=I=-16:TP=-1.5:LRA=7[out]")
subprocess.run(["ffmpeg","-v","error","-y","-i",src,"-filter_complex",";".join(f),
                "-map","[out]","-ar","48000","-ac","1",f"{outdir}/vo_clean.wav"],check=True)
json.dump({"lines":timings,"vo_end":round(t,3)},open(f"{outdir}/timings.json","w"),indent=1)
for x in timings: print(x)
print("VO length", round(t,2))
