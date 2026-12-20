#!/usr/bin/env bash
# Divine voice treatment of audio/vo_clean.wav.
#   A: warm EQ + soft temple-hall reverb
#   B: A + pitch down ~1 semitone (formants preserved)   <- used in v2
# Usage: scripts/divine_voice.sh [A|B]
set -euo pipefail
cd "$(dirname "$0")/.."
V=${1:-B}
mkdir -p build
[ -f build/hall_ir.wav ] || python3 -I scripts/make_hall_ir.py
EQ="equalizer=f=180:t=q:w=0.8:g=2.5,equalizer=f=3200:t=q:w=1.2:g=-1.8,highshelf=f=9500:g=1.5"
P=""; [ "$V" = B ] && P="rubberband=pitch=0.944:formant=preserved:pitchq=quality,"
ffmpeg -v error -y -i audio/vo_clean.wav -i build/hall_ir.wav -filter_complex \
 "[0:a]${P}${EQ},aformat=channel_layouts=stereo,asplit[d][dd];[d][1:a]afir=dry=10:wet=10[w];[w]volume=0.22[wv];[dd][wv]amix=inputs=2:normalize=0,loudnorm=I=-16:TP=-1.5[o]" \
 -map "[o]" -ar 48000 "audio/vo_divine_$V.wav"
echo "wrote audio/vo_divine_$V.wav"
