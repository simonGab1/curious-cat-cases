"""Thumbnails for already-finished episodes: make, upload to R2 and the review-media branch, record the URL.
  python pipeline/make_thumbnails.py <episode id> [...]"""
import json, os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'pipeline'))
import apis, thumbnail, review_copy
CFG = json.load(open(os.path.join(ROOT, 'pipeline', 'config.json')))
os.environ.update(R2_ACCOUNT_ID=CFG['r2_account_id'], R2_BUCKET=CFG['r2_bucket'], R2_PUBLIC_BASE=CFG['r2_public_base'])

done = []
for eid in sys.argv[1:]:
    ep = os.path.join(ROOT, 'episodes', eid)
    out, res = thumbnail.make(ep, os.path.join(ep, 'thumbnail.jpg'))
    url = apis.r2_upload(out, f'thumbnails/{eid}.jpg', content_type='image/jpeg')
    review_copy.add_file(f'thumbs/{eid}.jpg', out, f'Thumbnail of {eid}')
    sp = os.path.join(ep, 'status.json'); S = json.load(open(sp))
    S['thumbnail_url'] = url
    if isinstance(S.get('qa'), dict):
        S['qa']['auto'] = [a for a in S['qa'].get('auto', []) if a.get('id') != 'T3'] + [res]
    json.dump(S, open(sp, 'w'), indent=1); done.append(sp)
    print(eid, url, res)
if done:
    subprocess.run(['git', 'add', *done], cwd=ROOT, check=True)
    subprocess.run(['git', 'commit', '-qm', 'Thumbnails for ' + ', '.join(sys.argv[1:])], cwd=ROOT, check=True)
    for _ in range(4):
        subprocess.run(['git', 'pull', '-q', '--rebase'], cwd=ROOT)
        if subprocess.run(['git', 'push', '-q'], cwd=ROOT).returncode == 0: break
