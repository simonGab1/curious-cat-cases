# Ski trip pictures: where we are (2026-12-30)
- Free models (use_unlim, 0 credits): kling_image_4_0 (best mittens), seedream_v4_5 (best for edits), seedream_v5_lite. seedream_v5_pro is no longer free (2.5 credits). Max 8 at once; the queue is slow.
- How: sandbox `python3 ~/ski/b.py "<name=job id>" name:s name:l name` writes ~/ski/r.json (s = seedream 4.5, l = lite, none = kling), then generate_image_batch with {"ref": "sandbox:~/ski/r.json#/requests"}. After changing pictures.py: run it, push, curl prompts.json into the sandbox. Save with `python get.py name=hf_..._<job id>`.
- Never overwrite the hand fixes: p01_scene (grey rope erased), p01_3 and p01_4 (cropped), p08_scene (extra minibar erased).
- Good: all question pictures (p11 is built from p11_empty + layers), p01_2-4, p02_1-4, p03_2 (signs being removed), p03_3, p04_1-3, p05_1-4, p06_2-4, p07_2-4, p08_2, p09_1, p13_2.
- p01_1: make by hand from p01_scene (tip our own snowman over the edge, red rope around its belly). Do NOT paint a snowman: it came out like a film character.
- p08_scene in the sandbox is the hand-fixed picture (media id abf01c98-d480-4bc1-8bbe-8e244938882b).
- In the queue 15:32 UTC: p04_4 4e7afcc3, p03_1 78dbfb2b, p03_4:s 0f4921e8, p03_2_fix 6c1ca4be, p06_2_fix 31da1394, p06_1 2fc6b810, p08_3 2bedbbef, p08_4 c609cec8 (_fix replaces the picture without _fix)
- Then: p07_1, p08_1, p09_2-4, p10_1-4, p11_sleep p11_props p11_1-4, p12_1-4, p13_1 p13_3 p13_4, p14_1-4, p15_1-4, p16_1-4, p17_1-4, p18_1-4, home, camp, thumb1.
- After that: close-up check (closeup.py), the four review agents (owner approved), then Emma's voice.
