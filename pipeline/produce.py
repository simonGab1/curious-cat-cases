"""Produce one episode end to end. Every step is skipped when its output already exists,
so a failed run can simply be run again.

usage: python3 pipeline/produce.py episodes/<id>

Steps: paint missing bank art -> compose scenes -> voice -> plan edit -> render -> finish -> R2 -> status.json
"""
import base64, io, json, os, subprocess, sys, time
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'pipeline'))
import apis
from live_status import report

CFG = json.load(open(os.path.join(ROOT, 'pipeline', 'config.json')))
BANK = os.path.join(ROOT, 'bank')
R = os.path.join(ROOT, 'renderer')

STYLE = ('Painted storybook illustration, rich gouache and digital painting texture, soft visible brush strokes, '
         'warm gold accents against cool teal and indigo shadows, {light}. No text, no lettering, no watermark.')
TEMPLATE = {
    'sky': 'Sky only, backdrop for a vertical 9:16 animated short: {p}. Horizon line at {hz}% from the top, nothing below it but soft haze. No land, no buildings, no objects, no people.',
    'far': '{p} only, isolated on a fully transparent background, placed as it sits in a vertical 9:16 frame with the horizon at {hz}% from the top, camera at {cam}. Nothing else in the image, no sky.',
    'ground': '{p} only, isolated on a fully transparent background, filling the lower part of a vertical 9:16 frame below a horizon at {hz}% from the top, camera at {cam}. Nothing else in the image, no sky.',
    'near': '{p} only, foreground framing isolated on a fully transparent background in a vertical 9:16 frame, camera at {cam}. Nothing else in the image, no sky, no background.',
    'backdrop': '{p}. Full-frame backdrop for a vertical 9:16 animated short, nothing in the foreground, no people.',
    'cast': 'Painted storybook character, full body, standing, three-quarter view: {p}. Isolated on a fully transparent background with no ground and no shadow.',
    'prop': 'Painted storybook prop: {p}. Isolated on a fully transparent background with no surface and no shadow.',
}
SIZE = {'backdrop': '1152x2048', 'sky': '1152x2048', 'far': '1152x2048', 'ground': '1152x2048', 'near': '1152x2048', 'cast': '1152x1536', 'prop': '1152x1152'}


def log(*a): print(time.strftime('%H:%M:%S'), *a, flush=True)


def run(*cmd, env=None):
    subprocess.run(cmd, check=True, env={**os.environ, **(env or {})})


def save_index(idx): json.dump(idx, open(os.path.join(BANK, 'index.json'), 'w'), indent=1)


def ensure_alpha(path):
    """Cutouts must be transparent. If the painter returned an opaque image, remove the background."""
    from PIL import Image
    im = Image.open(path).convert('RGBA')
    a = np.array(im)[:, :, 3]
    if (a < 250).mean() < 0.05:
        from rembg import remove
        im = remove(im)
        log('  background removed (painter returned an opaque image)')
    return im


def data_uri(path, max_side=768):
    from PIL import Image
    im = Image.open(path).convert('RGB'); im.thumbnail((max_side, max_side))
    b = io.BytesIO(); im.save(b, 'JPEG', quality=85)
    return 'data:image/jpeg;base64,' + base64.b64encode(b.getvalue()).decode()


SOLID = ('wall', 'log', 'ledge', 'desk', 'counter', 'rock', 'table', 'bench', 'crate', 'sill', 'bar', 'step', 'stone', 'bed', 'shelf', 'cliff')
SEE_THROUGH = ('fence', 'rail', 'railing', 'window', 'door', 'branch', 'foliage', 'leaves', 'curtain', 'arch')


def is_solid_near(a):
    """A near frame of something solid Hex or the eye rests on (a wall, a log, a desk), as opposed to a
    see-through frame (a fence, a railing, a window), which may rightly stop short of the bottom."""
    words = (a['id'] + ' ' + ' '.join(a.get('tags', []))).lower().replace('_', ' ').split()
    return any(w.startswith(x) for w in words for x in SOLID) and not any(w.startswith(x) for w in words for x in SEE_THROUGH)


