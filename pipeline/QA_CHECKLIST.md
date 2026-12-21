# QA checklist: every episode passes this before the owner sees it

Every mistake that needed a fix becomes an item here, the day it's found, so it never reaches the owner
twice. Each item says where it's caught:

- **pre**: `pipeline/check_episode.py`, before production (the writer runs it; production would refuse).
- **auto**: `pipeline/qa_video.py`, on the finished video, in production.
- **visual**: the QA reviewer (`pipeline/QA_REVIEWER.md`) looks at the per-shot contact sheet.

A video goes to "Waiting for your review" only when every item passes.

| ID | Check | Where | Came from |
|---|---|---|---|
| S1 | No sign-off: the script ends on its twist or answer line, written to flow back into the hook when the Short loops ("Case closed. Hex out." retired) | pre + auto | Owner, 2026-12-20 (replaces the old sign-off rule from ep 002) |
| H1 | Opening stops the scroll: hook line at most 8 words, shot 0 the most striking picture with a fast push, the hook text (`thumbnail.text`) on screen for the first 2.5 s, Hex reacting in shot 1 or 2 | pre (`check_episode.py`) + auto (`plan_edit` forces a fast first move, `finish.py` draws the hook) + visual | Owner, 2026-12-20, from the analyst's review: calm wide openings, Hex only at the end |
| L1 | Clean loop: the video ends within 0.5 s of the last word, no fade, no silent tail | auto (`qa_video.py`) | Owner, 2026-12-20 |
| S2 | Real story: at least two reliable sources, every fact traceable to them, description has a "Sources:" line | pre + visual (spot-check one fact) | Owner, 2026-12-13: real stories only |
| S3 | Script 75-88 words (70-92 accepted; Hex speaks about 1.9 words a second); video 28-52 s (aim 35-45, owner 2026-12-20). Count the pauses too: many one- or two-word sentences add seconds the word count misses | pre + auto (machine check wanted: duration estimate with sentence pauses, see qa_history "Needs the owner") | Scripts 003/004 ran long; ep 006: 166 words but 82.6 s |
| P1 | Picture follows the words: each shot shows what its line says (the clock reads the time said, the person named is on screen) | pre (cues) + visual | Ep 001 felt out of sync |
| P2 | Cuts land slightly before the word, never late; captions match the voice | auto (plan_edit lead) + visual | Ep 001 felt out of sync |
| P3 | Everything that moves is a cutout that moves; nothing frozen in a background that should move | visual | Ep 001 test: freighter painted into the sea |
| P4 | No shot holds one picture longer than about 4.5 s; split long phrases into two shots, each showing its own words | visual (machine check wanted: flag shots over 4.5 s in plan_edit) | Ep 010: shot 3 held 5.7 s |
| C1 | Calm camera: at most 3 close-ups, each on a named person or prop, at most 1.35x | pre | Ep 002: too many zooms on nothing |
| C2 | No visible layer edges: no railing, wall or ground that stops short of the frame edge | visual | Ep 002: the pier was cut off |
| C3 | No stretched or jagged outlines around cutouts and layers | visual | Ep 002 test: golden fringe on the railing |
| C4 | No empty frame areas: every shot with distant scenery has ground under it | pre + auto (V2) + visual | Ep 005, 003, 006: empty cream lower half; ep 010 shot 12: an `insert:` shot left a flat dark lower third under a floating prop, V2 passed it (it looks for bright flat areas) |
| C5 | Cutouts are the object alone: no painted sky, room or landscape around a prop or character, not even as a soft-edged "sticker" | auto (at painting: transparent border + subject finder covers ≥22% of the cutout; one strict repaint, then flagged in the QA results) + visual | Ep 003/006: vultures and fireball with scenery; ep 006 repaint: a comet *sticker* with a boy; ep 008: curator with his whole museum room; ep 010: kangaroo cutout carried a painted sunrise and snow patch, auto C5 passed it |
| C6 | Sky-only shots: the sky painting doesn't fade into an empty band at the bottom | auto (V2) + visual | Ep 006: "night skies glowed" |
| C7 | Every Hex shot shows Hex | auto (renderer stands him on the ground when a scene has no seat) + visual | Ep 006: Hex silently missing on a rough log |
| C8 | Hex appears in the story's own settings, never a stock scene from another episode | auto (`check_episode.py`) + visual | Eps 006, 008, 009: Hex on episode 001's lighthouse pier in Siberia, Greece and Death Valley |
| C9 | Nothing floats: walls, logs, stages, tables and boards under props rest on the ground or run off the frame edge; no slab with the street or ground visible beneath it | auto (at painting: a solid near frame, such as a wall, log, ledge or desk, must cover the bottom 5% of its picture; one repaint, then flagged) + visual | Ep 005: stone wall, band stage and bread board hovering over the street |
| C10 | Hex is drawn whole and in front of the scene: never just a head and hat above the horizon with his body hidden behind the ground | auto (seats come only from near frames, never the ground's top edge; a standing Hex takes the ground's depth and layer) + visual | Ep 006: Hex a floating head over the taiga in all three Hex shots; ep 009 again on Racetrack Playa |
| C11 | Close-up props (a print, a mark, a detail) read as the thing itself: never a big glowing disc or patch of ground floating over a wide scene. Show close-up details in an insert shot, or use what the scene painting already shows | visual (machine check wanted: flag a prop whose cutout is mostly one flat colour filling a round blob) | Ep 010: hoofprint close-up came out as a huge glowing snow disc over the rooftops in the hook, the last shot and the thumbnail; C5 passed it |
| S4 | Voice length within the limit before rendering | auto (`produce.voice`: over 50 s stops before the render) | Eps 005, 006, 008: 82.2-83.1 s found only after an hour of rendering |
| T1 | Captions readable, never over Hex's face, keywords in gold | visual | Format rule |
| T2 | Captions lift above Hex in every Hex shot, including scenes with no seat where he stands on the ground | auto (`plan_edit` lifts captions over a standing Hex too) + visual | Ep 007: "Theories?", "Wait", "Hex out" over Hex's eyes in the seatless study; ep 008 again in the seatless museum |
| T3 | Thumbnail: a 1080x1920 image whose title sits in the centre square (y 420-1500), which no platform crops; Hex and the subject inside the 3:4 profile-grid band (y 240-1680) | auto (`thumbnail.check`) + visual | Owner, 2026-12-19: one thumbnail for YouTube, TikTok and Instagram |
| T4 | Thumbnail picture: the subject is clearly visible (not hidden behind Hex or the title), and the text teases without giving the answer | visual | Owner, 2026-12-19 |
| U1 | The YouTube thumbnail is set after YouTube has processed the upload, not seconds after it (it is silently ignored then) | auto (control room waits 4 minutes, and catches up when the page next opens) | Ep 006, 2026-12-19: set twice right after upload, reported as done, not shown |
| A1 | Sound present at a normal level, Hex's voice clear | auto | Format rule |
| A2 | Music and effects present (`audio/sound.wav` made by `sound.py`) and well under the voice: Hex is always easy to understand | visual (listen to the review copy) | Owner, 2026-12-20 |
| V1 | No black flashes or blank frames | auto | Safety net |
| F1 | 1080x1920, under 95 MB | auto | Upload limits |

## Adding an item

When the owner sends a video back, or the QA reviewer finds something new:
1. Add a row: a new ID, what to check in one line, where it's caught, and which episode it came from.
2. If a machine can catch it, add the check to `check_episode.py` (before production) or `qa_video.py`
   (on the video), and test it on the episode that had the problem and on one that didn't.
3. Fix the episode that had it.
