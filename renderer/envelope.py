"""Add a 30 fps loudness envelope of the voice to timeline.json (drives Hex's mouth)."""
import json, subprocess, sys
import numpy as np
ep = sys.argv[1]
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{ep}/audio/voice_final.wav', '-ac', '1', '-ar', '24000', '-f', 's16le', '-'], capture_output=True).stdout
x = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
hop = 800  # 24000 / 30
n = len(x) // hop
rms = np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(1))
rms = np.convolve(rms, np.ones(3) / 3, mode='same')
env = (rms / (np.percentile(rms, 97) + 1e-9)).clip(0, 1)
tl = json.load(open(f'{ep}/timeline.json'))
tl['env'] = [round(float(v), 3) for v in env]
json.dump(tl, open(f'{ep}/timeline.json', 'w'), indent=1)
print(len(env), 'envelope frames')