def reaches_bottom(im):
    """QA C9: the bottom 5% of a solid near frame must be mostly painted, or it hovers over the ground (ep 005 wall)."""
    import numpy as np
    a = np.asarray(im.getchannel('A'))
    return float((a[int(a.shape[0] * 0.95):] > 128).mean()) >= 0.6


def is_cutout_edges(im):
    import numpy as np
    a = np.asarray(im.getchannel('A'), dtype=np.float32)
    border = np.concatenate([a[:4].ravel(), a[-4:].ravel(), a[:, :4].ravel(), a[:, -4:].ravel()])
    return border.mean() < 40 and (a < 10).mean() > 0.25


def is_cutout(im):
    """A clean cutout is the object alone: its outer border is (nearly) all transparent.
    The fireball in episode 006 came back as a whole landscape with holes: border alpha averaged 233."""
    import numpy as np
    a = np.asarray(im.getchannel('A'), dtype=np.float32)
    border = np.concatenate([a[:4].ravel(), a[-4:].ravel(), a[:, :4].ravel(), a[:, -4:].ravel()])
    if not (border.mean() < 40 and (a < 10).mean() > 0.25): return False
    return subject_share(im) >= 0.22      # thin objects (a rye stalk) score ~0.26; stickers of whole scenes 0.10-0.18


def subject_share(im):
    """Share of the painted area that a subject finder sees as the subject. A 'sticker' of a whole scene
    (ep 006 fireball: a boy watching a comet; ep 008 curator: a whole museum room) has a clear transparent
    border but scores 0.10-0.18; clean objects score 0.85-0.99. Flat pages and documents are exempt (they
    are rectangles of paper, which the subject finder doesn't see as one object)."""
    from PIL import Image
    from rembg import remove, new_session
    global _SESSION
    try: _SESSION
    except NameError: _SESSION = new_session('u2net')
    box = im.getchannel('A').point(lambda v: 255 if v > 24 else 0).getbbox()
    sm = (im.crop(box) if box else im.copy()); sm.thumbnail((512, 512))   # tight: around empty space it sees the whole sticker as one object
    a = np.asarray(sm)[..., 3] > 24
    if not a.any(): return 0.0
    bg = Image.new('RGBA', sm.size, (255, 255, 255, 255)); bg.alpha_composite(sm)
    m = np.asarray(remove(bg.convert('RGB'), session=_SESSION, only_mask=True)) > 128
    return float((m & a).sum() / a.sum())


CUTOUT_WARNINGS = []   # cutouts that may still carry scenery: listed in the QA results for the reviewer


