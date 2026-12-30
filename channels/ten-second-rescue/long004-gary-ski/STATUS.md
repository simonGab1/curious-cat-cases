# Ski trip pictures: where we are (2026-12-30)
- Free models (use_unlim, 0 credits): kling_image_4_0 (best mittens), seedream_v4_5 (best for edits), seedream_v5_lite. seedream_v5_pro is no longer free (2.5 credits). Max 8 at once; the queue is slow.
- How: sandbox `python3 ~/ski/b.py "<name=job id>" name:s name:l name` writes ~/ski/r.json (s = seedream 4.5, l = lite, none = kling), then generate_image_batch with {"ref": "sandbox:~/ski/r.json#/requests"}. After changing pictures.py: run it, push, curl prompts.json into the sandbox. Save with `python get.py name=hf_..._<job id>`.
- Never overwrite the hand fixes: p01_scene (grey rope erased), p01_3 and p01_4 (cropped), p08_scene (extra minibar erased).
- Good: all question pictures (p11 is built from p11_empty + layers), p01_2-4, p02_1-4, p04_1-3, p05_1-4, p09_1, p13_2.
- Redo: p01_1 (blocked by the filter twice), p04_4 (Gary is a giant: new prompt), mitten edits p04_1_fix and p05_2_fix.
- In the queue 14:58 UTC: p01_1:s p03_2 p03_3 p06_1:l p07_4:l p06_2:l p06_3:l p08_2:s
- Then: p03_1 p03_4, p06_4, p07_1-3, p08_1 p08_3 p08_4, p09_2-4, p10_1-4, p11_sleep p11_props p11_1-4, p12_1-4, p13_1 p13_3 p13_4, p14_1-4, p15_1-4, p16_1-4, p17_1-4, p18_1-4, home, camp, thumb1.
- After that: close-up check (closeup.py), the four review agents (owner approved), then Emma's voice.
