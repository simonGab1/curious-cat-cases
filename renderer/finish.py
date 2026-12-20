"""Burn captions (positioned per line, clear of Hex) and mix voice + ambience -> final.mp4.

usage: python3 finish.py EPISODE_DIR [FRAMES_MP4]
Keeps the file under 95 MB, Windsor's upload limit being 100 MB.
"""
import json, os, subprocess, sys

ep = sys.argv[1]
frames = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ep, 'ep_frames.mp4')
caps = json.load(open(os.path.join(ep, 'captions.json')))
E = json.load(open(os.path.join(ep, 'episode.json')))
total = json.load(open(os.path.join(ep, 'timeline.json')))['total']
FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts')


def ts(t):
    t = max(0, t); return f'{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}'


ev = []
for c in caps:
    y = int(c['y'] * 1920)
    pop = r'{\an2\pos(540,%d)\fscx80\fscy80\t(0,90,\fscx108\fscy108)\t(90,160,\fscx100\fscy100)}' % y
    col = r'{\c&H47B5FF&}' if c['gold'] else ''
    ev.append(f"Dialogue: 0,{ts(c['start'])},{ts(c['end'])},Cap,,0,0,0,,{pop}{col}{c['text'].replace(chr(34), '')}")
# Hook card (owner, 2026-12-20): the thumbnail's hook text over the first 2.5 s, so the first frame stops the scroll
HOOK_END = 2.5
th = E.get('thumbnail') or {}
if th.get('text'):
    gold = {g.upper() for g in th.get('gold', [])}
    lines, cur = [], []
    for w in th['text'].upper().split():              # at most ~12 characters a line at this size
        if cur and len(' '.join(cur + [w])) > 12: lines.append(cur); cur = []
        cur.append(w)
    if cur: lines.append(cur)
    txt = r'\N'.join(' '.join((r'{\c&H47B5FF&}' + w + r'{\c&HFFFFFF&}') if w.strip('?!.,') in gold else w for w in ln) for ln in lines)
    pop = r'{\an5\pos(540,560)\fscx70\fscy70\t(0,120,\fscx106\fscy106)\t(120,200,\fscx100\fscy100)\fad(0,180)}'
    ev.insert(0, f"Dialogue: 1,{ts(0)},{ts(HOOK_END)},Hook,,0,0,0,,{pop}{txt}")
ass = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Hook,Archivo Black,132,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,0,0,0,0,100,100,2,0,1,11,4,5,60,60,0,1
Style: Cap,Archivo Black,96,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,0,0,0,0,100,100,1,0,1,8,3,2,60,60,430,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + '\n'.join(ev) + '\n'
cpath = os.path.join(ep, 'captions.ass'); open(cpath, 'w').write(ass)

out = os.path.join(ep, 'final.mp4')
snd = os.path.join(ep, 'audio', 'sound.wav')          # music + effects from sound.py; plain ambience if missing
bed_in = ['-i', snd] if os.path.exists(snd) else ['-f', 'lavfi', '-t', str(total), '-i', 'anoisesrc=color=brown:amplitude=0.5:seed=4']
bed_fx = '[2]volume=1.0[bg];' if os.path.exists(snd) else '[2]lowpass=f=380,highpass=f=40,tremolo=f=0.12:d=0.5,volume=0.09[bg];'
for crf in (20, 23, 26):
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', frames, '-i', os.path.join(ep, 'audio', 'voice.wav'),
                    *bed_in,
                    '-filter_complex',
                    bed_fx +
                    f"[1]apad[vo];[vo][bg]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.95[a];"
                    f"[0:v]ass={cpath}:fontsdir={FONTS}[v]",
                    '-map', '[v]', '-map', '[a]', '-t', f'{total:.3f}', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', str(crf),
                    '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out], check=True)
    mb = os.path.getsize(out) / 1e6
    if mb < 95: break
print(f'{len(ev)} captions, {mb:.1f} MB -> {out}')