def paint_missing(E):
    idx = json.load(open(os.path.join(BANK, 'index.json')))
    idx.setdefault('elements', {})
    for kind_list, section in (('new_elements', 'elements'), ('new_cast', 'cast'), ('new_props', 'props')):
        for a in E.get(kind_list, []):
            if a['id'] in idx[section]: continue
            kind = a.get('kind') or {'cast': 'cast', 'props': 'prop'}[section]
            sub = 'elements' if section == 'elements' else section
            os.makedirs(os.path.join(BANK, sub), exist_ok=True)
            path = os.path.join(BANK, sub, f"{a['id']}.png")
            tpl = a.get('template', kind)
            prompt = TEMPLATE[tpl].format(p=a['prompt'], hz=int(round(a.get('horizon', 0.5) * 100)), cam=a.get('camera', 'eye level')) + ' ' + \
                STYLE.format(light=a.get('light', 'soft moonlight with warm lamp accents'))
            ref = a.get('ref') and (idx['elements'].get(a['ref']) or idx['props'].get(a['ref']) or idx['cast'].get(a['ref']))
            opaque = kind == 'sky' or tpl == 'backdrop'      # a room painted edge to edge is a backdrop, even as a 'ground' layer
            log(f'painting {section}/{a["id"]} ({kind})')
            apis.seedream(prompt, path, size=SIZE[kind], transparent=not opaque,
                          reference_url=data_uri(os.path.join(BANK, ref['file'])) if ref else None)
            if not opaque:
                im = ensure_alpha(path)
                flat = bool(a.get('flat')) or any(t in ('page', 'document', 'paper', 'calendar', 'map', 'screen') for t in a.get('tags', []))
                if kind in ('cast', 'prop') and not (is_cutout(im) if not flat else is_cutout_edges(im)):
                    # QA C5: the painter sometimes paints a whole scene around the object. Repaint once, stricter.
                    log(f'{a["id"]}: came back with scenery around it, repainting as an isolated object')
                    strict = prompt + ' ONLY the object itself, alone in the middle of an empty plain background: no sky, no clouds, no land, no buildings, no scenery, no frame.'
                    apis.seedream(strict, path, size=SIZE[kind], transparent=True,
                                  reference_url=data_uri(os.path.join(BANK, ref['file'])) if ref else None)
                    im = ensure_alpha(path)
                    if not (is_cutout(im) if not flat else is_cutout_edges(im)):
                        # don't stop production on a possible false alarm: flag it for the visual review
                        CUTOUT_WARNINGS.append(a['id'])
                        log(f'{a["id"]}: still looks like it has scenery after a repaint; flagged for the QA reviewer (C5)')
                if kind == 'near' and is_solid_near(a) and not reaches_bottom(im):
                    # QA C9: a wall or log painted as a band floats over the ground. Repaint once, running off the bottom.
                    log(f'{a["id"]}: stops short of the bottom edge, repainting so it runs off the frame')
                    strict = prompt + ' The object fills the bottom of the picture and runs off the bottom edge, cut by the frame: no ground, gap or shadow below it.'
                    apis.seedream(strict, path, size=SIZE[kind], transparent=True,
                                  reference_url=data_uri(os.path.join(BANK, ref['file'])) if ref else None)
                    im = ensure_alpha(path)
                    if not reaches_bottom(im):
                        CUTOUT_WARNINGS.append(a['id'])
                        log(f'{a["id"]}: still floats after a repaint; flagged for the QA reviewer (C9)')
                if kind in ('cast', 'prop'): im = im.crop(im.getchannel('A').point(lambda v: 255 if v > 24 else 0).getbbox())
                im.save(path)
            entry = {k: a[k] for k in ('tags', 'time', 'light', 'horizon', 'camera', 'water', 'seat') if k in a}
            from PIL import Image
            w, h = Image.open(path).size
            idx[section][a['id']] = {'file': f'{sub}/{a["id"]}.png', 'kind': kind, 'w': w, 'h': h, **entry}
            save_index(idx)


def compose_scenes(ep, E):
    for name, spec in E['scenes'].items():
        out = os.path.join(ep, 'scenes', name)
        if isinstance(spec, str):          # a whole painted location from the bank (fallback)
            loc = os.path.join(BANK, 'locations', spec)
            if not os.path.exists(os.path.join(loc, 'layers.json')):
                log(f'splitting bank location {spec}')
                run('python3', os.path.join(R, 'split_auto.py'), os.path.join(loc, 'source.png'), loc)
            continue
        if os.path.exists(os.path.join(out, 'layers.json')): continue
        log(f'composing scene {name}')
        os.makedirs(out, exist_ok=True)
        json.dump(spec, open(os.path.join(out, 'scene.json'), 'w'))
        run('python3', os.path.join(R, 'compose_scene.py'), os.path.join(out, 'scene.json'), out)


