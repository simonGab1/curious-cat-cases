"""Produce episodes that aren't finished yet, committing results back after each one.

  python pipeline/run_pending.py --list        JSON list of episodes to produce now (the workflow's plan job)
  python pipeline/run_pending.py --only <ep>   produce one episode (one GitHub job per episode, run in parallel)
  python pipeline/run_pending.py               produce all pending episodes one after another (local use)

A failure is recorded in the episode's status.json (attempts, error); the job exits non-zero so GitHub emails
the owner. Two failed attempts = skipped. Several jobs run at once, so results are committed on top of the
latest main, and bank/index.json is merged (each job only adds its own new art) instead of overwritten."""
import calendar, glob, json, os, subprocess, sys, time, traceback
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'pipeline'))
DONE = ('qa', 'qa_failed', 'ready', 'posted', 'skipped')
LIVE_MINUTES = 15       # an episode with live progress newer than this is being made by another job


def git(*a, check=True, out=False):
    r = subprocess.run(['git', *a], cwd=ROOT, check=check, capture_output=out, text=True)
    return r.stdout if out else r


def _remote_json(path):
    r = subprocess.run(['git', 'show', f'origin/main:{path}'], cwd=ROOT, capture_output=True, text=True)
    return json.loads(r.stdout) if r.returncode == 0 else None


BASE_INDEX = None     # the bank index as this job found it: what it adds on top is the art it painted


def commit(ep, msg):
    """Commit this episode's results and the art it painted, on top of whatever other jobs pushed. Only art this
    job painted is added: an entry the job merely inherited, and that someone removed meanwhile (the QA reviewer
    removing a bad cutout so it is repainted), stays removed (ep 005 wall came back this way, 2026-12-15)."""
    ours = json.load(open(os.path.join(ROOT, 'bank', 'index.json')))
    base = BASE_INDEX or {}
    files = [os.path.join(ep, f) for f in ('status.json', 'edit.json', 'captions.json') if os.path.exists(os.path.join(ROOT, ep, f))]
    if os.path.isdir(os.path.join(ROOT, ep, 'voice_cache')):
        files.append(os.path.join(ep, 'voice_cache'))      # the recording, reused by re-renders (git add also records removals)
    for attempt in range(5):
        git('fetch', '-q', 'origin', '+refs/heads/main:refs/remotes/origin/main')
        git('reset', '-q', 'origin/main')                     # index = latest main; our files stay in the working tree
        theirs = _remote_json('bank/index.json') or {}
        merged, added = json.loads(json.dumps(theirs)), []
        for sec, items in ours.items():
            for k, v in items.items():
                if k not in merged.setdefault(sec, {}) and k not in base.get(sec, {}):
                    merged[sec][k] = v; added.append(os.path.join('bank', v['file']))
        json.dump(merged, open(os.path.join(ROOT, 'bank', 'index.json'), 'w'), indent=1)
        git('add', 'bank/index.json', *[f for f in added if os.path.exists(os.path.join(ROOT, f))], *files)
        if subprocess.run(['git', 'diff', '--cached', '--quiet'], cwd=ROOT).returncode == 0: return
        git('commit', '-q', '-m', msg)
        if subprocess.run(['git', 'push', '-q', 'origin', 'HEAD:main'], cwd=ROOT).returncode == 0:
            git('checkout', '-q', '--', '.', check=False); return
        time.sleep(3 + 4 * attempt)
    raise RuntimeError('could not push results')


def latest_state(ep):
    """Status as it is on GitHub now (a job may have been queued before another finished this episode)."""
    git('fetch', '-q', 'origin', '+refs/heads/main:refs/remotes/origin/main')
    return _remote_json(f'{ep}/status.json') or {}


def live_elsewhere(ep_id):
    """True if another job reported progress on this episode in the last LIVE_MINUTES and hasn't finished."""
    if subprocess.run(['git', 'fetch', '-q', 'origin', 'pipeline-status'], cwd=ROOT, capture_output=True).returncode: return False
    r = subprocess.run(['git', 'show', f'FETCH_HEAD:status/{ep_id}.json'], cwd=ROOT, capture_output=True, text=True)
    if r.returncode: return False
    d = json.loads(r.stdout)
    if d.get('state') in DONE + ('failed',) or d.get('stage') in DONE + ('failed',): return False
    if os.environ.get('GITHUB_RUN_ID') and os.environ['GITHUB_RUN_ID'] in str(d.get('run_url', '')): return False
    t = calendar.timegm(time.strptime(d.get('updated', '1970-01-01T00:00:00Z'), '%Y-%m-%dT%H:%M:%SZ'))
    return time.time() - t < LIVE_MINUTES * 60


def pending():
    out = []
    for ej in sorted(glob.glob(os.path.join(ROOT, 'episodes', '*', 'episode.json'))):
        ep = os.path.relpath(os.path.dirname(ej), ROOT)
        if os.path.basename(ep).startswith('_'): continue
        if latest_state(ep).get('state') in DONE: continue
        if live_elsewhere(os.path.basename(ep)): continue
        out.append(ep)
    return out


def produce_one(ep):
    import produce
    st = latest_state(ep)
    if st.get('state') in DONE: print(f'{ep}: already {st["state"]}'); return True
    if live_elsewhere(os.path.basename(ep)): print(f'{ep}: another job is making it'); return True
    git('checkout', '-q', 'origin/main', '--', ep, 'bank/index.json', check=False)   # start from the latest episode and bank
    global BASE_INDEX
    BASE_INDEX = json.load(open(os.path.join(ROOT, 'bank', 'index.json')))
    print(f'=== {ep} (attempt {st.get("attempts", 0) + 1})', flush=True)
    try:
        produce.produce(os.path.join(ROOT, ep))
        commit(ep, f'Produce {os.path.basename(ep)}: made, waiting for QA'); return True
    except Exception:
        traceback.print_exc()
        commit(ep, f'Produce {os.path.basename(ep)}: failed attempt'); return False


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['--list']:
        print(json.dumps(pending()))
    elif a[:1] == ['--only']:
        sys.exit(0 if produce_one(a[1].rstrip('/')) else 1)
    else:
        failed = [ep for ep in pending() if not produce_one(ep)]
        if failed: print('FAILED:', failed); sys.exit(1)
