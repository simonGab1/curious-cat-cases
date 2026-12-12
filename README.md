# Curious Cat Cases

Automated mystery Shorts narrated by Hex, a cat in a blue wizard hat. Two episodes a day, painted 2.5D style.

## How a day runs
1. **Write**: a scheduled Claude task writes two original mystery scripts in the 7-beat format and a shot plan that reuses the asset bank.
2. **Paint**: anything the bank doesn't have is painted with Seedream 5.5 (BytePlus ModelArk), in the style template `renderer/style_prompt.md`.
3. **Voice**: Hex reads the script through ElevenLabs, with word timings.
4. **Render**: `renderer/split_auto.py` splits each painting into depth layers; `renderer/episode.js` (three.js, headless Chrome) films the shots; captions and audio are mixed with ffmpeg.
5. **Publish**: the video goes to Cloudflare R2, then a scheduled Claude task posts it to YouTube through Windsor.ai.

## Layout
- `bank/`: reusable art. `locations/<id>/source.png` (split into layers at render time), `cast/`, `props/`, `index.json` with tags.
- `renderer/`: splitter, episode renderer, captions/mix, Hex's rig (`assets/hexp`).
- `pipeline/`: API clients (`apis.py`) and non-secret settings (`config.json`).
- `episodes/<id>/`: script, shot list and edit list per episode.

## Secrets (GitHub › Settings › Secrets and variables › Actions)
`ARK_API_KEY`, `ELEVENLABS_API_KEY`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`. Never commit keys.