def voice(ep, E):
    ad = os.path.join(ep, 'audio'); os.makedirs(ad, exist_ok=True)
    if os.path.exists(os.path.join(ad, 'words.json')): return
    os.environ['ELEVENLABS_VOICE'] = CFG['elevenlabs_voice']
    # The recording is kept in the repository and reused while the script and voice stay the same: a
    # re-render to fix a picture must not spend voice credits again (ep 008/009 ran the key dry, 2026-12-15)
    import hashlib, shutil
    key = hashlib.sha1((CFG['elevenlabs_voice'] + '\n' + E['script']).encode()).hexdigest()[:12]
    vc = os.path.join(ep, 'voice_cache')
    cached = os.path.join(vc, key + '.mp3'), os.path.join(vc, key + '.json')
    if all(os.path.exists(f) for f in cached):
        log('reusing the recorded voice (script unchanged)')
        shutil.copy(cached[0], os.path.join(ad, 'raw.mp3')); shutil.copy(cached[1], os.path.join(ad, 'alignment.json'))
    else:
        log('recording Hex')
        apis.elevenlabs_tts(E['script'], os.path.join(ad, 'raw.mp3'), os.path.join(ad, 'alignment.json'))
        if os.path.isdir(vc): shutil.rmtree(vc)          # keep only the recording of the current script
        os.makedirs(vc)
        shutil.copy(os.path.join(ad, 'raw.mp3'), cached[0]); shutil.copy(os.path.join(ad, 'alignment.json'), cached[1])
    al = json.load(open(os.path.join(ad, 'alignment.json')))
    ch, st, en = al['characters'], al['character_start_times_seconds'], al['character_end_times_seconds']
    words, cur = [], None
    for c, s, e in zip(ch, st, en):
        if c.isspace():
            if cur: words.append(cur); cur = None
            continue
        if cur is None: cur = {'w': c, 'start': s, 'end': e}
        else: cur['w'] += c; cur['end'] = e
    if cur: words.append(cur)
    # tighten: long pauses shortened to 0.32 s (Ricks Clips pace), word times remapped
    sr = 44100
    pcm = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', os.path.join(ad, 'raw.mp3'), '-ac', '1', '-ar', str(sr), '-f', 's16le', '-'],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(pcm, np.int16).astype(np.float32)
    keep, t_new, segs = [], 0.0, []
    lead = min(0.12, words[0]['start'])
    cut_from = words[0]['start'] - lead
    for i, w in enumerate(words):
        nxt = words[i + 1]['start'] if i + 1 < len(words) else w['end'] + 0.4
        gap = nxt - w['end']
        segs.append((w, i))
        if gap > 0.36 or i + 1 == len(words):
            seg_end = w['end'] + min(gap, 0.32) if i + 1 < len(words) else w['end'] + 0.4
            a, b = int(cut_from * sr), int(min(seg_end, len(x) / sr) * sr)
            piece = x[a:b].copy(); f = min(220, len(piece) // 4)
            if f: piece[:f] *= np.linspace(0, 1, f); piece[-f:] *= np.linspace(1, 0, f)
            for ww, _ in segs:
                ww['start'] = round(ww['start'] - cut_from + t_new, 3); ww['end'] = round(ww['end'] - cut_from + t_new, 3)
            keep.append(piece); t_new += len(piece) / sr; segs = []
            cut_from = nxt - 0.04
    y = np.concatenate(keep)
    y = (y / max(1.0, np.abs(y).max() / 30000)).astype(np.int16)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 's16le', '-ar', str(sr), '-ac', '1', '-i', '-',
                    '-af', 'loudnorm=I=-15:TP=-1.5:LRA=9', '-ar', '44100', os.path.join(ad, 'voice.wav')], input=y.tobytes(), check=True)
    json.dump(words, open(os.path.join(ad, 'words.json'), 'w'))
    log(f'voice {t_new:.1f}s, {len(words)} words')
    # QA S3/F2: the finished video runs about 1.5 s longer than the voice; the limit is 82 s. Stop here,
    # before an hour of rendering, rather than at the quality check (eps 005, 006, 008 failed F2)
    if t_new > 50.0:
        raise RuntimeError(f'voice runs {t_new:.1f} s, over the 50 s limit (QA S3): cut a line from the script; '
                           f'the recording is kept, so only the new script costs voice credits')


