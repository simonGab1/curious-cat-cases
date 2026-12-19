"""Ten Second Rescue: paint one episode's art with Seedream and record its lines with ElevenLabs.

Same services and clients as Curious Cat Cases (pipeline/apis.py); keys come from GitHub secrets.
Usage: python channels/ten-second-rescue/make_assets.py channels/ten-second-rescue/test001
Writes <dir>/out/: <art id>.png, <line id>.mp3 and <line id>.json (character timings).
"""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'pipeline'))
import apis
import numpy as np
from PIL import Image

CUTOUT = ' Single object only, isolated on a fully transparent background: no floor, no shadow, no scenery, no text.'
BACKGROUND = ' Full scene filling the whole frame. No text, no lettering, no watermark.'


def ensure_alpha(path):
    im = Image.open(path).convert('RGBA')
    if (np.array(im)[:, :, 3] < 250).mean() < 0.05:
        from rembg import remove
        im = remove(im)
        print('  background removed (painter returned an opaque image)')
    im.save(path)
    return im


def border_clear(im):
    a = np.asarray(im.getchannel('A'), dtype=np.float32)
    border = np.concatenate([a[:4].ravel(), a[-4:].ravel(), a[:, :4].ravel(), a[:, -4:].ravel()])
    return border.mean() < 40 and (a < 10).mean() > 0.25


def main(d):
    plan = json.load(open(os.path.join(d, 'plan.json')))
    out = os.path.join(d, 'out'); os.makedirs(out, exist_ok=True)
    cfg = json.load(open('pipeline/config.json'))
    os.environ.setdefault('SEEDREAM_MODEL', cfg['seedream_model'])
    if plan.get('hero'):   # an accepted idea keeps the character shown on its card (cast bank)
        import shutil
        dst = os.path.join(out, 'puppy.png')
        if not os.path.exists(dst): shutil.copy(plan['hero'], dst)
    for a in plan['art']:
        path = os.path.join(out, a['id'] + '.png')
        if os.path.exists(path): continue
        cut = a['kind'] == 'cutout'
        prompt = (a.get('style') or plan['style']) + ' ' + a['prompt'] + (CUTOUT if cut else BACKGROUND)
        if a['id'].startswith('item'):   # items are plain objects: faces make it look like a kids' video and can hint the answer
            prompt += ' A plain ordinary object: no face, no eyes, no mouth, no cartoon features.'
        print('painting', a['id'])
        ref = None
        if a.get('reference'):
            import base64, io
            im = Image.open(os.path.join(out, a['reference'] + '.png')).convert('RGBA')
            bg = Image.new('RGBA', im.size, (255, 255, 255, 255)); bg.alpha_composite(im)
            bg = bg.convert('RGB'); bg.thumbnail((1024, 1024)); b = io.BytesIO(); bg.save(b, 'JPEG', quality=88)
            ref = 'data:image/jpeg;base64,' + base64.b64encode(b.getvalue()).decode()
        apis.seedream(prompt, path, size=a['size'], transparent=cut, reference_url=ref)
        if cut:
            im = ensure_alpha(path)
            if not border_clear(im):
                print('  not a clean cutout, repainting once')
                apis.seedream(prompt + ' ONLY the object itself in the middle of an empty plain background.', path, size=a['size'], transparent=True)
                ensure_alpha(path)
    os.environ['ELEVENLABS_VOICE'] = plan['voice']
    for ln in plan['lines']:
        mp3 = os.path.join(out, ln['id'] + '.mp3')
        if os.path.exists(mp3): continue
        print('voice', ln['id'])
        apis.elevenlabs_tts(ln['text'], mp3, os.path.join(out, ln['id'] + '.json'))


if __name__ == '__main__':
    main(sys.argv[1])
