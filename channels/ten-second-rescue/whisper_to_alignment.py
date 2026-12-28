"""Turn speech-recogniser timings ("word@seconds word@seconds ...") into the caption timings render code reads.

The words shown always come from the script; the recogniser only supplies the times.
"""
import difflib, json, re
from words_to_alignment import convert
NUM = {'1': 'one', '2': 'two', '3': 'three', '4': 'four', '5': 'five', '6': 'six', '7': 'seven', '8': 'eight', '9': 'nine', '10': 'ten', '11': 'eleven', '12': 'twelve'}


def norm(w):
    w = re.sub(r"[^a-z0-9']", '', w.lower()); return NUM.get(w, w)


def to_words(text, heard, dur):
    h = [x.rsplit('@', 1) for x in heard.split()]
    H, T = [norm(a) for a, _ in h], [float(b) for _, b in h]
    S = text.split(); st = [None] * len(S)
    for tag, a0, a1, b0, b1 in difflib.SequenceMatcher(None, [norm(w) for w in S], H, autojunk=False).get_opcodes():
        if tag == 'equal' or (tag == 'replace' and a1 - a0 == b1 - b0):
            for k in range(a1 - a0): st[a0 + k] = T[b0 + k]
    matched = sum(x is not None for x in st) / len(S)
    if st[0] is None: st[0] = 0.0
    i = 0
    while i < len(S):                                     # fill words the recogniser missed
        if st[i] is None:
            j = i
            while j < len(S) and st[j] is None: j += 1
            a, b = st[i - 1], st[j] if j < len(S) else dur
            for k in range(i, j): st[k] = a + (b - a) * (k - i + 1) / (j - i + 1)
            i = j
        else: i += 1
    out = []
    for i, w in enumerate(S):
        nx = st[i + 1] if i + 1 < len(S) else dur
        out.append(dict(text=w, start=st[i], end=max(st[i] + 0.05, min(nx, st[i] + 0.12 + 0.09 * len(w)))))
    return out, matched


def save(text, heard, dur, path):
    w, m = to_words(text, heard, dur); json.dump(convert(w), open(path, 'w')); return m
