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
