"""Turn the ElevenLabs connector's word timings into the character timings render.py reads.

Usage: python words_to_alignment.py words.json line.json
words.json: the "words" list from creative_get_flow_run_status ([{"text","start","end"}, ...]).
Letters are spread evenly inside each word; each space fills the gap before the next word.
"""
import json, sys


def convert(words):
    ch, st, en = [], [], []
    prev = None
    for w in words:
        text = w['text'].strip()
        if w.get('type', 'word') != 'word' or not text: continue
        s, e = float(w['start']), float(w['end'])
        if prev is not None:
            ch.append(' '); st.append(prev); en.append(max(prev, s))
        step = (e - s) / len(text)
        for i, c in enumerate(text):
            ch.append(c); st.append(round(s + i * step, 3)); en.append(round(s + (i + 1) * step, 3))
        prev = e
    return {'characters': ch, 'character_start_times_seconds': st, 'character_end_times_seconds': en}


if __name__ == '__main__':
    json.dump(convert(json.load(open(sys.argv[1]))), open(sys.argv[2], 'w'))
