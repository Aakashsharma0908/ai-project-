# Handover: Man Ki Teh (मन की तह) AI video work

Read this first. It explains who the user is, what has been built, what exists, what went wrong, and what to do next.

## 1. The user and how to work with them
- Runs the YouTube channel **मन की तह / Man Ki Teh (@ManKiTeh)**: calm, cinematic Hindi videos built on the Bhagavad Gita. Also has an English YouTube channel, and is building an **Upwork profile as an AI creator / AI ad maker**.
- Speaks Hindi/Hinglish. **Reply in Hinglish (Devanagari + English terms).** Keep messages short and concrete.
- Often works from a **phone**: files sent as plain attachments may not be downloadable in the app. Send videos as a video player (display "render"), keep sizes small enough for the chat limit (about 400 MB), and tell them to use a laptop for the big masters.
- Wants **high quality only**. Do not hand back low-quality "small" versions unless asked.
- Wants to see a **preview first, then the final**. Check every frame before delivering.
- When they say "just tell me your thoughts", do **not** build anything yet. Answer, then ask which step to start.
- Never put the user's email or personal details into outside services.
- **Thumbnails must not show Shri Krishna.** His reveal is a surprise inside the video.

## 2. What exists (finished)
Video 1, **"Samatva" (Gita 2.47, expectations vs acceptance)**, the "हिसाब" (hidden ledger) story:
- Full film: 3840x2160, 24 fps, 2:19.6, -16 LUFS. Master `Samatva_v4_4K.mp4` (3.8 GB), upload copy `Samatva_v4_4K_send.mp4` (353 MB).
- Two vertical Shorts (1080x1920): `Samatva_Short1_Hisaab.mp4` (52 s, part 1) and `Samatva_Short2_Uttar.mp4` (58 s, part 2). Audio -14 LUFS.
- Two thumbnails (no Krishna): `thumbnails/Samatva_thumb_A.jpg` (man + silent phone, "दिल किसने तोड़ा?"), `_B.jpg` (glowing Gita, "हिसाब रखना छोड़ दो").
- Hindi subtitles `Samatva_v4_hindi.srt`.
- Upload copy (titles, descriptions, hashtags, tags, credits for the film and both Shorts): `YOUTUBE_UPLOAD.md`. Credits: `CREDITS.md`.
- Guidelines for any future reel/ad: `REEL_GUIDELINES.md`.

Story (script is in the code, `scripts/final_v4.py`, LINES): a man cooks a hidden "ledger" in his mind, feels his heart break when a friend is silent. Krishna explains the ledger and Gita 2.47: "करना कभी मत छोड़ना… बस हिसाब रखना छोड़ दो." Two voices: the man's inner voice and Krishna. The idea was inspired by a reference video but **is not copied** (no copied lines, no imitated voice).

## 3. Repo and what is NOT in it
- GitHub repo `aakashsharma0908/ai-project-`, folder `manmkitaa/`, branch `claude/adoring-albattani-mqfokd`. The repo is **public**.
- In the repo: `scripts/`, the `.md` files, `thumbnails/`, small previews.
- **Not in the repo** (gitignored): `raw/` (AI clips, voice takes, music, SFX), `build/`, all `.mp4`. So the pipeline cannot render in a fresh account until the user supplies those files. Ask for them: the 17 AI clips, the voice takes (`raw/vo4_final/*.mp3`), the music and SFX listed in `CREDITS.md`, and the logo.
- The original logo PNG was never received (only a 216 px screenshot crop `brand/logo_from_screenshot.png`). Ask for a transparent PNG.

## 4. Pipeline (ffmpeg + Python/numpy)
Run from `manmkitaa/`:
```
RES=1080 python3 -I scripts/final_v4.py [--plan|--captions|--audio]   # preview 1080p
RES=2160 python3 -I scripts/final_v4.py                               # 4K master
python3 -I scripts/shorts_v4.py                                       # both Shorts (needs the 4K shot renders)
python3 -I scripts/thumbnail_v4.py                                    # thumbnails
```
- `scripts/final.py` holds shared helpers (grades, bloom, logo, loudness). `final_v4.py` is the film. `shorts_v4.py` re-frames each shot to 9:16 and reuses the film's audio and captions.
- Stages: voice (ElevenLabs takes cut by energy scan, FX) → timeline (SEQ gaps) → shot plan (20 shots) → captions (ASS) → VFX overlay (numpy RGBA, alpha-composited so it can never wash to white) → mix (numpy, ducking, LUFS) → compose (xfade dissolves, vignette, grain, x264).
- **Rendering is slow.** 4K takes over an hour; a Short ~20 min. Run in the background with the longest timeout (7,200,000 ms). A 30-minute default timeout killed several renders.
- Verify with frame grids (look at them) and `ebur128` (film -16 LUFS, peak -2 dBFS).

