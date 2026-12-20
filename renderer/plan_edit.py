"""Turn an episode's shot plan + Hex's word timings into the renderer's edit list.

usage: python3 plan_edit.py EPISODE_DIR

Reads  episode.json   (writer output: scenes, shots with "cue" phrases)
       audio/words.json  [{w, start, end}] from the voice step
       scenes/<name>/layers.json  (composed scenes) or bank locations
Writes edit.json      shots with start/end, cut 0.15 s before each cue word
       timeline.json  words, total, 30 fps loudness envelope (Hex's mouth)
       captions.json  caption chunks with a screen position that keeps clear of Hex
"""
import json, os, re, subprocess, sys
import numpy as np

LEAD = 0.15          # cut this long before the cue word
HERE = os.path.dirname(os.path.abspath(__file__))
GRADE = {'night': 0xbcc4dc, 'day': 0xf2efe8, 'warm': 0xe6dccd, 'dusk': 0xd9c9c4}


def norm(s): return re.sub(r'[^a-z0-9]', '', s.lower())


def find_cue(words, cue, start_at):
    """Index of the first word of `cue` at or after start_at (fuzzy on punctuation and case)."""
    toks = [norm(t) for t in cue.split() if norm(t)]
    for i in range(start_at, len(words)):
        if all(i + k < len(words) and norm(words[i + k]['w']) == toks[k] for k in range(min(len(toks), 3))):
            return i
    for i in range(start_at, len(words)):          # fall back: first word alone
        if toks and norm(words[i]['w']) == toks[0]: return i
    raise ValueError(f'cue not found in narration after word {start_at}: "{cue}"')


def envelope(wav, total):
    a = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', wav, '-ac', '1', '-ar', '16000', '-f', 's16le', '-'], capture_output=True, check=True).stdout
    x = np.frombuffer(a, np.int16).astype(np.float32) / 32768
    hop = 16000 // 30
    n = int(total * 30) + 1
    e = np.array([np.sqrt(np.mean(x[i * hop:(i + 1) * hop] ** 2)) if i * hop < len(x) else 0 for i in range(n)])
    e = e / (np.percentile(e, 98) + 1e-6)
    return [round(float(min(1, v)), 3) for v in e]


def scene_meta(ep, E, ref):
    spec = E['scenes'][ref]
    if isinstance(spec, str):          # a whole painted bank location
        d = os.path.join(HERE, '..', 'bank', 'locations', spec)
        return json.load(open(os.path.join(d, 'layers.json'))), spec
    d = os.path.join(ep, 'scenes', ref)
    return json.load(open(os.path.join(d, 'layers.json'))), '../' + os.path.relpath(d, os.path.join(HERE, '..'))


