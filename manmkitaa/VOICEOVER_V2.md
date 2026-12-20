# Samatva: voiceover v2 (script + ElevenLabs guide)

What changes from v1, and why
1. **A hook before the first line**: a specific, relatable moment (2 a.m., the same thought again)
   pulls the viewer in during the first 3 seconds.
2. **Krishna speaks Sanskrit once, at the reveal.** Gita 2.47 and 2.48 are exactly what the video
   says ("don't make the result the condition of your peace", "this is samatva"). One whispered
   shloka over the reveal turns a calm talk into a divine moment.
3. **The breath is guided, not just mentioned**: "inhale… hold… let go", with real silence, so
   the viewer actually breathes. That is the moment people remember and share.
4. **The ending closes the loop** with the opening rain: the same window, but now calm.
5. Most of your original lines stay as they are.

Marks: `…` = short pause, `[pause 2s]` = longer silence (don't type this into ElevenLabs,
leave a gap between takes instead), **bold** = the word to lean on.

---

## Script

**[Shot 1: man at the rainy window, night]**
1. रात के दो बज रहे हैं… और तुम फिर से वही बात सोच रहे हो।
2. सच बताऊं? तुम उस इंसान से नहीं थके हो… जो तुम्हें छोड़कर गया।
3. तुम उससे थके हो… जिससे तुमने बिना कहे, **हज़ार उम्मीदें** जोड़ ली थीं।

**[INTRO: book opens, golden light, logo]**

4. कभी-कभी तुम सब कुछ ठीक करने की कोशिश करते हो… और फिर भी चीज़ें **बिखर** जाती हैं।
5. मन भारी हो जाता है। लगता है… जैसे गलती **तुम्हारी** ही थी।
6. पर एक बार रुककर सोचो… क्या दुनिया सच में बिगड़ी है?
7. या फिर सिर्फ़ वो **तस्वीर** टूटी है… जो तुमने अपने मन में बना रखी थी?
8. मैं तुमसे ये नहीं कह रहा कि प्यार मत करो… या किसी से जुड़ो मत।
9. खुलकर जियो। पूरी मेहनत करो। दिल से अपना काम करो।
10. बस हर नतीजे को… अपने **चैन की शर्त** मत बनाओ।

**[pause 1.5s: music drops to silence, clouds part, bell, KRISHNA REVEAL]**

11. *(whispered, slow, with echo)* कर्मण्येवाधिकारस्ते… मा फलेषु कदाचन।
12. तुम्हारा हक़ सिर्फ़ **कर्म** पर है… फल पर नहीं।
13. जो चीज़ जैसी है, जब तुम उसे वैसे ही मान लेते हो… तो फिर कुछ तुम्हें **हरा नहीं पाता**।
14. अच्छा समय आएगा, तुम मुस्कुराओगे। बुरा समय आएगा… थोड़ा ठहर जाओगे।
15. *(whispered)* समत्वं योग उच्यते।
16. बस इतना ही **समत्व** है… किसी भी हाल में, खुद को न खोना।
17. सब कुछ अपने हाथ में रखने की ज़िद छोड़ दो। जो तुम्हारा है… वो शांत रहकर भी, तुम्हारे पास ही रहेगा।

**[Breath: golden circle grows and shrinks on screen]**

18. अभी… बस एक **गहरी सांस** लो। `[pause 4s]`
19. थोड़ा रोको… `[pause 3s]`
20. और छोड़ दो। `[pause 3s]`

**[Back to the rainy window: rain still falling, he looks up, calm]**

21. बारिश अब भी हो रही है… पर अब वो शोर नहीं लगती।
22. *(very soft)* मैं यहीं हूँ।

**[OUTRO: Krishna walks toward the light, logo, Subscribe]**

---

## ElevenLabs: how to record it so it sounds alive

**The biggest fix: paste only the Hindi lines.** In v1 the prompt was pasted into the text box,
so the first 53 seconds were the AI reading the instructions in English.

1. **Generate in 4 parts, not one long take**: lines 1–3, 4–10, 11–17, 18–22. Short takes keep
   the emotion fresh. Generate each part 3 times and keep the best one.
2. **Voice**: a deeper, warmer, slightly older male voice. Avoid "narrator" or "announcer" voices.
3. **Settings** (names can differ by version):
   - Stability: **35–45%**. Lower = more feeling. Below 30 it starts to wobble.
   - Similarity / clarity: about 75%.
   - Style / exaggeration: 15–25%.
   - Speed: **0.85–0.9**.
4. **Pauses**: write `…` where you want him to breathe. Don't write "(pause)" or English words.
5. **Whisper lines (11, 15, 22)**: if your model supports audio tags, put `[whispers]` before
   the line. If it doesn't, generate those lines on their own with Stability around 30%, and I
   will make them sound whispered and echoing in the edit.
6. **Sanskrit**: if the voice stumbles on कर्मण्येवाधिकारस्ते, try writing it as
   कर्मण्ये-वाधिकारस्ते or in two parts: "कर्मण्येव… अधिकारस्ते"
7. Send me the 4 files as they come out; I'll clean them, add the pauses and the divine echo.
