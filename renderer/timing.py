"""Word timings + shot timeline.

Without a voice file, timings are estimated from the script (about 3.2 words/s
with pauses at punctuation). With ElevenLabs character timestamps (alignment
JSON) the same output format is produced from the real audio.
"""
import json, re, sys

RATE = 3.45          # words per second while speaking
PAUSE = {',': 0.18, ';': 0.25, ':': 0.3, '.': 0.42, '?': 0.5, '!': 0.45}


def estimate_words(text):
    words, t = [], 0.35
    for line in text.strip().splitlines():
        for raw in line.split():
            clean = raw.strip('"')
            n_syll = max(1, len(re.findall(r'[aeiouy]+', clean.lower())))
            dur = (1 / RATE) * (0.65 + 0.35 * min(n_syll, 4) / 1.6)
            words.append({'w': clean, 'start': round(t, 3), 'end': round(t + dur, 3)})
            t += dur
            if clean and clean[-1] in PAUSE:
                t += PAUSE[clean[-1]]
        t += 0.12  # line break breath
    return words, t + 0.4


def words_from_alignment(path):
    """ElevenLabs /with-timestamps alignment -> word list."""
    a = json.load(open(path))
    a = a.get('alignment', a)
    chars, st, en = a['characters'], a['character_start_times_seconds'], a['character_end_times_seconds']
    words, cur, cs = [], '', None
    for c, s, e in zip(chars, st, en):
        if c.isspace():
            if cur:
                words.append({'w': cur.strip('"'), 'start': cs, 'end': pe})
            cur, cs = '', None
            continue
        if cs is None:
            cs = s
        cur += c
        pe = e
    if cur:
        words.append({'w': cur.strip('"'), 'start': cs, 'end': pe})
    return words, words[-1]['end'] + 0.35


def build_shots(words, total, shotlist):
    """shotlist: [{scene, cue, cam...}] where cue = first words of the shot."""
    norm = lambda s: re.sub(r'[^a-z0-9]', '', s.lower())
    seq = [norm(w['w']) for w in words]
    shots, pos = [], 0
    for sh in shotlist:
        cue = [norm(x) for x in sh['cue'].split()]
        for i in range(pos, len(seq)):
            if seq[i:i + len(cue)] == cue:
                break
        else:
            raise SystemExit(f"cue not found: {sh['cue']}")
        start = 0.0 if not shots else max(0.0, words[i]['start'] - 0.08)
        shots.append({**sh, 'start': round(start, 3)})
        pos = i + 1
    for a, b in zip(shots, shots[1:]):
        a['end'] = b['start']
    shots[-1]['end'] = round(total, 3)
    return shots


if __name__ == '__main__':
    ep = sys.argv[1]
    text = open(f'{ep}/script.txt').read()
    if len(sys.argv) > 2 and sys.argv[2].endswith('words.json'):
        d = json.load(open(sys.argv[2])); words, total = d['words'], d['total']
    elif len(sys.argv) > 2:
        words, total = words_from_alignment(sys.argv[2])
    else:
        words, total = estimate_words(text)
    shotlist = json.load(open(f'{ep}/shots.json'))
    shots = build_shots(words, total, shotlist)
    json.dump({'words': words, 'total': total, 'shots': shots}, open(f'{ep}/timeline.json', 'w'), indent=1)
    print(f'{len(words)} words, {total:.1f}s, {len(shots)} shots')
    for s in shots:
        print(f"{s['start']:6.2f}-{s['end']:6.2f}  {s['scene']:<14} {s['cue']}")
