"""Produce every episode that isn't finished yet, committing results back after each one.
A failure is recorded in the episode's status.json (attempts, error) and the run carries on;
the job exits non-zero at the end so GitHub emails the owner. Two failed attempts = skipped."""
import glob, json, os, subprocess, sys, traceback
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'pipeline'))
import produce

def git(*a): subprocess.run(['git', *a], cwd=ROOT, check=True)

def commit(ep, msg):
    keep = [os.path.join(ep, f) for f in ('status.json', 'edit.json', 'captions.json') if os.path.exists(os.path.join(ROOT, ep, f))]
    git('add', 'bank', *keep)
    if subprocess.run(['git', 'diff', '--cached', '--quiet'], cwd=ROOT).returncode:
        git('commit', '-q', '-m', msg)
        for _ in range(3):
            if subprocess.run(['git', 'pull', '-q', '--rebase'], cwd=ROOT).returncode == 0 and \
               subprocess.run(['git', 'push', '-q'], cwd=ROOT).returncode == 0: return
        raise RuntimeError('could not push results')

def latest_state(ep):
    """Status as it is on GitHub now: a run that waited in the queue may have been checked out before an
    earlier run finished this episode, so re-read before starting (and never produce one twice)."""
    subprocess.run(['git', 'pull', '-q', '--rebase'], cwd=ROOT)
    sp = os.path.join(ROOT, ep, 'status.json')
    return json.load(open(sp)) if os.path.exists(sp) else {}


failed = []
for ej in sorted(glob.glob(os.path.join(ROOT, 'episodes', '*', 'episode.json'))):
    ep = os.path.relpath(os.path.dirname(ej), ROOT)
    if os.path.basename(ep).startswith('_'): continue
    sp = os.path.join(ROOT, ep, 'status.json')
    st = json.load(open(sp)) if os.path.exists(sp) else {}
    if st.get('state') in ('qa', 'qa_failed', 'ready', 'posted', 'skipped'): continue
    st = latest_state(ep)
    if st.get('state') in ('qa', 'qa_failed', 'ready', 'posted', 'skipped'): continue
    print(f'=== {ep} (attempt {st.get("attempts", 0) + 1})', flush=True)
    try:
        produce.produce(os.path.join(ROOT, ep))
        commit(ep, f'Produce {os.path.basename(ep)}: made, waiting for QA')
    except Exception:
        traceback.print_exc(); failed.append(ep)
        commit(ep, f'Produce {os.path.basename(ep)}: failed attempt')
if failed:
    print('FAILED:', failed); sys.exit(1)
