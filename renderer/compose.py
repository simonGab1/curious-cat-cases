"""Burn word captions, add voice + ambient bed -> final MP4.

usage: python3 compose.py EPISODE_DIR
"""
import json, re, subprocess, sys

ep = sys.argv[1]
tl = json.load(open(f'{ep}/timeline.json'))
words = tl['words']
GOLD = re.compile(r'\d|^(ship|lights|ghosts|engine|ripple|shakes|smuggler|freighter|witness)', re.I)


def ts(t):
    t = max(0, t); h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f'{h}:{m:02d}:{s:05.2f}'


# chunks: tiny words ride with the next word
chunks, cur = [], []
for w in words:
    cur.append(w)
    clean = re.sub(r'[^A-Za-z0-9]', '', w['w'])
    if len(clean) > 3 or w['w'][-1:] in '.,?!:' or len(cur) == 2:
        chunks.append(cur); cur = []
if cur: chunks.append(cur)

events = []
for i, c in enumerate(chunks):
    start = c[0]['start']
    end = chunks[i + 1][0]['start'] if i + 1 < len(chunks) else c[-1]['end'] + 0.4
    end = min(end, c[-1]['end'] + 0.6)
    text = ' '.join(x['w'] for x in c).strip('"').rstrip(',.:;')
    text = text.replace('"', '')
    gold = any(GOLD.search(x['w'].strip('"')) for x in c)
    col = r'{\c&H47B5FF&}' if gold else ''
    pop = r'{\fscx80\fscy80\t(0,90,\fscx108\fscy108)\t(90,160,\fscx100\fscy100)}'
    events.append(f'Dialogue: 0,{ts(start)},{ts(end)},Cap,,0,0,0,,{pop}{col}{text}')

ass = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Archivo Black,96,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,0,0,0,0,100,100,1,0,1,8,3,2,60,60,430,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + '\n'.join(events) + '\n'
open(f'{ep}/captions.ass', 'w').write(ass)

dur = tl['total']
out = f'{ep}/final.mp4'
cmd = ['ffmpeg', '-y', '-v', 'error', '-i', f'{ep}/frames.mp4', '-i', f'{ep}/audio/voice_final.wav',
       '-f', 'lavfi', '-t', str(dur), '-i', 'anoisesrc=color=brown:amplitude=0.5:seed=4',
       '-filter_complex',
       f"[2]lowpass=f=380,highpass=f=40,tremolo=f=0.12:d=0.5,volume=0.09,afade=t=in:d=1.5,afade=t=out:st={dur - 1.5}:d=1.5[bg];"
       f"[1][bg]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.95[a];"
       f"[0:v]ass={ep}/captions.ass[v]",
       '-map', '[v]', '-map', '[a]', '-t', str(dur), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p',
       '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out]
subprocess.run(cmd, check=True)
print(len(events), 'caption events ->', out)
