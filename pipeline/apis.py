"""Thin clients for the three paid services the daily pipeline calls.

All keys come from environment variables (GitHub Actions secrets), never from files:
  ARK_API_KEY, SEEDREAM_MODEL           BytePlus ModelArk (Seedream images)
  ELEVENLABS_API_KEY, ELEVENLABS_VOICE  ElevenLabs (Hex's voice)
  R2_ACCOUNT_ID, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY, R2_BUCKET, R2_PUBLIC_BASE  Cloudflare R2

Each call is guarded by a daily budget (MAX_IMAGES_PER_RUN) so a bug can't run up a bill.
"""
import base64, json, os, time, urllib.request

ARK_BASE = os.environ.get('ARK_BASE', 'https://ark.ap-southeast.bytepluses.com/api/v3')
MAX_IMAGES_PER_RUN = int(os.environ.get('MAX_IMAGES_PER_RUN', '14'))
_images_made = 0


def new_episode_budget():
    """The image cap applies per episode (a run can produce several episodes)."""
    global _images_made
    _images_made = 0


def _post(url, body, headers, timeout=300):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={'Content-Type': 'application/json', **headers})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read(), r.headers
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503) and attempt < 2:
                time.sleep(10 * (attempt + 1)); continue
            raise RuntimeError(f'{url} -> HTTP {e.code}: {e.read()[:400]!r}')


def _download(url, tries=5):
    """Fetch a finished image. Safe to retry: downloading again costs nothing."""
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'curious-cat-cases/1.0'})
            with urllib.request.urlopen(req, timeout=120) as r:
                n = int(r.headers.get('Content-Length') or 0); b = r.read()
                if n and len(b) != n: raise IOError(f'short read {len(b)}/{n}')
                return b
        except Exception as e:
            if i == tries - 1: raise
            time.sleep(3 * (i + 1))


def seedream(prompt, out_path, size='1152x2048', transparent=False, reference_url=None):
    """One Seedream image saved to out_path (PNG). size: WxH."""
    global _images_made
    if _images_made >= MAX_IMAGES_PER_RUN:
        raise RuntimeError(f'image budget reached ({MAX_IMAGES_PER_RUN}); refusing to generate more for this episode')
    body = {'model': os.environ['SEEDREAM_MODEL'], 'prompt': prompt, 'size': size,
            'response_format': 'url', 'watermark': False, 'output_format': 'png'}
    if transparent: body['background'] = 'transparent'
    if reference_url: body['image'] = reference_url
    hdr = {'Authorization': f"Bearer {os.environ['ARK_API_KEY']}"}
    try:
        raw, _ = _post(f'{ARK_BASE}/images/generations', body, hdr)
    except RuntimeError as e:
        # a 400 means the request itself was refused (nothing was painted or billed):
        # drop the optional extras and try once more; transparency is then made afterwards
        if 'HTTP 400' not in str(e) or not ({'background', 'image'} & set(body)): raise
        print('seedream: retrying without background/reference:', str(e)[:200])
        body.pop('background', None); body.pop('image', None)
        raw, _ = _post(f'{ARK_BASE}/images/generations', body, hdr)
    data = json.loads(raw)['data'][0]
    png = base64.b64decode(data['b64_json']) if 'b64_json' in data else _download(data['url'])
    open(out_path, 'wb').write(png)
    _images_made += 1
    return out_path


def elevenlabs_tts(text, out_mp3, out_alignment_json, model='eleven_multilingual_v2'):
    """Hex's voice with character timings (used for captions and the mouth)."""
    voice = os.environ['ELEVENLABS_VOICE']
    raw, _ = _post(f'https://api.elevenlabs.io/v1/text-to-speech/{voice}/with-timestamps',
                   {'text': text, 'model_id': model, 'voice_settings': {'stability': 0.5, 'similarity_boost': 0.75}},
                   {'xi-api-key': os.environ['ELEVENLABS_API_KEY']})
    j = json.loads(raw)
    open(out_mp3, 'wb').write(base64.b64decode(j['audio_base64']))
    json.dump(j.get('normalized_alignment') or j['alignment'], open(out_alignment_json, 'w'))
    return out_mp3


def r2_upload(path, key, content_type='video/mp4'):
    """Upload to the R2 bucket; returns the public URL Windsor will pull from."""
    import boto3
    s3 = boto3.client('s3', endpoint_url=f"https://{os.environ['R2_ACCOUNT_ID']}.r2.cloudflarestorage.com",
                      aws_access_key_id=os.environ['R2_ACCESS_KEY_ID'], aws_secret_access_key=os.environ['R2_SECRET_ACCESS_KEY'],
                      region_name='auto')
    s3.upload_file(path, os.environ['R2_BUCKET'], key, ExtraArgs={'ContentType': content_type})
    return f"{os.environ['R2_PUBLIC_BASE'].rstrip('/')}/{key}"
