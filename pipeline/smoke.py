"""Smoke test: proves each secret works, one tiny call per service. Prints no secrets."""
import json, os, sys, time, urllib.request
sys.path.insert(0, os.path.dirname(__file__))
import apis

cfg = json.load(open(os.path.join(os.path.dirname(__file__), 'config.json')))
os.makedirs('smoke_out', exist_ok=True)
ok = {}

def get(url, headers):
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())

# 1) ElevenLabs: find Hex's voice, read one line
try:
    vs = get('https://api.elevenlabs.io/v1/voices', {'xi-api-key': os.environ['ELEVENLABS_API_KEY']})['voices']
    print('ElevenLabs voices on the account:', [(v['name'], v['voice_id']) for v in vs if v.get('category') != 'premade'])
    hex_v = next((v for v in vs if v['voice_id'] == cfg.get('elevenlabs_voice')), None) or next((v for v in vs if 'hex' in v['name'].lower()), None)
    if hex_v:
        os.environ['ELEVENLABS_VOICE'] = hex_v['voice_id']
        apis.elevenlabs_tts("Hex here. If you can hear this, the pipeline can talk.", 'smoke_out/hex.mp3', 'smoke_out/hex_alignment.json')
        ok['elevenlabs'] = f"voice '{hex_v['name']}' id {hex_v['voice_id']}, audio {os.path.getsize('smoke_out/hex.mp3')} bytes"
    else:
        ok['elevenlabs'] = 'key works, but no voice with "Hex" in its name was found'
except Exception as e:
    ok['elevenlabs'] = f'FAILED: {e}'

# 2) Seedream: list models the key can see, then paint one small test image
try:
    try:
        ms = get(f"{apis.ARK_BASE}/models", {'Authorization': f"Bearer {os.environ['ARK_API_KEY']}"})
        print('Seedream models visible:', [m.get('id') for m in ms.get('data', []) if 'seedream' in str(m.get('id', '')).lower()])
    except Exception as e:
        print('model list not available:', e)
    cands = [m for m in [os.environ.get('SEEDREAM_MODEL'), cfg.get('seedream_model')] if m]
    last = None
    for m in cands:
        try:
            os.environ['SEEDREAM_MODEL'] = m
            apis.seedream('Painted storybook illustration of a calm night sky with soft teal clouds and a few stars. No text.', 'smoke_out/seedream_test.png', size='1024x1024')
            ok['seedream'] = f"model {m}, image {os.path.getsize('smoke_out/seedream_test.png')} bytes"; break
        except Exception as e:
            last = e; print(f'model {m}:', e)
    else:
        ok['seedream'] = f'FAILED: {last}'
except Exception as e:
    ok['seedream'] = f'FAILED: {e}'

# 3) R2: upload a file, then fetch it back through the public link
try:
    os.environ.setdefault('R2_ACCOUNT_ID', cfg['r2_account_id'])
    os.environ.setdefault('R2_BUCKET', cfg['r2_bucket'])
    os.environ.setdefault('R2_PUBLIC_BASE', cfg['r2_public_base'])
    open('smoke_out/r2.txt', 'w').write(f'curious cat cases smoke test {time.time()}\n')
    try:
        url = apis.r2_upload('smoke_out/r2.txt', 'smoke/r2.txt', 'text/plain')
    except Exception as e:
        raise RuntimeError(f'upload step: {e}')
    print('R2 upload OK')
    time.sleep(3)
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (curious-cat-cases smoke test)'})
        body = urllib.request.urlopen(req, timeout=30).read().decode()
    except urllib.error.HTTPError as e:
        raise RuntimeError(f'upload OK, but public link {url} returned HTTP {e.code}: {e.read()[:200]!r}')
    ok['r2'] = f'upload + public read OK ({url})' if 'smoke test' in body else f'uploaded, but public link returned: {body[:80]}'
except Exception as e:
    ok['r2'] = f'FAILED: {e}'

print('\n=== SMOKE TEST ===')
for k, v in ok.items(): print(f'{k:11s} {v}')
json.dump(ok, open('smoke_out/result.json', 'w'), indent=1)
sys.exit(1 if any(str(v).startswith('FAILED') for v in ok.values()) else 0)
# rerun
