"""Tighten a voice read and estimate word timings from its pauses.

1. Finds speech segments (RMS on 10 ms frames).
2. Caps every pause at MAX_GAP, then speeds up by TEMPO (pitch kept).
3. Aligns script words to the tightened audio: pauses are pinned to the
   punctuation they most likely belong to, words in between are spread by
   syllable weight. Good to about +-0.15 s, enough for word captions.

usage: python3 voice.py EPISODE_DIR [tempo] [max_gap]
"""
import json, re, subprocess, sys
import numpy as np

SR = 24000


def load(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768


def segments(x, thr_db=-40, min_gap=0.12, min_speech=0.06):
    hop = SR // 100
    n = len(x) // hop
    rms = np.sqrt(np.mean(x[:n * hop].reshape(n, hop) ** 2, axis=1) + 1e-12)
    loud = 20 * np.log10(rms) > thr_db
    segs, i = [], 0
    while i < n:
        if loud[i]:
            j = i
            while j < n and loud[j]: j += 1
            segs.append([i / 100, j / 100]); i = j
        else: i += 1
    merged = []
    for s in segs:
        if merged and s[0] - merged[-1][1] < min_gap: merged[-1][1] = s[1]
        else: merged.append(s)
    return [s for s in merged if s[1] - s[0] >= min_speech]


def weight(w):
    syl = max(1, len(re.findall(r'[aeiouy]+', w.lower())))
    if re.search(r'\d', w): syl += 2
    return 0.4 + syl


def main():
    ep = sys.argv[1]
    tempo = float(sys.argv[2]) if len(sys.argv) > 2 else 1.1
    max_gap = float(sys.argv[3]) if len(sys.argv) > 3 else 0.3
    x = load(f'{ep}/audio/voice.mp3')
    segs = segments(x)
    lead, tail = 0.25, 0.45
    # build tightened audio
    out, new_segs, t = [np.zeros(int(lead * SR), np.float32)], [], lead
    for k, (a, b) in enumerate(segs):
        a2, b2 = max(0, a - 0.03), min(len(x) / SR, b + 0.05)
        chunk = x[int(a2 * SR):int(b2 * SR)]
        new_segs.append([t + (a - a2), t + (a - a2) + (b - a)])
        out.append(chunk); t += len(chunk) / SR
        if k + 1 < len(segs):
            gap = segs[k + 1][0] - b
            g = min(gap, max_gap) - 0.08
            if g > 0: out.append(np.zeros(int(g * SR), np.float32)); t += g
    out.append(np.zeros(int(tail * SR), np.float32))
    y = np.concatenate(out)
    tmp = f'{ep}/audio/_tight.wav'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', tmp], input=y.tobytes())
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', tmp, '-af', f'atempo={tempo},loudnorm=I=-15:TP=-1.5:LRA=9', '-ar', '48000', f'{ep}/audio/voice_final.wav'])
    segs = [[a / tempo, b / tempo] for a, b in new_segs]
    total = len(y) / SR / tempo

    # words + boundaries
    words = []
    for line in open(f'{ep}/script.txt').read().strip().splitlines():
        for raw in line.split():
            words.append(raw.strip('"'))
    W = np.array([weight(w) for w in words])
    speech = sum(b - a for a, b in segs)
    # expected cumulative speech-time at each boundary (after word i)
    cum = np.cumsum(W) / W.sum() * speech
    strength = []
    for w in words:
        c = w[-1] if w else ''
        strength.append(3 if c in '.?!' else 2 if c in ':;' else 1.5 if c == ',' else 0)
    # map each gap (between seg k and k+1) to a boundary index
    seg_speech_end = np.cumsum([b - a for a, b in segs])  # speech time elapsed at end of seg k
    pins, last = [], -1
    for k in range(len(segs) - 1):
        target = seg_speech_end[k]
        best, bi = 1e9, None
        for i in range(last + 1, len(words) - 1):
            cost = abs(cum[i] - target) / (speech / len(words)) - strength[i] * 0.9
            if cum[i] - target > speech * 0.08: break
            if cost < best: best, bi = cost, i
        if bi is not None:
            pins.append((bi, k)); last = bi
    # assign word times: words between pins fill the segments between gaps
    timings = [None] * len(words)
    bounds = [(-1, -1)] + pins + [(len(words) - 1, len(segs) - 1)]
    for (i0, k0), (i1, k1) in zip(bounds, bounds[1:]):
        ws = list(range(i0 + 1, i1 + 1))
        sg = segs[k0 + 1:k1 + 1]
        if not ws or not sg: continue
        dur = sum(b - a for a, b in sg)
        tot = sum(W[i] for i in ws); acc = 0.0
        def at(sp):  # speech offset -> absolute time within sg
            for a, b in sg:
                if sp <= b - a: return a + sp
                sp -= b - a
            return sg[-1][1]
        for i in ws:
            s = at(acc / tot * dur); acc += W[i]; e = at(acc / tot * dur)
            timings[i] = {'w': words[i], 'start': round(s, 3), 'end': round(e, 3)}
    for i, tm in enumerate(timings):
        if tm is None:
            prev = timings[i - 1]['end'] if i else 0
            timings[i] = {'w': words[i], 'start': prev, 'end': prev + 0.2}
    json.dump({'words': timings, 'total': round(total, 3)}, open(f'{ep}/audio/words.json', 'w'), indent=1)
    print(f'speech segments {len(segs)}, pins {len(pins)}, final {total:.1f}s')


if __name__ == '__main__':
    main()
