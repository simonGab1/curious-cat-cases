"""Live progress for the dashboard: one JSON per episode on the 'pipeline-status' branch,
replaced on every update (a single orphan commit, force-pushed, so the branch never grows).
Only runs inside GitHub Actions; elsewhere it is a no-op."""
import json, os, subprocess, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IDX = os.path.join(tempfile.gettempdir(), 'pipeline-status.idx')
_ready = False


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
    if not os.environ.get('GITHUB_ACTIONS'): return
    try:
        _init()
        run = f"{os.environ.get('GITHUB_SERVER_URL')}/{os.environ.get('GITHUB_REPOSITORY')}/actions/runs/{os.environ.get('GITHUB_RUN_ID')}"
        data = {'id': ep_id, 'updated': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'run_url': run, **fields}
        blob = _git('hash-object', '-w', '--stdin', inp=json.dumps(data))
        _git('update-index', '--add', '--cacheinfo', f'100644,{blob},status/{ep_id}.json')
        tree = _git('write-tree')
        commit = _git('commit-tree', tree, '-m', f'status {ep_id}: {fields.get("stage")}',
                      env={'GIT_AUTHOR_NAME': 'pipeline', 'GIT_AUTHOR_EMAIL': 'pipeline@users.noreply.github.com',
                           'GIT_COMMITTER_NAME': 'pipeline', 'GIT_COMMITTER_EMAIL': 'pipeline@users.noreply.github.com'})
        subprocess.run(['git', 'push', '-q', '-f', 'origin', f'{commit}:refs/heads/pipeline-status'], cwd=ROOT, capture_output=True)
    except Exception as e:      # progress is nice to have; never let it break production
        print('live status skipped:', e)