def paint_detail(E):
    """'3 new pictures to paint' or 'all art reused from the bank' (best effort: never breaks production)."""
    try:
        idx = json.load(open(os.path.join(BANK, 'index.json')))
        n = sum(1 for kl, sec in (('new_elements', 'elements'), ('new_cast', 'cast'), ('new_props', 'props'))
                for a in E.get(kl, []) if a['id'] not in idx.get(sec, {}))
        return f'{n} new picture{"s" if n != 1 else ""} to paint' if n else 'all art reused from the bank'
    except Exception:
        return None


MAX_ZOOMS, MAX_ZOOM = 3, 1.35


def normalize(ep, E):
    """House rules enforced on every episode, whoever wrote it:
    - no sign-off (owner, 2026-12-20: the Short ends on its twist line so it loops); an old-style
      "Case closed. Hex out." line and its shot are removed
    - close-ups only on something named (a cast member or prop in the shot), at most 3, no deeper than 1.35x"""
    changed = False
    old = 'Case closed. Hex out.'
    if E['script'].rstrip().endswith(old):
        E['script'] = E['script'].rstrip()[:-len(old)].rstrip(); changed = True
    if len(E['shots']) > 1 and norm_cue(E['shots'][-1]['cue']).startswith('case closed'):
        E['shots'].pop(); changed = True
    zooms = 0
    for s in E['shots']:
        if s.get('zoom', 1) <= 1: continue
        if not (s.get('cast') or s.get('prop')) or zooms >= MAX_ZOOMS:
            s.pop('zoom', None); s.pop('focus', None); changed = True; continue
        if s['zoom'] > MAX_ZOOM: s['zoom'] = MAX_ZOOM; changed = True
        zooms += 1
    if changed:
        json.dump(E, open(os.path.join(ep, 'episode.json'), 'w'), indent=1)
        log('house rules applied (no sign-off / close-ups)')
    return E


def norm_cue(t):
    return ''.join(c for c in t.lower() if c.isalnum() or c == ' ').strip()


