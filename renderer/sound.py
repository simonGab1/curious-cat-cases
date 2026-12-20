"""Music bed and sound effects for one episode, made in code (no licences, no cost) -> audio/sound.wav.

usage: python3 sound.py EPISODE_DIR

Owner, 2026-12-20: mystery lives on its sound. Everything here is synthesized from the episode's own timing:
- Music: a slow minor-key pad (i - VI - iv - V) with a low drone, a soft heartbeat pulse and a quiet music-box
  motif, the key and motif picked from the episode id so every episode sounds related but not identical. It
  opens up as the story goes on, drops out on "Wait." and comes back for the answer. It never fades: the
  Short loops, so the end cuts straight back into the start.
- Ducked under Hex's voice (follows the voice's loudness).
- Effects: an impact on frame 1 (the hook card), a pop when Hex first appears, soft whooshes on cuts, a
  tape-stop into "Wait.", a riser into the last line, and word cues (clock -> ticks, bell -> bell, storm ->
  thunder, explosion -> boom, sea/ship -> water, wind/desert/snow -> wind), each at most once every 4 s.
Reads timeline.json (words, total) and edit.json (shots) from plan_edit.py, and audio/voice.wav.
"""
import hashlib, json, os, re, subprocess, sys, wave
import numpy as np

SR = 44100


def norm(s): return re.sub(r'[^a-z0-9]', '', s.lower())


def load_voice(path, n):
    a = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'],
                       capture_output=True, check=True).stdout
    x = np.frombuffer(a, np.int16).astype(np.float32) / 32768
    out = np.zeros(n, np.float32); out[:min(n, len(x))] = x[:n]
    return out


def smooth(x, sec):
    k = max(1, int(sec * SR)); c = np.cumsum(np.concatenate([[0], x]))
    y = (c[k:] - c[:-k]) / k
    return np.concatenate([np.full(k // 2, y[0]), y, np.full(len(x) - len(y) - k // 2, y[-1])])[:len(x)]


def lowpass_noise(n, lo, hi, rng):
    """Band-limited noise via FFT (no scipy needed)."""
    f = np.fft.rfft(rng.standard_normal(n)); fr = np.fft.rfftfreq(n, 1 / SR)
    f[(fr < lo) | (fr > hi)] = 0
    y = np.fft.irfft(f, n); return (y / (np.abs(y).max() + 1e-9)).astype(np.float32)


def env_adsr(n, a, r):
    e = np.ones(n, np.float32); na, nr = min(n, int(a * SR)), min(n, int(r * SR))
    if na: e[:na] = np.linspace(0, 1, na)
    if nr: e[-nr:] *= np.linspace(1, 0, nr)
    return e


def osc(freq, n, harm=6, bright=1.0, phase=0.0):
    t = np.arange(n) / SR; y = np.zeros(n, np.float32)
    for h in range(1, harm + 1):
        if freq * h > 9000: break
        y += np.sin(2 * np.pi * freq * h * t + phase * h) * (1 / h) * (bright ** (h - 1))
    return y


# ---------- effects ----------
def fx_impact(rng):
    n = int(1.4 * SR); t = np.arange(n) / SR
    sub = np.sin(2 * np.pi * (38 + 70 * np.exp(-t * 9)) * t) * np.exp(-t * 2.6)
    air = lowpass_noise(n, 2500, 9000, rng) * np.exp(-t * 3.5) * 0.25
    return (sub * 0.9 + air).astype(np.float32)


def fx_pop(rng):
    n = int(0.35 * SR); t = np.arange(n) / SR
    blip = np.sin(2 * np.pi * np.cumsum(500 + 900 * np.exp(-t * 25)) / SR) * np.exp(-t * 18)
    chime = (np.sin(2 * np.pi * 1568 * t) + 0.5 * np.sin(2 * np.pi * 2349 * t)) * np.exp(-t * 7) * 0.3
    return ((blip * 0.6 + chime) * 0.8).astype(np.float32)


def fx_whoosh(rng, d=0.45):
    n = int(d * SR); t = np.arange(n) / SR
    y = lowpass_noise(n, 300, 3500, rng) * np.sin(np.pi * t / d) ** 2
    return (y * 0.5).astype(np.float32)


def fx_tapestop(rng):
    n = int(0.5 * SR); t = np.arange(n) / SR
    f = 320 * (1 - t / 0.5) ** 2 + 30
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * (1 - t / 0.5) * 0.6).astype(np.float32)


def fx_riser(rng, d=1.3):
    n = int(d * SR); t = np.arange(n) / SR
    noise = lowpass_noise(n, 800, 8000, rng) * (t / d) ** 2
    tone = np.sin(2 * np.pi * np.cumsum(200 + 500 * (t / d) ** 2) / SR) * (t / d) ** 2 * 0.3
    return ((noise * 0.35 + tone) * 0.7).astype(np.float32)


def fx_ticks(rng):
    out = np.zeros(int(2.2 * SR), np.float32)
    for i in range(4):
        n = int(0.05 * SR); t = np.arange(n) / SR
        k = (np.sin(2 * np.pi * (2600 if i % 2 else 2100) * t) * np.exp(-t * 120)).astype(np.float32)
        s = int(i * 0.5 * SR); out[s:s + n] += k * 0.5
    return out


def fx_bell(rng):
    n = int(3.0 * SR); t = np.arange(n) / SR
    y = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * d) for f, a, d in
            ((220, 1, 1.2), (440 * 1.19, 0.5, 1.8), (660 * 1.02, 0.35, 2.5), (880 * 1.33, 0.2, 3.5)))
    return (y * 0.35).astype(np.float32)