## 5. Voices and audio
- ElevenLabs, model **eleven_v4**, inline tags such as `[tired, softly]`. Generate inside a flow created in the user's own account.
- Krishna: **"Amogh M – Warm, Natural Friend"** (`FuNEroZdMQWScvkSu4Xt`). Man: **"Laksh – Soft and Emotional"** (`X0Kc6dUd5Kws5uwEyOnL`).
- Krishna must sound **divine**: rubberband tempo 0.95, pitch 0.955, formant preserved; EQ +2.8 dB at 150 Hz, -2.2 dB at 3.3 kHz; hall reverb (3.8 s impulse response, wet 0.26; shloka 0.50; whisper 0.42); a detuned double at 0.16 gain. The man is dry and close.
- Levels per line: man -19.5 LUFS, Krishna -18, whisper -19; final -16 LUFS (YouTube), -14 for Shorts.
- Paste **only Hindi text** into voice tools. A previous tool read the English voice description aloud.
- Check each take by transcription (faster-whisper, pass a numpy float32 array; the `av` library fails on file paths).
- Music/SFX: bansuri (poshpony, Pixabay), Gentle Bloom (olele44, Pixabay), tanpura (sankalp, freesound.org/s/155500, **CC BY 4.0, credit mandatory**), bell (nahmandub, CC0), Pixabay SFX. Keep a soft tanpura only under the shloka, no beats.

## 6. Look and brand
- 16:9 for the film. Indigo/twilight grade with warm gold accents; deep navy + gold is the brand (logo: navy circle, gold ring, open glowing book).
- Soft dissolves, slow Krishna push-ins, no hype. Captions in minimal cream (man: cooler grey-blue; shloka: gold serif). Fonts: Noto Sans/Serif Devanagari.
- libass breaks Devanagari if `Spacing` is not 0. Use `shaping=complex`.
- Visuals are AI-generated: Google Flow (the man), Meta AI (Krishna and scenery). Clips are about 720p, upscaled with lanczos + light sharpen (not true AI upscaling).

## 7. Lessons learned (do not repeat)
- A script that only consoles does not teach. Show a **universal problem and its solution through one person**, in simple words, with one shloka.
- **VFX particles (white dots) look bad on the man's shots.** Keep particles only on Krishna shots, light, strongest at his arrival. Not yet fixed in the delivered files.
- The Meta/Gemini **sparkle watermark** is faintly visible in a corner of some clips. Regenerate those clips without it before using the video as a portfolio piece.
- Captions on bright backgrounds need a dark shadow (BackColour `&H60000000`, Outline 0.9, Shadow 3.0).
- `minterpolate` only for speed below 0.93 and never on faces. Prefer `setpts` for 0.93–0.999.
- Never `rm -f $VAR/*` with an unguarded variable.

## 8. Still to do
1. Remove particles from all man shots and re-render the 4K film and both Shorts, then upload (film first, Short 1, then Short 2 a day or two later; link them).
2. Regenerate watermarked clips; replace weak upscaled shots if possible.
3. **English version** of the film (same visuals): rewrite the script in English (not word-for-word; "हिसाब" becomes "the hidden ledger / keeping score"; the shloka stays Sanskrit with an English caption), new English voices, new captions, new title, thumbnail and description. Check ElevenLabs credits first and show the script to the user before generating.
4. Make 2–3 **short AI ad samples** (15–30 s, vertical) for Upwork.
5. Get the original transparent logo PNG.

## 9. Making work Upwork-ready
- Show it as a portfolio sample only with honest labels: "AI-generated visuals and voices", the tools used, and what the user did (concept, script, direction, edit).
- Never present it as client work. For real client work, get the client's permission, including faces, phone numbers and brand names.
- Check each tool's terms for commercial use (Google Flow, Meta AI, ElevenLabs plan). Check music licences and keep the CC BY credit.
- No watermarks, a transparent logo, an English version, and follow `REEL_GUIDELINES.md`.
- The user's first ad sample (All Solution Beauty Care, 27 s) was rated about 6.5/10: strong bridal opening, but a slow hook, unreadable captions, a letterboxed microblading shot, a cropped storefront shot, a white logo box, and a faint sparkle watermark. The guidelines file lists the fixes.