def produce(ep):
    E = json.load(open(os.path.join(ep, 'episode.json')))
    sp = os.path.join(ep, 'status.json')
    st = json.load(open(sp)) if os.path.exists(sp) else {}
    if st.get('state') in ('qa', 'qa_failed', 'ready', 'posted', 'skipped'): log('nothing to do:', st['state']); return
    st['attempts'] = st.get('attempts', 0) + 1; st['state'] = 'producing'
    json.dump(st, open(sp, 'w'), indent=1)
    eid = os.path.basename(os.path.normpath(ep))
    base = {'title': E.get('title', eid), 'test': bool(E.get('test')), 'attempt': st['attempts'], 'state': 'producing'}
    try:
        E = normalize(ep, E)
        apis.new_episode_budget()
        report(eid, stage='painting', progress=0.0, detail=paint_detail(E), **base); paint_missing(E)
        report(eid, stage='composing', progress=0.0, detail=f"{len(E.get('scenes', {}))} scenes", **base); compose_scenes(ep, E)
        report(eid, stage='voice', progress=0.0, detail=f"{len(E.get('script', '').split())} words", **base); voice(ep, E)
        report(eid, stage='planning', progress=0.0, detail=f"{len(E.get('shots', []))} shots", **base)
        log('planning the edit'); run('python3', os.path.join(R, 'plan_edit.py'), ep)
        total = json.load(open(os.path.join(ep, 'timeline.json')))['total']
        if not os.path.exists(os.path.join(ep, 'ep_frames.mp4')):
            log('rendering')
            report(eid, stage='rendering', progress=0.0, detail=f'{total:.0f} s of video', **base)
            p = subprocess.Popen(['python3', os.path.join(R, 'render_shot.py'), ep, 'video', f'{total:.3f}', str(CFG.get('motion_blur', 2))],
                                 env={**os.environ, 'PAGE': 'episode.html', 'TAG': 'ep', 'EDIT': os.path.join(ep, 'edit.json')},
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            for line in p.stdout:
                print(line, end='', flush=True)
                m = line.split()[0] if line.strip() else ''
                if '/' in m and m.replace('/', '').isdigit():
                    a, b = int(m.split('/')[0]), int(m.split('/')[1])
                    report(eid, stage='rendering', progress=round(a / max(1, b), 3), frames_done=a, frames_total=b,
                           detail=f'{total:.0f} s of video', **base)
            if p.wait(): raise RuntimeError('render failed')
        report(eid, stage='finishing', progress=0.0, **base)
        log('music and sound effects')
        try: run('python3', os.path.join(R, 'sound.py'), ep)
        except Exception as e: log('sound design failed, plain ambience instead:', e)   # never blocks an episode
        log('captions and mix'); run('python3', os.path.join(R, 'finish.py'), ep)
        report(eid, stage='uploading', progress=0.0, **base)
        os.environ.update(R2_ACCOUNT_ID=CFG['r2_account_id'], R2_BUCKET=CFG['r2_bucket'], R2_PUBLIC_BASE=CFG['r2_public_base'])
        url = apis.r2_upload(os.path.join(ep, 'final.mp4'), f"episodes/{os.path.basename(os.path.normpath(ep))}.mp4")
        st.update(state='qa', video_url=url, title=E['title'], description=E.get('description', ''), tags=E.get('tags', []),
                  publish_at=E.get('publish_at'), finished=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))
        log('made:', url)
        # quality gate (pipeline/QA_CHECKLIST.md): automatic checks + a per-shot contact sheet for the QA reviewer
        report(eid, stage='qa', progress=1.0, **{**base, 'state': 'qa'}, video_url=url, detail='automatic checks')
        sheet = os.path.join(ep, 'qa_sheet.jpg')
        try:
            import qa_video
            auto = qa_video.check(ep, os.path.join(ep, 'final.mp4'), sheet)
        except Exception as e:
            auto = [{'id': 'QA', 'ok': False, 'detail': f'automatic checks crashed: {e}'[:300]}]
        auto.append({'id': 'C5', 'ok': not CUTOUT_WARNINGS,
                     'detail': ('may still have scenery around them, look closely: ' + ', '.join(CUTOUT_WARNINGS)) if CUTOUT_WARNINGS else 'new cutouts are clean'})
        thumb = os.path.join(ep, 'thumbnail.jpg')
        try:                               # one 9:16 thumbnail for YouTube Shorts, TikTok and Reels (QA T3)
            import thumbnail
            _, t3 = thumbnail.make(ep, thumb)
            st['thumbnail_url'] = apis.r2_upload(thumb, f'thumbnails/{eid}.jpg', content_type='image/jpeg')
            auto.append(t3)
        except Exception as e:
            auto.append({'id': 'T3', 'ok': False, 'detail': f'thumbnail not made: {e}'[:300]})
        st['qa'] = {'auto': auto, 'auto_at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}
        bad = [a for a in auto if not a['ok']]
        log('automatic QA:', 'all passed' if not bad else '; '.join(f"{a['id']} {a['detail']}" for a in bad))
        try:                               # light copy for the control room's player + the contact sheet (best effort)
            import review_copy; review_copy.make(eid, os.path.join(ep, 'final.mp4'), sheet if os.path.exists(sheet) else None,
                                                 thumb if os.path.exists(thumb) else None)
        except Exception as e:
            log('review copy skipped:', e)
        report(eid, stage='qa', progress=1.0, **{**base, 'state': 'qa'}, video_url=url,
               detail='waiting for the visual check' if not bad else f'{len(bad)} automatic check(s) failed: the reviewer decides')
    except Exception as e:
        st['state'] = 'skipped' if st['attempts'] >= 2 else 'failed'; st['error'] = str(e)[:500]
        report(eid, stage=st['state'], progress=0.0, **{**base, 'state': st['state']}, error=st['error'])
        json.dump(st, open(sp, 'w'), indent=1)
        raise
    json.dump(st, open(sp, 'w'), indent=1)


if __name__ == '__main__':
    produce(sys.argv[1])
