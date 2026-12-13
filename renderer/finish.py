"""Burn captions (positioned per line, clear of Hex) and mix voice + ambience -> final.mp4.

usage: python3 finish.py EPISODE_DIR [FRAMES_MP4]
Keeps the file under 95 MB, Windsor's upload limit being 100 MB.
"""
import json, os, subprocess, sys

ep = sys.argv[1]
frames = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ep, 'ep_frames.mp4')
caps = json.load(open(os.path.join(ep, 'captions.json')))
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
ass = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Archivo Black,96,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,0,0,0,0,100,100,1,0,1,8,3,2,60,60,430,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + '\n'.join(ev) + '\n'
cpath = os.path.join(ep, 'captions.ass'); open(cpath, 'w').write(ass)

out = os.path.join(ep, 'final.mp4')
for crf in (20, 23, 26):
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', frames, '-i', os.path.join(ep, 'audio', 'voice.wav'),
                    '-f', 'lavfi', '-t', str(total), '-i', 'anoisesrc=color=brown:amplitude=0.5:seed=4',
                    '-filter_complex',
                    f"[2]lowpass=f=380,highpass=f=40,tremolo=f=0.12:d=0.5,volume=0.09,afade=t=in:d=1.2,afade=t=out:st={total - 1.2:.2f}:d=1.2[bg];"
                    f"[1]apad[vo];[vo][bg]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.95[a];"
                    f"[0:v]ass={cpath}:fontsdir={FONTS}[v]",
                    '-map', '[v]', '-map', '[a]', '-t', f'{total:.3f}', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', str(crf),
                    '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out], check=True)
    mb = os.path.getsize(out) / 1e6
    if mb < 95: break
print(f'{len(ev)} captions, {mb:.1f} MB -> {out}')
