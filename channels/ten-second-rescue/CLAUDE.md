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

## Which YouTube channel (owner, 2026-12-29, final)
- **Everything new (long videos and Shorts) goes to the former Curious Cat Cases channel, rebranded "Ten Second Rescue": Windsor YouTube account
  `177103`**, channel id `UCHrdbvc8UfGafB6Ek2j8RqA` (curiouscatcases@gmail.com). Custom thumbnails work there. All Hex videos on it are private.
- Three channels share the name. Don't use `209369` (10secondssave, the old one, 14 subscribers) or `238514` (simon_gab, tried for an hour).
- Save Gary is video `WjAbWsdirs8` on `177103`: title, description, tags and translations (es, fr, hi, pt-BR) set 2026-12-29.
  A private copy, `ymBBvYWlV8w`, is still on `238514`: never publish both.
- Languages page there: Add language > pick > fill title and description > Update.

## Adding subtitles to a YouTube video (works in the built-in browser, 2026-12-29)
1. `long003-gary-ship/subtitles/make_srt.py` builds one .srt per language from `<lang>.txt` (one line per line of `lines.json`). Commit the .srt files so the browser can load them.
2. Studio > Languages > click the language > Manual subtitles > Add > Upload file. Stop at the "With timing" box; don't press Continue (it opens a file picker).
3. With JavaScript, fetch the .srt from raw.githubusercontent.com and set it on `ytve-captions-editor-upload-dialog input[type=file]`, then send a `change` event. Check the language name and first line, then Publish.
4. English goes through "Upload manual" and is saved as a draft: open English > the three dots > Edit > Publish.

## Launching a video
Go through `LAUNCH_CHECKLIST.md` for every video and raise anything missing yourself.

## Pictures
No render before every picture has passed the PICTURE CHECK in `QA_LIST.md` with the close-up sheets from `closeup.py`.
- Gary Shorts on `177103` (private, uploaded 2026-12-30): doors `ZzV0jkrCyaU`, kitchen `ao_rkMSkor4`, raft `Qv7CBUmhZGQ`. Title, description, tags, English, AI "No", paid promotion "No", related video `WjAbWsdirs8` and 4 translations set in Studio. Text: `long003-gary-ship/shorts/upload.json`. Plan: Dec 30 5 PM, Jan 1 4 PM, Jan 2 4 PM ET; ski long video target Jan 3 10 AM ET.
- The custom thumbnail upload works for Shorts on this channel (`short_thumbs.py`).
- Scheduled 2026-12-30 through Windsor `publish_at` (seen in Studio): doors Dec 30 5 PM, kitchen Jan 1 4 PM, raft Jan 2 4 PM ET. Owner's time zone is Toronto (Eastern).
- Cliffhanger Short (test, owner asked 2026-12-30): `render_cliff.py`, stops before the answer of choice 17. Don't give the answer in the description or comments. Compare how many viewers it sends to the full video with the three normal Shorts.
- Cliffhanger is `gOGTx_b-1Z0`: all info set, scheduled Dec 30 7 AM ET (owner's choice).
