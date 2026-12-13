"""Render the painted 2.5D test shot.

usage:
  python3 render_shot.py EP stills t1 t2 ...       -> EP/shot_stills/
  python3 render_shot.py EP video DUR [SUB]        -> EP/shot_frames.mp4 (30fps, SUB-frame motion blur)
"""
import base64, http.server, json, os, subprocess, sys, threading, time
from functools import partial
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))


def serve():
    h = partial(http.server.SimpleHTTPRequestHandler, directory=os.path.dirname(HERE))
    h.log_message = lambda *a, **k: None
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv.server_address[1]


def main():
    ep, mode = sys.argv[1], sys.argv[2]
    tl = json.load(open(os.path.join(ep, 'timeline.json')))
    dur = float(sys.argv[3]) if mode == 'video' else tl['shots'][0]['end']
    page = os.environ.get('PAGE', 'shot.html')
    opts = json.loads(os.environ.get('OPTS', '{}')); opts['dur'] = dur
    if os.environ.get('EDIT'): opts['edit'] = json.load(open(os.environ['EDIT']))
    tag = os.environ.get('TAG', 'shot')
    port = serve()
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=[
            '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--disable-gpu-sandbox'])
        pg = b.new_page(viewport={'width': 1080, 'height': 1920})
        logs = []
        pg.on('console', lambda m: logs.append(m.text))
        pg.on('pageerror', lambda e: logs.append('ERR ' + str(e)))
        pg.goto(f'http://127.0.0.1:{port}/renderer/{page}')
        try:
            pg.wait_for_function('window.ready === true', timeout=20000)
            pg.evaluate('([tl, d]) => window.setup(tl, d)', [tl, opts if page != 'shot.html' else dur])
        except Exception:
            print('\n'.join(logs)); raise
        if logs: print('\n'.join(logs[-20:]))
        grab = lambda q: base64.b64decode(pg.evaluate(f'window.frameJPEG({q})').split(',')[1])
        if mode == 'stills':
            out = os.path.join(ep, f'{tag}_stills'); os.makedirs(out, exist_ok=True)
            for t in [float(x) for x in sys.argv[3:]]:
                pg.evaluate(f'window.renderAt({t})')
                open(os.path.join(out, f'{t:05.2f}.jpg'), 'wb').write(grab(0.9))
            print('stills ->', out)
        else:
            sub = int(sys.argv[4]) if len(sys.argv) > 4 else 3
            fps = 30 * sub
            n = int(dur * fps)
            # resumable: raw sub-frames go to chunk files; finished chunks are skipped on a rerun
            cdir = os.path.join(ep, f'{tag}_chunks'); os.makedirs(cdir, exist_ok=True)
            CH = int(os.environ.get('CHUNK', '540'))
            t0 = time.time()
            for c0 in range(0, n, CH):
                cpath = os.path.join(cdir, f'c{c0:06d}.mp4')
                if os.path.exists(cpath): continue
                tmp = cpath + '.part.mp4'
                ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', str(fps), '-c:v', 'mjpeg', '-i', '-',
                                       '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '12', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
                for f in range(c0, min(n, c0 + CH)):
                    pg.evaluate(f'window.renderAt({f / fps})')
                    ff.stdin.write(grab(0.93))
                ff.stdin.close(); ff.wait(); os.replace(tmp, cpath)
                print(f'{min(n, c0 + CH)}/{n} {time.time() - t0:.0f}s', flush=True)
            # assemble: motion blur (average sub-frames), bloom, grain, 30 fps
            lst = os.path.join(cdir, 'list.txt')
            open(lst, 'w').write(''.join(f"file '{os.path.join(cdir, f'c{c0:06d}.mp4')}'\n" for c0 in range(0, n, CH)))
            vf = (f'tmix=frames={sub}:weights={" ".join(["1"] * sub)},fps=30,format=gbrp,'
                  'split[o][b];[b]colorlevels=rimin=0.80:gimin=0.80:bimin=0.80,gblur=sigma=28[g];'
                  '[o][g]blend=all_mode=screen:all_opacity=0.55,noise=alls=5:allf=t,format=yuv420p')
            outp = os.path.join(ep, f'{tag}_frames.mp4')
            subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-vf', vf,
                            '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '17', '-pix_fmt', 'yuv420p', outp], check=True)
            print(f'done {n} frames in {time.time() - t0:.0f}s -> {outp}')
        b.close()


if __name__ == '__main__':
    main()