def fx_thunder(rng):
    n = int(2.8 * SR); t = np.arange(n) / SR
    return (lowpass_noise(n, 25, 260, rng) * np.exp(-t * 1.3) * (1 - np.exp(-t * 30)) * 0.8).astype(np.float32)


def fx_water(rng):
    n = int(2.5 * SR); t = np.arange(n) / SR
    return (lowpass_noise(n, 150, 1800, rng) * np.sin(np.pi * t / 2.5) ** 2 * (0.6 + 0.4 * np.sin(2 * np.pi * 0.8 * t)) * 0.3).astype(np.float32)


def fx_wind(rng):
    n = int(2.8 * SR); t = np.arange(n) / SR
    return (lowpass_noise(n, 200, 1200, rng) * np.sin(np.pi * t / 2.8) ** 2 * (0.6 + 0.4 * np.sin(2 * np.pi * 0.35 * t)) * 0.35).astype(np.float32)


CUES = [  # word pattern -> effect, gain
    (r'^(clock|clocks|midnight|oclock|am|pm|tick|ticking)$', fx_ticks, 0.7),
    (r'^(bell|bells)$', fx_bell, 0.6),
    (r'^(thunder|storm|storms|lightning)$', fx_thunder, 0.8),
    (r'^(explosion|exploded|blast|boom|fireball)$', fx_impact, 0.7),
    (r'^(sea|ocean|waves|ship|ships|lake|river|water)$', fx_water, 0.7),
    (r'^(wind|desert|snow|blizzard|ice)$', fx_wind, 0.7),
]


