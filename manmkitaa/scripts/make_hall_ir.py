#!/usr/bin/env python3
"""3.8s dark stereo hall impulse response (45 ms pre-delay) -> build/hall_ir.wav"""
import numpy as np, subprocess, os
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sr=48000; rng=np.random.default_rng(3); n=int(3.8*sr); t=np.arange(n)/sr; pre=int(0.045*sr)
def ch():
    x=rng.normal(0,1,n)*np.exp(-t/1.1); y=np.zeros(n); a=0.0
    for i in range(n):
        c=0.55+0.4*min(t[i]/2,1); a=c*a+(1-c)*x[i]; y[i]=a
    return np.concatenate([np.zeros(pre),y])[:n]
ir=np.stack([ch(),ch()],1); ir/=np.sqrt((ir**2).sum(0)).max()
os.makedirs("build",exist_ok=True)
subprocess.run(["ffmpeg","-v","error","-y","-f","f32le","-ar",str(sr),"-ac","2","-i","-","build/hall_ir.wav"],input=ir.astype(np.float32).tobytes(),check=True)
