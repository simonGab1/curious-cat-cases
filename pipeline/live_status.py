"""Live progress for the dashboard: one JSON per episode on the 'pipeline-status' branch,
replaced on every update (a single orphan commit, force-pushed, so the branch never grows).
Only runs inside GitHub Actions; elsewhere it is a no-op."""
import json, os, subprocess, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IDX = os.path.join(tempfile.gettempdir(), 'pipeline-status.idx')
_ready = False
_hist = {}      # ep_id -> {'started': iso, 'stages': [{'stage', 'started', 'ended'}], 'last_push': t}


def _now(): return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())


def _git(*a, inp=None, env=None):
    return subprocess.run(['git', *a], cwd=ROOT, input=inp, capture_output=True, text=True,
                          env={**os.environ, 'GIT_INDEX_FILE': IDX, **(env or {})}).stdout.strip()


def _init():
    global _ready
    if _ready: return
    if subprocess.run(['git', 'fetch', '-q', 'origin', 'pipeline-status'], cwd=ROOT, capture_output=True).returncode == 0:
        _git('read-tree', 'FETCH_HEAD')
    else:
        _git('read-tree', '--empty')
    _ready = True


def report(ep_id, **fields):
    """fields: stage, progress, detail (one short line), frames_done/frames_total during rendering, and the rest as-is.
    Keeps a per-episode history of stage start/end times and works out a render ETA."""
    if not os.environ.get('GITHUB_ACTIONS'): return
    h = _hist.setdefault(ep_id, {'started': _now(), 'stages': [], 'last_push': 0, 'render_t0': None})
    st = fields.get('stage')
    new_stage = not h['stages'] or h['stages'][-1]['stage'] != st
    if new_stage:
        if h['stages']: h['stages'][-1]['ended'] = _now()
        h['stages'].append({'stage': st, 'started': _now()})
    if st == 'rendering' and fields.get('frames_done') is not None:
        if h['render_t0'] is None: h['render_t0'] = (time.time(), fields['frames_done'])
        t0, f0 = h['render_t0']; done = fields['frames_done'] - f0
        if done > 20:
            spf = (time.time() - t0) / done
            fields['sec_per_frame'] = round(spf, 2)
            fields['eta_s'] = int(spf * (fields['frames_total'] - fields['frames_done']))
    # frequent progress lines: push at most every 30 s, stage changes always
    if not new_stage and time.time() - h['last_push'] < 30: return
    h['last_push'] = time.time()
    try:
        run = f"{os.environ.get('GITHUB_SERVER_URL')}/{os.environ.get('GITHUB_REPOSITORY')}/actions/runs/{os.environ.get('GITHUB_RUN_ID')}"
        data = {'id': ep_id, 'updated': _now(), 'run_url': run, 'started': h['started'], 'stages': h['stages'], **fields}
        blob = _git('hash-object', '-w', '--stdin', inp=json.dumps(data))
        # several episodes render at once (one job each), so start from the branch as it is now and push
        # only if nobody else pushed in between; otherwise try again
        for _ in range(4):
            ok = subprocess.run(['git', 'fetch', '-q', 'origin', 'pipeline-status'], cwd=ROOT, capture_output=True).returncode == 0
            base = _git('rev-parse', 'FETCH_HEAD') if ok else ''
            _git('read-tree', 'FETCH_HEAD') if ok else _git('read-tree', '--empty')
            _git('update-index', '--add', '--cacheinfo', f'100644,{blob},status/{ep_id}.json')
            tree = _git('write-tree')
            commit = _git('commit-tree', tree, '-m', f'status {ep_id}: {fields.get("stage")}',
                          env={'GIT_AUTHOR_NAME': 'pipeline', 'GIT_AUTHOR_EMAIL': 'pipeline@users.noreply.github.com',
                               'GIT_COMMITTER_NAME': 'pipeline', 'GIT_COMMITTER_EMAIL': 'pipeline@users.noreply.github.com'})
            lease = f'--force-with-lease=refs/heads/pipeline-status:{base}' if base else '--force'
            if subprocess.run(['git', 'push', '-q', lease, 'origin', f'{commit}:refs/heads/pipeline-status'],
                              cwd=ROOT, capture_output=True).returncode == 0: break
            time.sleep(1)
    except Exception as e:      # progress is nice to have; never let it break production
        print('live status skipped:', e)
