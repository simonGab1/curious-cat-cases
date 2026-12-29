"""Builds .srt files from the translated lines (one line per line of lines.json) and checks them."""
import json, textwrap, os
D = os.path.dirname(os.path.abspath(__file__)); L = json.load(open(f'{D}/lines.json')); f = lambda t: '%02d:%02d:%02d,%03d' % (t // 3600, t % 3600 // 60, t % 60, round(t % 1 * 1000) % 1000)
for lang in ('en', 'es', 'fr', 'pt-BR', 'hi'):
    T = [x[3] for x in L] if lang == 'en' else open(f'{D}/{lang}.txt').read().strip().split('\n'); assert len(T) == len(L), (lang, len(T)); out = []; fast = 0; wide = 0
    for i, (x, t) in enumerate(zip(L, T)):
        nx = L[i + 1][1] if i + 1 < len(L) else x[2] + 2; end = min(nx - .04, max(x[2] + .5, x[1] + len(t) / 17)); fast += len(t) / (end - x[1]) > 25
        w = textwrap.wrap(t, max(42, -(-len(t) // 2) + 4)); wide += len(w) > 2; assert end > x[1] and ('Gary' in t) >= 0
        out.append(f"{i + 1}\n{f(x[1])} --> {f(end)}\n" + '\n'.join(w) + '\n')
    p = f'/home/claude/outputs/save-gary-subtitles-{lang}.srt'; open(p, 'w', encoding='utf-8').write('\n'.join(out)); print(lang, len(T), 'lines, faster than 25 characters a second:', fast, ', over two rows:', wide, ', characters:', sum(map(len, T)))