def main():
    ep = sys.argv[1]
    E = json.load(open(os.path.join(ep, 'episode.json')))
    words = json.load(open(os.path.join(ep, 'audio', 'words.json')))
    total = words[-1]['end'] + 0.25      # end right after the last word so the Short loops (owner, 2026-12-20)
    shots, wi = [], 0
    for k, s in enumerate(E['shots']):
        i = find_cue(words, s['cue'], wi) if k else 0
        wi = i + 1 if k else 0
        start = 0.0 if k == 0 else max(words[i]['start'] - LEAD, shots[-1]['start'] + 0.5)
        if shots: shots[-1]['end'] = start
        ref = s['scene'][7:] if s['scene'].startswith('insert:') else s['scene']
        meta, loc = scene_meta(ep, E, ref)
        W, H = meta['w'], meta['h']
        light = s.get('light') or E.get('scenes_light', {}).get(ref) or 'night'
        g = GRADE.get(light, 0xffffff)
        move = s.get('move', 'push')
        if k == 0 and move in ('push', 'pull', 'hold', 'panL', 'panR'): move = 'pushFast'   # open hard (H1)
        out = {'start': round(start, 3), 'end': None, 'loc': loc, 'move': move, 'grade': g,
               'cue': s['cue']}
        if s['scene'].startswith('insert:'): out['insert'] = True
        for key in ('zoom', 'focus', 'shake', 'shakeRamp', 'moveScale', 'tint'):
            if key in s: out[key] = s[key]
        fx = s.get('fx', {})
        if fx.get('fog'): out['fog'] = fx['fog']
        if fx.get('shake'): out['shake'] = fx['shake']; out['shakeRamp'] = fx.get('ramp', False)
        if s.get('hex'):
            h = s['hex']; out['hex'] = {'size': h.get('size', 0.27), 'mood': h.get('mood', 'smug')}
            if h.get('seat'): out['hex']['seat'] = [h['seat'][0] * W, h['seat'][1] * H]
            # no seat anywhere: the renderer stands him on the ground at 80% height (QA C7), so lift the captions
            # above him there too, or they land on his face (QA T2, eps 007, 008)
            sy = h['seat'][1] if h.get('seat') else (meta['seat']['y'] / H if meta.get('seat') else 0.8)
            out['_hex_top'] = None if sy is None else sy - out['hex']['size'] * 1.05
        if s.get('cast'):
            out['cast'] = [{'id': c['id'], 'x': c['x'] * W, 'y': c['y'] * H, 'h': c.get('h', 0.4), 'anim': c.get('anim', 'idle'),
                            'flip': c.get('flip', False), 'move': [c.get('walk', [0, 0])[0] * W, c.get('walk', [0, 0])[1] * H],
                            'grade': g} for c in s['cast']]
        if s.get('prop'):
            p = dict(s['prop'])
            if 'x' in p:
                p['x'] *= W; p['y'] *= H; p['h'] = p.get('h', 0.12)
                if 'walk' in p: p['move'] = [p['walk'][0] * W, p['walk'][1] * H]; del p['walk']
            else: p.setdefault('size', 0.5); p['grade'] = g
            out['prop'] = p
        shots.append(out)
    shots[-1]['end'] = round(total, 3)

    # captions: chunks of 1-2 words; when Hex is on screen, lift them above his head
    def hex_top(shot):
        return None if shot.get('zoom', 1) > 1.2 else shot.get('_hex_top')
    keywords = [norm(k) for k in E.get('keywords', [])]
    chunks, cur = [], []
    for w in words:
        cur.append(w)
        if len(norm(w['w'])) > 3 or w['w'][-1:] in '.,?!:;' or len(cur) == 2:
            chunks.append(cur); cur = []
    if cur: chunks.append(cur)
    caps = []
    for i, c in enumerate(chunks):
        st = c[0]['start']; en = min(chunks[i + 1][0]['start'] if i + 1 < len(chunks) else total, c[-1]['end'] + 0.6)
        shot = next((x for x in shots if x['start'] <= st < x['end']), shots[-1])
        top = hex_top(shot)
        y = 0.775 if top is None or top > 0.80 else max(0.16, top - 0.03)
        gold = any(any(ch.isdigit() for ch in x['w']) or norm(x['w']) in keywords for x in c)
        caps.append({'start': round(st, 3), 'end': round(en, 3), 'text': ' '.join(x['w'] for x in c).strip('"').rstrip(',.:;'), 'y': round(y, 3), 'gold': gold})

    for x in shots: x.pop('_hex_top', None)
    json.dump({'shots': shots}, open(os.path.join(ep, 'edit.json'), 'w'), indent=1)
    json.dump(caps, open(os.path.join(ep, 'captions.json'), 'w'), indent=1)
    json.dump({'words': words, 'total': round(total, 3), 'shots': [{'start': s['start'], 'end': s['end']} for s in shots],
               'env': envelope(os.path.join(ep, 'audio', 'voice.wav'), total)}, open(os.path.join(ep, 'timeline.json'), 'w'))
    print(f'{len(shots)} shots, {len(caps)} captions, {total:.1f}s')


if __name__ == '__main__':
    main()
