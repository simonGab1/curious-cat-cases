"""Automatic QA on a finished episode video, before it goes to the owner's review.

Runs the machine-checkable items of pipeline/QA_CHECKLIST.md and makes a contact sheet (one frame per shot,
labelled with its number and cue) for the visual review. Prints a JSON report; exits 1 if a check fails.

usage: python3 pipeline/qa_video.py <episode dir> <video.mp4> [contact_sheet.jpg]
"""
import json, os, re, subprocess, sys

import cv2
import numpy as np

SIGNOFF = 'hex out'


def run(*a):
    return subprocess.run(a, capture_output=True, text=True)


def probe(path):
    r = run('ffprobe', '-v', 'error', '-show_entries', 'format=duration,size:stream=codec_type,width,height',
            '-of', 'json', path)
    return json.loads(r.stdout or '{}')


def frame_at(path, t, w=360):
    r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-ss', f'{t:.3f}', '-i', path, '-frames:v', '1',
                        '-vf', f'scale={w}:-2', '-f', 'image2pipe', '-vcodec', 'png', '-'], capture_output=True)
    return cv2.imdecode(np.frombuffer(r.stdout, np.uint8), cv2.IMREAD_COLOR) if r.stdout else None


def empty_band(img):
    """Is the lower 40% of the frame a bright, featureless fill (sky haze where a ground layer is missing)?
    Calibrated on episode 005's defect (brightness ~154, edge density ~0.009) against clean shots, including
    deliberately smooth dark underwater ones (brightness 30-80). Returns (empty?, brightness, edge density)."""
    h = img.shape[0]; band = img[int(h * 0.6):]
    v = float(cv2.cvtColor(band, cv2.COLOR_BGR2HSV)[..., 2].mean())
    edges = float(cv2.Canny(cv2.GaussianBlur(cv2.cvtColor(band, cv2.COLOR_BGR2GRAY), (0, 0), 3), 20, 50).mean() / 255)
    return (v > 125 and edges < 0.015), v, edges


def check(ep, video, sheet=None):
    res = []                                              # (item id, ok, detail)
    info = probe(video); fmt = info.get('format', {}); streams = info.get('streams', [])
    dur = float(fmt.get('duration', 0)); mb = int(fmt.get('size', 0)) / 1e6
    v = next((s for s in streams if s.get('codec_type') == 'video'), {}); has_audio = any(s.get('codec_type') == 'audio' for s in streams)
    res.append(('F1', v.get('width') == 1080 and v.get('height') == 1920, f"{v.get('width')}x{v.get('height')}"))
    res.append(('F2', 28 <= dur <= 52, f'{dur:.1f} s (aim 35-45, allowed 28-52)'))
    res.append(('F3', mb < 95, f'{mb:.1f} MB'))
    # sound: present and not silent
    vol = run('ffmpeg', '-hide_banner', '-i', video, '-af', 'volumedetect', '-vn', '-f', 'null', '-')
    m = re.search(r'mean_volume: (-?[\d.]+) dB', vol.stderr); mean_db = float(m.group(1)) if m else -99
    res.append(('A1', has_audio and mean_db > -40, f'mean volume {mean_db:.1f} dB'))
    # black frames longer than half a second
    bd = run('ffmpeg', '-hide_banner', '-i', video, '-vf', 'blackdetect=d=0.5:pix_th=0.06', '-an', '-f', 'null', '-')
    blacks = re.findall(r'black_start:([\d.]+) black_end:([\d.]+)', bd.stderr)
    res.append(('V1', not blacks, f'{len(blacks)} black stretch(es)' + (f' at {blacks[0][0]} s' if blacks else '')))
    # sign-off is the last caption
    caps = json.load(open(os.path.join(ep, 'captions.json'))) if os.path.exists(os.path.join(ep, 'captions.json')) else []
    texts = [str(c.get('text', '')) for c in (caps if isinstance(caps, list) else caps.get('lines', []))]
    tail = ' '.join(texts[-4:]).lower()
    res.append(('S1', SIGNOFF not in re.sub(r'[^a-z ]', '', tail), 'ends on the story, no sign-off; last captions: ' + ' / '.join(texts[-3:])[:80]))
    # loop: the video stops right after the last word, no silent tail
    tl = os.path.join(ep, 'timeline.json')
    if os.path.exists(tl):
        T = json.load(open(tl)); last = T['words'][-1]['end'] if T.get('words') else 0
        res.append(('L1', dur - last <= 0.5, f'{dur - last:.2f} s after the last word (at most 0.5 for a clean loop)'))
    # one frame per shot: empty lower frame, and the contact sheet
    edit = json.load(open(os.path.join(ep, 'edit.json'))) if os.path.exists(os.path.join(ep, 'edit.json')) else {'shots': []}
    shots = edit.get('shots', []); cues = [s.get('cue', '') for s in json.load(open(os.path.join(ep, 'episode.json'))).get('shots', [])]
    tiles, empties = [], []
    for i, s in enumerate(shots):
        t = (s['start'] + s['end']) / 2; img = frame_at(video, min(t, dur - 0.05))
        if img is None: continue
        empty, v, ed = empty_band(img)
        if empty: empties.append(f'shot {i + 1} at {t:.1f} s (bright and featureless lower frame)')
        lab = img.copy(); cv2.rectangle(lab, (0, 0), (lab.shape[1], 34), (20, 20, 20), -1)
        cue = cues[i] if i < len(cues) else ''
        cv2.putText(lab, f'{i + 1}  {t:.1f}s  {cue[:26]}', (6, 23), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
        tiles.append(lab)
    res.append(('V2', not empties, ', '.join(empties) or 'no flat empty areas in the lower frame'))
    if sheet and tiles:
        cols = 6; h, w = tiles[0].shape[:2]
        tiles += [np.zeros_like(tiles[0])] * (-len(tiles) % cols)
        rows = [np.hstack(tiles[r * cols:(r + 1) * cols]) for r in range(len(tiles) // cols)]
        cv2.imwrite(sheet, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 80])
    return [{'id': i, 'ok': bool(ok), 'detail': d} for i, ok, d in res]


if __name__ == '__main__':
    ep, video = sys.argv[1], sys.argv[2]
    report = check(ep, video, sys.argv[3] if len(sys.argv) > 3 else None)
    print(json.dumps(report, indent=1))
    sys.exit(0 if all(r['ok'] for r in report) else 1)
