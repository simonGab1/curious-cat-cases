# Ten Second Rescue: channel rules

Read this before writing ideas or scripts, making videos, or posting for the Ten Second Rescue channel. (The repository's
root CLAUDE.md is for the other channel, Curious Cat Cases.)

## Owner's standing rules
- **Ideas and scripts go on the idea board (owner, 2026-12-22).** Whenever the owner asks for new ideas or scripts, add
  each one as a card to the board, without being asked again: artifact "10 seconds dashboard",
  https://claude.ai/artifact/15vtppdYhRvmrkyjLX2GjW (slug `00b0302a-4c8e-4368-8e91-1d81e22bbb25`), collection `ideas`.
  Fields: `n` (next free number), `status: "new"`, `style`, `title`, `danger`, `items` (4), `answer`, `why`, `trap`,
  `hook`, and for scripts also `script` (list of `{part, text}`), `episode` (folder), `post` (planned date), `review`
  (one-line summary of the growth review). Add the character picture (`image: "img/<id>.webp"`, published as a file of the
  artifact) once it is painted. Never change or delete the owner's decisions (`status`, `note`) on existing cards.
- **The growth expert reviews every script before anything is made (owner, 2026-12-19).** See `GROWTH.md`
  ("Before any video is made"). Apply its changes, record them in the plan's `applied_insights`, then produce.
- **Accepted cards keep their character.** An episode made from a card uses the card's cutout (`hero` in plan.json).
- Christmas themes now; New Year themes come later, when the owner asks.

## How things are made
- Episode folders: `channels/ten-second-rescue/<epNNN-name>/plan.json`. Queue folders in `queue.txt` and push to the
  `ten-second-rescue` branch: the `tsr-assets` GitHub workflow paints (Seedream), records Emma's lines (ElevenLabs voice
  `RVdyKCVrUbml5wWND689`), renders (`render.py`) and commits the results back. Thumbnails: `thumbnail.py <dir>`.
- Characters live in the bank: `cast/out/`. Items never get faces.
- Posting: the owner uploads to YouTube as Private ("not made for kids"); then set title, description, tags and
  `publish_at` through Windsor (YouTube account `209369`), one a day at 12:00 New York time.

## Long riddle videos (owner approved the first two scripts, 2026-12-28)
- One folder per video: `longNNN-name/` with `script.json` (approved words), `layout.json` (positions, clue layers, zooms) and `out/`.
- Pictures: Higgsfield `seedream_v5_pro` with `use_unlim: true` (0 credits), made from a chat session. Paint scenes clean; every clue is a separate layer.
- Voice: ElevenLabs connector (half price while the launch offer lasts), model `eleven_multilingual_v2`, Emma. Word times: faster-whisper in the
  Higgsfield sandbox (`word@seconds`), then `whisper_to_alignment.py`.
- Render: `python render_long.py <dir> out.mp4` (parts are kept, so it can resume). Check: `python qa_long.py <dir> out.mp4`. Mistakes: `QA_LIST.md`.
- Finished files are over GitHub's 100 MB limit: never commit them.

## Choices videos ("Save Gary", owner approved the look, Emma's speed and the script, 2026-12-29)
- One folder: `long003-gary-ship/` with `script.json`, `layout_a.py` + `layout_b.py` (where things are, which word brings which picture; run `layout_all.py`),
  `raw/` (pictures), `voice/` (one recording per puzzle + word times) and `thumbnail.py`.
- Voice: ElevenLabs `eleven_v4`, tags `[excited] [speaking very fast]`, sped up 1.12x. One take per puzzle holds question, timer line, answer and bridge.
- Render: `python render_choices.py <dir> out.mp4` (about 8 minutes; parts are kept). Check: `python qa_choices.py <dir> out.mp4`, then
  `python contact.py out.mp4 /tmp/c` and look at every sheet, then a blind test with someone who has not seen the answers.
- Pictures: at most 2 at a time on the free plan, about 90 s each. Always pass Gary's reference picture. Fix details with an "Edit this picture, change only this" prompt.

## Which YouTube channel (owner, 2026-12-29)
- **Everything new (long videos and Shorts) goes to the new "Ten Second Rescue" channel: Windsor YouTube account `238514`**, channel id
  `UCG1SJ0R07Lw7s4pbwgykxAg`. The old channel (Windsor `209369`, also called "Ten Second Rescue") can't use custom thumbnails; don't post there.
  Older notes that say `209369` are about the old channel.
