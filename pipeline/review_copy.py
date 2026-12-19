"""Small review copy of a finished episode for the control room's player.

claude.ai pages may only play video that is one of the page's own files, so the full video on R2 can't play
there. This makes a light 540x960 copy and keeps it on the 'review-media' branch (one orphan commit,
force-pushed, holding only the latest copies), where the dashboard sync picks it up and adds it to the page.

usage: python3 pipeline/review_copy.py EPISODE_ID SOURCE        (SOURCE: a path or an https URL)
"""
import os, subprocess, sys, tempfile, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BRANCH, KEEP = 'review-media', 12
IDX = os.path.join(tempfile.gettempdir(), 'review-media.idx')


def git(*a, inp=None):
    r = subprocess.run(['git', *a], cwd=ROOT, input=inp, capture_output=True,
                       env={**os.environ, 'GIT_INDEX_FILE': IDX})
    if r.returncode: raise RuntimeError(f'git {a[0]} failed: {r.stderr.decode()[:300]}')
    return r.stdout.decode().strip()


def _push(files, msg):
    """Add files to the branch, keeping only the newest per folder. Several jobs finish at once, so start from
    the branch as it is now and push only if nobody pushed in between; otherwise try again."""
    for attempt in range(5):
        if subprocess.run(['git', 'fetch', '-q', 'origin', BRANCH], cwd=ROOT, capture_output=True).returncode == 0:
            base = git('rev-parse', 'FETCH_HEAD'); git('read-tree', 'FETCH_HEAD')
        else:
            base = ''; git('read-tree', '--empty')
        for path, local in files.items():
            git('update-index', '--add', '--cacheinfo', f"100644,{git('hash-object', '-w', local)},{path}")
        names = [l.split('\t')[1] for l in git('ls-files', '-s').splitlines() if '\t' in l]
        for folder in ('videos/', 'qa/', 'thumbs/'):       # episode ids start with their number: lowest = oldest
            mine = sorted(f for f in names if f.startswith(folder))
            for f in mine[:max(0, len(mine) - KEEP)]:
                git('update-index', '--force-remove', f)
        commit = git('commit-tree', git('write-tree'), '-m', msg)
        lease = f'--force-with-lease=refs/heads/{BRANCH}:{base}' if base else '--force'
        if subprocess.run(['git', 'push', '-q', lease, 'origin', f'{commit}:refs/heads/{BRANCH}'], cwd=ROOT,
                          capture_output=True, env={**os.environ, 'GIT_INDEX_FILE': IDX}).returncode == 0:
            return
        import time; time.sleep(2 + 3 * attempt)
    raise RuntimeError('could not push to ' + BRANCH)


def add_file(path, local, msg):
    _push({path: local}, msg)


def make(ep_id, src, sheet=None, thumb=None):
    tmp = tempfile.mkdtemp()
    if src.startswith('https://'):
        local = os.path.join(tmp, 'src.mp4')
        req = urllib.request.Request(src, headers={'User-Agent': 'Mozilla/5.0 curious-cat-cases'})
        with urllib.request.urlopen(req, timeout=300) as r, open(local, 'wb') as f:
            while chunk := r.read(1 << 20): f.write(chunk)
        src = local
    out = os.path.join(tmp, f'{ep_id}.mp4')
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', src, '-vf', 'scale=540:960', '-c:v', 'libx264',
                    '-preset', 'veryfast', '-crf', '30', '-c:a', 'aac', '-b:a', '64k', '-movflags', '+faststart', out], check=True)
    mb = os.path.getsize(out) / 1e6
    if mb > 30: raise RuntimeError(f'review copy too big ({mb:.0f} MB)')

    files = {f'videos/{ep_id}.mp4': out}
    if sheet: files[f'qa/{ep_id}.jpg'] = sheet          # the QA contact sheet (one labelled frame per shot)
    if thumb: files[f'thumbs/{ep_id}.jpg'] = thumb       # the 9:16 thumbnail, shown on the control room's cards
    _push(files, f'Review copy of {ep_id}')
    print(f'review copy {ep_id}: {mb:.1f} MB -> {BRANCH}:videos/{ep_id}.mp4')


if __name__ == '__main__':
    make(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
