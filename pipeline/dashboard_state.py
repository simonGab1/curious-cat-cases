"""Build the control room's production status from GitHub, as one JSON document.

usage: python3 pipeline/dashboard_state.py [owner/repo] > state.json
Reads (through the GitHub API, nothing is cloned):
  episodes/<id>/episode.json and status.json   on main
  status/<id>.json                             on the pipeline-status branch (live progress)
"""
import base64, json, subprocess, sys, time

REPO = sys.argv[1] if len(sys.argv) > 1 else 'simonGab1/curious-cat-cases'


def api(path):
    r = subprocess.run(['gh', 'api', f'repos/{REPO}/{path}'], capture_output=True, text=True)
    return json.loads(r.stdout) if r.returncode == 0 and r.stdout.strip() else None


def file_json(path, ref=None):
    j = api(f'contents/{path}' + (f'?ref={ref}' if ref else ''))
    if not j or 'content' not in j: return None
    try: return json.loads(base64.b64decode(j['content']))
    except Exception: return None


eps = []
live = {}
runs = [r for r in (api('actions/workflows/produce.yml/runs?per_page=6') or {}).get('workflow_runs', [])
        if r.get('status') in ('queued', 'in_progress', 'waiting', 'pending')]
active = runs[0] if runs else None
gh_step = None
jobs = {}       # episode id -> its own GitHub job (episodes are made in parallel, one job each)
legacy = False  # an older run that makes all episodes one after another in a single job
for r in runs:
    for j in (api(f"actions/runs/{r['id']}/jobs") or {}).get('jobs', []):
        cur = [s for s in j.get('steps', []) if s.get('status') == 'in_progress']
        step = {'name': cur[0]['name'], 'started': cur[0].get('started_at')} if cur else None
        name = j.get('name', '')
        if name.startswith('episodes/'):
            if j.get('status') in ('queued', 'in_progress', 'waiting', 'pending'):
                jobs[name.split('/', 1)[1]] = {'status': j['status'], 'step': step, 'url': j.get('html_url'), 'started': j.get('started_at')}
        elif name == 'produce' and j.get('status') == 'in_progress':
            legacy = True; gh_step = step or gh_step
for f in api('contents/status?ref=pipeline-status') or []:
    if f.get('name', '').endswith('.json'):
        d = file_json(f['path'], 'pipeline-status')
        if d: live[d['id']] = d
for d in api('contents/episodes') or []:
    if d.get('type') != 'dir' or d['name'].startswith('_'): continue
    eid = d['name']
    E = file_json(f'episodes/{eid}/episode.json')
    if E is None: continue          # not a pipeline episode (e.g. an old hand-made test)
    S = file_json(f'episodes/{eid}/status.json') or {}
    L = live.get(eid, {})
    if not S and L.get('stage') in ('qa', 'qa_failed', 'ready', 'posted', 'skipped', 'failed'):
        L = {}       # the episode was reset for a re-render: its old live record no longer applies
    final = S.get('state') in ('qa', 'qa_failed', 'ready', 'posted', 'skipped')
    J = jobs.get(eid) if not final else None
    if J and J['status'] == 'in_progress' and L.get('stage') in (None, 'ready', 'posted', 'skipped', 'failed', 'qa'):
        L = {}       # its own job is running but hasn't reported progress yet: don't show an old record
    if final: stage = S['state']
    elif L.get('stage'): stage = L['stage']
    elif J: stage = 'working' if J['status'] == 'in_progress' else 'queued'
    elif S.get('state') == 'failed': stage = 'failed'
    else: stage = 'working' if legacy else 'queued'
    eps.append({'id': eid, 'title': E.get('title', eid).replace(' #shorts', ''), 'test': bool(E.get('test')),
                'stage': stage, 'progress': L.get('progress', 1.0 if final else 0.0),
                'attempt': S.get('attempts', L.get('attempt', 0)), 'error': S.get('error') if stage in ('failed', 'skipped') else None,
                'video_url': S.get('video_url'), 'thumbnail_url': S.get('thumbnail_url'), 'run_url': L.get('run_url') or (J['url'] if J else active['html_url'] if active and not final else None),
                'updated': L.get('updated') or S.get('finished'),
                'started': L.get('started') or (J['started'] if J else active.get('run_started_at') if active and not final else None),
                'stages': L.get('stages') or [], 'detail': L.get('detail'),
                'frames_done': L.get('frames_done'), 'frames_total': L.get('frames_total'), 'eta_s': L.get('eta_s'),
                'gh_step': (J['step'] if J else gh_step if legacy else None) if not final else None, 'finished': S.get('finished'),
                'publish_at': S.get('publish_at') or E.get('publish_at'), 'youtube_id': S.get('youtube_id'),
                'posted_at': S.get('posted_at'), 'description': E.get('description', ''), 'tags': E.get('tags', []), 'qa': S.get('qa')})
order = {'working': 0, 'rendering': 0, 'finishing': 0, 'uploading': 0, 'planning': 1, 'voice': 1, 'composing': 1, 'painting': 1,
         'queued': 2, 'failed': 3, 'ready': 4, 'skipped': 5, 'posted': 6}
eps.sort(key=lambda e: (order.get(e['stage'], 9), e['id']))
# an older single-job run works on one episode at a time: if one reports live progress, the rest wait their turn
if legacy and any(e['stage'] not in ('working', 'queued', 'ready', 'posted', 'failed', 'skipped') for e in eps):
    for e in eps:
        if e['stage'] == 'working' and e['id'] not in jobs: e['stage'] = 'queued'; e['gh_step'] = None; e['started'] = None
print(json.dumps({'episodes': eps, 'synced_at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}))
