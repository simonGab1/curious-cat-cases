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


def make(ep_id, src, sheet=None):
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

    # add it to the branch, keeping only the newest copies
    if subprocess.run(['git', 'fetch', '-q', 'origin', BRANCH], cwd=ROOT, capture_output=True).returncode == 0:
        git('read-tree', 'FETCH_HEAD')
    else:
        git('read-tree', '--empty')
    blob = git('hash-object', '-w', out)
    git('update-index', '--add', '--cacheinfo', f'100644,{blob},videos/{ep_id}.mp4')
    if sheet:                              # the QA contact sheet (one labelled frame per shot)
        git('update-index', '--add', '--cacheinfo', f"100644,{git('hash-object', '-w', sheet)},qa/{ep_id}.jpg")
    files = [l.split('\t')[1] for l in git('ls-files', '-s').splitlines() if '\t' in l]
    for folder in ('videos/', 'qa/'):                # episode ids start with their number: lowest = oldest
        mine = sorted(f for f in files if f.startswith(folder))
        for f in mine[:max(0, len(mine) - KEEP)]:
            git('update-index', '--force-remove', f)
    tree = git('write-tree')
    commit = git('commit-tree', tree, '-m', f'Review copy of {ep_id}')
    git('push', '-q', '-f', 'origin', f'{commit}:refs/heads/{BRANCH}')
    print(f'review copy {ep_id}: {mb:.1f} MB -> {BRANCH}:videos/{ep_id}.mp4')


if __name__ == '__main__':
    make(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