def main():
    ep = sys.argv[1]
    E = json.load(open(os.path.join(ep, 'episode.json')))
    T = json.load(open(os.path.join(ep, 'timeline.json')))
    edit = json.load(open(os.path.join(ep, 'edit.json')))
    words, total = T['words'], T['total']
    N = int(total * SR) + 1
    seed = int(hashlib.md5(E.get('id', 'x').encode()).hexdigest()[:8], 16)
    rng = np.random.default_rng(seed)

    # story landmarks
    wait = next((w['start'] for w in words if norm(w['w']) == 'wait'), None)
    ends = [i for i, w in enumerate(words[:-1]) if w['w'].rstrip('"\'')[-1:] in '.?!']
    last_line = words[ends[-1] + 1]['start'] if ends else total * 0.85
    hex_at = next((s['start'] for s in edit['shots'] if s.get('hex')), None)

    # ---------- music ----------
    root = [110.0, 116.5, 123.5, 130.8, 146.8, 98.0][seed % 6]
    bpm = 72 + seed % 8; beat = 60 / bpm; bar = 4 * beat
    prog = [(0, 3, 7), (-4, 0, 3), (5, 8, 12), (7, 11, 14)]            # i - VI - iv - V (harmonic minor)
    t = np.arange(N) / SR
    # brightness grows through the story; full after the turn
    turn = wait if wait else total * 0.6
    bright = np.clip(0.35 + 0.35 * t / turn, 0.35, 0.7) + np.where(t > turn, 0.2, 0)
    pad = np.zeros(N, np.float32)
    k = 0; s0 = 0.0
    while s0 < total:
        n = int(min(bar + 0.6, total - s0 + 0.6) * SR); i0 = int(s0 * SR)
        n = min(n, N - i0)
        if n <= 0: break
        b = float(bright[min(N - 1, i0 + n // 2)])
        ch = np.zeros(n, np.float32)
        for st in prog[k % 4]:
            f = root * 2 ** (st / 12)
            for det in (-0.004, 0.0, 0.004):
                ch += osc(f * (1 + det), n, harm=7, bright=0.45 + 0.4 * b, phase=rng.uniform(0, 6))
        pad[i0:i0 + n] += ch * env_adsr(n, 0.5, 0.6) / 9
        k += 1; s0 += bar
    drone = (np.sin(2 * np.pi * root / 2 * t) * 0.6 + np.sin(2 * np.pi * root * 0.75 * t) * 0.2) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.11 * t))
    # heartbeat pulse after the hook card, quiet
    pulse = np.zeros(N, np.float32)
    thump = lambda d: (np.sin(2 * np.pi * 52 * np.arange(int(d * SR)) / SR) * np.exp(-np.arange(int(d * SR)) / SR * 14)).astype(np.float32)
    bt = 2.5
    while bt < total:
        for off, g in ((0, 1.0), (0.22, 0.6)):
            i = int((bt + off) * SR); th = thump(0.25)[:max(0, N - i)]; pulse[i:i + len(th)] += th * g
        bt += 2 * beat
    # music-box motif: minor pentatonic, seeded, every half beat on some steps
    penta = [0, 3, 5, 7, 10, 12, 15]
    motif = [penta[x] for x in rng.integers(0, len(penta), 8)]
    box = np.zeros(N, np.float32); step = 0; bt = 0.0
    while bt < total:
        if (step % 8) in (0, 2, 3, 5, 6):
            f = root * 4 * 2 ** (motif[step % 8] / 12); n = int(1.2 * SR); i = int(bt * SR)
            tt = np.arange(n) / SR
            note = (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * 2 * f * tt)) * np.exp(-tt * 4.5)
            note = note[:max(0, N - i)]; box[i:i + len(note)] += note.astype(np.float32)
        step += 1; bt += beat / 2
    music = pad * 0.55 + drone.astype(np.float32) * 0.18 + pulse * 0.35 + box * 0.06 * np.clip(t / 6, 0.3, 1)
    # drop-out on "Wait.", back for the answer
    if wait:
        a, b = int((wait - 0.05) * SR), int((wait + 0.75) * SR)
        g = np.ones(N, np.float32); g[a:b] = 0.0
        r = int(0.4 * SR); g[b:b + r] = np.linspace(0, 1, len(g[b:b + r]))
        music *= g
    music = music / (np.abs(music).max() + 1e-9) * 0.16

    # duck under Hex's voice
    voice = load_voice(os.path.join(ep, 'audio', 'voice.wav'), N)
    venv = smooth(np.abs(voice), 0.15); venv = venv / (np.percentile(venv, 98) + 1e-9)
    music *= (1 - 0.55 * np.clip(venv, 0, 1)).astype(np.float32)

    # ---------- effects ----------
    fx = np.zeros(N, np.float32)
    def put(sig, at, g):
        i = int(max(0, at) * SR); sig = sig[:max(0, N - i)]; fx[i:i + len(sig)] += sig * g
    put(fx_impact(rng), 0.0, 0.55)                                        # hook card
    if hex_at is not None: put(fx_pop(rng), hex_at + 0.05, 0.35)          # Hex arrives
    for s in edit['shots'][1:]:                                           # cuts
        if hex_at is not None and abs(s['start'] - hex_at) < 0.1: continue
        put(fx_whoosh(rng, 0.4), s['start'] - 0.2, 0.12)
    if wait: put(fx_tapestop(rng), wait - 0.45, 0.4)
    if last_line > 2: put(fx_riser(rng), last_line - 1.3, 0.35); put(fx_impact(rng), last_line, 0.3)
    last = {}
    for w in words:
        for pat, f, g in CUES:
            if re.match(pat, norm(w['w'])) and w['start'] - last.get(pat, -99) > 4:
                put(f(rng), w['start'], g * 0.5); last[pat] = w['start']; break

    mix = music + fx
    peak = np.abs(mix).max()
    if peak > 0.6: mix *= 0.6 / peak
    pcm = (np.clip(mix, -1, 1) * 32767).astype(np.int16)
    out = os.path.join(ep, 'audio', 'sound.wav')
    with wave.open(out, 'wb') as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes(pcm.tobytes())
    print(f'sound: key {root:.0f} Hz, {bpm} bpm, wait at {wait}, last line at {last_line:.1f}s, hex at {hex_at} -> {out}')


if __name__ == '__main__':
    main()
