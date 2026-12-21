"""Check an episode.json before it goes into production. Prints problems; exits 1 if any.

usage: python3 pipeline/check_episode.py episodes/<id>/episode.json
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KINDS = ('sky', 'far', 'ground', 'near')
MOVES = {'push', 'pushFast', 'pull', 'panL', 'panR', 'rise', 'drop', 'hold'}


def norm(t):
    return re.sub(r'[^a-z0-9 ]+', '', t.lower().replace('-', ' ')).split()


def check(path):
    E = json.load(open(path)); bad = []
    idx = json.load(open(os.path.join(ROOT, 'bank', 'index.json')))
    for k in ('id', 'title', 'description', 'tags', 'script', 'scenes', 'shots'):
        if not E.get(k): bad.append(f'missing {k}')
    if os.path.basename(os.path.dirname(os.path.abspath(path))) != E.get('id'):
        bad.append('id must match the folder name')
    if not E.get('test') and len(E.get('sources') or []) < 2:
        bad.append('real episodes need at least 2 sources (list of {title, url})')
    for s in E.get('sources') or []:
        if not str(s.get('url', '')).startswith('https://'): bad.append(f'source without an https url: {s}')
    if 'Sources:' not in E.get('description', '') and not E.get('test'):
        bad.append('description must contain a "Sources:" line')
    script = E.get('script', '')
    if 'hex out' in script.lower(): bad.append('no sign-off: end on the twist line so the Short loops (owner, 2026-12-20)')
    words = len(script.split())
    if not 70 <= words <= 92: bad.append(f'script is {words} words (aim for 75-88: Hex speaks about 1.9 words a second, and the voice limit is 50 s)')
    first = re.split(r'(?<=[.?!])\s+', script.strip())[0] if script.strip() else ''
    if len(first.split()) > 10: bad.append(f'hook is {len(first.split())} words: the first sentence must be at most 8 words (H1)')
    if not E.get('test') and not (E.get('thumbnail') or {}).get('text'):
        bad.append('thumbnail.text is required: it is the hook drawn over the first 2.5 s (H1)')

    new = {kl: {a['id']: a for a in E.get(kl, [])} for kl in ('new_elements', 'new_cast', 'new_props')}
    have_el = set(idx.get('elements', {})) | set(new['new_elements'])
    have_cast = set(idx.get('cast', {})) | set(new['new_cast'])
    have_prop = set(idx.get('props', {})) | set(new['new_props'])
    for a in new['new_elements'].values():
        if a.get('kind') not in KINDS: bad.append(f"new element {a['id']}: kind must be one of {KINDS}")
        for f in ('prompt', 'tags', 'light'):
            if not a.get(f): bad.append(f"new element {a['id']}: missing {f}")
    for kl in ('new_cast', 'new_props'):
        for a in new[kl].values():
            if not a.get('prompt'): bad.append(f"{kl} {a['id']}: missing prompt")
    for name, sc in (E.get('scenes') or {}).items():
        if isinstance(sc, str):
            if sc not in idx.get('locations', {}): bad.append(f'scene {name}: unknown bank location {sc}')
            continue
        backdrop = any(a.get('template') == 'backdrop' for k, el in sc.items() for a in [new['new_elements'].get(el) or idx.get('elements', {}).get(el, {})])
        if 'far' in sc and 'ground' not in sc and not backdrop:
            bad.append(f'scene {name}: distant scenery with no ground layer under it leaves the bottom of the frame empty (add a ground)')
        for kind, el in sc.items():
            if kind not in KINDS: bad.append(f'scene {name}: layer {kind} is not one of {KINDS}')
            if el not in have_el: bad.append(f'scene {name}: element {el} is neither in the bank nor in new_elements')

    words_n = norm(script); pos = 0; zooms = 0
    for i, s in enumerate(E.get('shots', [])):
        cue = norm(s.get('cue', ''))
        found = next((j for j in range(pos, len(words_n) - len(cue) + 1) if words_n[j:j + len(cue)] == cue), None) if cue else None
        if found is None: bad.append(f'shot {i}: cue "{s.get("cue")}" not found in the script after the previous cue')
        else: pos = found
        sc = s.get('scene', ''); base = sc.split(':', 1)[1] if sc.startswith('insert:') else sc
        if base not in (E.get('scenes') or {}): bad.append(f'shot {i}: unknown scene {sc}')
        if s.get('move', 'push') not in MOVES: bad.append(f'shot {i}: unknown move {s.get("move")}')
        for c in s.get('cast', []) or []:
            if c.get('id') not in have_cast: bad.append(f'shot {i}: unknown cast {c.get("id")}')
        p = s.get('prop')
        if p and p.get('id') not in have_prop: bad.append(f'shot {i}: unknown prop {p.get("id")}')
        if sc.startswith('insert:') and not p: bad.append(f'shot {i}: an insert shot needs a prop')
        if s.get('zoom', 1) > 1:
            zooms += 1
            if not (s.get('cast') or p): bad.append(f'shot {i}: zoom only on a shot with a cast member or prop')
    if zooms > 3: bad.append(f'{zooms} close-ups (at most 3)')
    shots0 = E.get('shots', [])
    if shots0 and norm(shots0[-1].get('cue', '')) == norm('Case closed'):
        bad.append('no sign-off shot: the last shot is the twist line (loop)')
    if shots0 and not any(s.get('hex') for s in shots0[1:3]):
        bad.append('Hex must react in shot 1 or 2 (first 3 seconds), "hex": {"mood": "wide"} (H1)')
    if shots0 and shots0[0].get('move', 'push') in ('pull', 'hold', 'panL', 'panR'):
        bad.append('shot 0 must hit hard: use "pushFast" (or "push") on the most striking picture, not a calm move (H1)')
    # QA C8 (eps 005, 006, 008, 009): Hex appears in the story's own settings, not a stock scene from another
    # episode. A Hex scene is fine if its distant land (or, without one, its ground) is used by a story shot.
    shots, scenes = E.get('shots', []), E.get('scenes', {})
    place = lambda name: (lambda sc: (sc.get('far') or sc.get('ground') or sc.get('sky')) if isinstance(sc, dict) else sc)(scenes.get(name, {}))
    story = {s.get('scene', '').replace('insert:', '') for s in shots if not s.get('hex')}
    places = {place(n) for n in story}
    for i, s in enumerate(shots):
        if s.get('hex') and place(s.get('scene')) not in places:
            bad.append(f'shot {i + 1} ("{s.get("cue")}"): Hex is in scene "{s.get("scene")}", a place no story shot shows; '
                       f'put him in one of the episode\'s own settings ({", ".join(sorted(story)) or "none"})')
    n = len(E.get('shots', []))
    if n and not 9 <= n <= 24: bad.append(f'{n} shots (aim for one every 2-4 s: about 12-20)')
    return bad


if __name__ == '__main__':
    problems = check(sys.argv[1])
    for p in problems: print('-', p)
    print('ok' if not problems else f'{len(problems)} problem(s)')
    sys.exit(1 if problems else 0)
