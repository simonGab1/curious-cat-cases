# Curious Cat Cases: project rules

Read this before writing scripts, ordering art, building shots or changing the renderer.

## Art direction (decided by the channel owner, 2026-12-12)

**Paint element by element, never one finished picture per scene.** Every scene is a stack of
separately painted layers, composed in the renderer:

1. **Sky**: full-frame 9:16 backdrop, sky only (clouds, stars, haze). No land, no objects.
2. **Far**: distant land, skyline or island, transparent background.
3. **Ground / mid**: the floor of the scene (sea, street, room floor and back walls), transparent.
4. **Near**: foreground framing (railing, desk edge, doorway, window frame), transparent.
5. **Objects, props, cast**: each its own transparent cutout.

Rules that follow from it:
- **Anything that moves or acts is never painted into a background.** Ships, vehicles, doors that
  open, falling objects, light beams, characters, animals: always separate cutouts, so they can be
  animated. A background with a frozen copy of something that should move looks wrong.
- Water, fog, rain, stars, lamp glow and light beams are animated by the renderer (shaders and
  overlay layers) on top of plain painted layers.
- **Reuse first.** Before ordering new art, look in `bank/index.json` for a matching sky, ground,
  near frame, prop or cast member. One night sky or one harbour can serve many episodes.
- Every bank element is tagged with: kind (sky / far / ground / near / prop / cast), time of day,
  light direction (e.g. "warm key from upper right, cool fill"), horizon height (% from top) and
  camera height ("eye level", "low", "high"). Only combine layers whose tags agree, so perspective
  and light match.
- To keep separately painted layers consistent, pass the scene's sky (or an approved element of the
  same scene) to Seedream as a reference image, and state the horizon height and light direction in
  every prompt of that scene.
- Whole-picture paintings split by depth (`renderer/split_auto.py`) are the fallback, not the default.

## Look
- Painted storybook 2.5D: gouache texture, soft brush strokes, warm gold accents on cool teal and
  indigo. Style template: `renderer/style_prompt.md`.
- Painter: Seedream 5.5 on BytePlus ModelArk, about $0.02 per image at 1.5K.
- Smooth eased camera moves, motion blur (2 sub-frames), bloom, light grain and vignette.
- Hex: painted cat in a blue wizard hat (no moon on the hat), rigged in `renderer/assets/hexp`
  (blink, wide eyes, two mouth shapes, hat-tip sway). Smug, dark-humor cozy detective.

## Format
- **35-45 s** (owner, 2026-12-20, from the analyst's review: retention falls off on 64-80 s videos), about
  75-88 words (Hex speaks about 1.9 words a second; ep 010 ran 51-52 s at 99-113 words), hard cuts every 2-4 s, big centered captions (Archivo Black, gold keywords). Captions must not
  cover Hex's face.
- **Stop the scroll in the first 2 seconds** (owner, 2026-12-20):
  - The first shot is the strangest, most striking picture of the story, close and bright (the thumbnail's shot
    is a good choice), never a calm wide establishing shot.
  - The thumbnail's hook text is on screen from frame 1 for about 2.5 s (`finish.py` draws it from
    `thumbnail.text`).
  - The first spoken line is at most 8 words and opens a question (the strangest fact), no dates or names first.
  - Hex appears in the first 3 seconds: shot 1 or 2 shows him reacting (`"mood": "wide"`) in one of the story's
    own settings, then the story takes over.
- **Built to loop, no sign-off** (owner, 2026-12-20): "Case closed. Hex out." is retired. The script ends on its
  twist or answer line, worded so it flows back into the first line when the video replays. The video ends right
  after the last word (no fade, no silence tail).
- **Sound** (owner, 2026-12-20): every episode gets a music bed and sound effects made in code by
  `renderer/sound.py` (no licences, no cost): a minor-key pad, drone, soft heartbeat and music-box motif (key and
  motif seeded from the episode id), ducked under Hex's voice, dropping out on "Wait." and never fading (loop).
  Effects: impact on the hook card, a pop when Hex appears (no sound on cuts), a tape-stop into "Wait.", a
  riser into the last line, and word cues (clock, bell, storm, explosion, sea, wind). If it fails, the episode
  still gets the old ambience.
- **Comment question** for unsolved cases: one short either/or question just before the last line
  ("Hoax, or a real lost language?"), part of the story, never "like and subscribe".
- **Picture follows the words.** Each shot shows what the narration says during it (say "the keeper
  wrote in his log" -> keeper with logbook on screen; "two a.m." -> clock reading two). Plan shots
  phrase by phrase from the script, not from a fixed list of scenes.
- **Cut slightly before the word**: start each shot about 0.15 s (4-5 frames) before its cue word, the
  way editors do. Cutting exactly on the word reads as late.
- Changing details (clock hands, a door, a light switching on) are separate elements so they can show
  the right state for each line.
- **Camera: calm by default.** Most shots are a slow push, pull or hold. Close-ups (`zoom`) only when the
  line names something on screen (a cast member or prop in that shot): at most 3 per episode, at most 1.35x.
  `pipeline/produce.py` (normalize) enforces this and drops any other zoom. Use pans, rises and fast pushes
  sparingly, for a reason in the words.
- **No visible layer edges.** The renderer crops each shot just enough that no painted layer's border comes
  into view during its move (`safeCrop` in `renderer/episode.js`), and element depth is taken from well
  inside each element (`compose_scene.py`) so outlines don't stretch. Near frames (railings, desks) should
  still be painted edge to edge.
- **Thumbnail** (owner, 2026-12-19): every episode gets one 1080x1920 (9:16) image used on YouTube Shorts, TikTok
  and Instagram Reels, built from the episode's own layers by `pipeline/thumbnail.py`: a 2-5 word hook in Archivo
  Black with one gold word, inside the centre square (y 420-1500, survives every crop), the subject and Hex inside
  the 3:4 profile-grid band (y 240-1680). The control room sets it on YouTube after uploading.
- The channel description names Hex as the channel's detective.
- **Real stories only** (decided by the channel owner, 2026-12-13), in English. Every episode is a true,
  documented mystery or strange event: researched first, with at least two reliable sources (news archives,
  official reports, books, museum or government pages), listed in `episode.json` under `sources`.
  - Every fact on screen and in the narration must come from those sources: names, dates, places, numbers.
    No invented dialogue presented as a real quote; reconstructions are worded as such ("he would have heard...").
  - Unsolved cases: Hex gives the leading explanation as a theory ("the best guess is..."), never as fact,
    and says when it is still unsolved. Don't present fringe claims (ghosts, curses) as true.
  - People: prefer historical cases. Don't accuse living private people, don't show real victims' likenesses
    (cast are painted, generic characters), and keep violent or tragic cases respectful: no gore, no jokes at
    victims' expense. Hex's dark humour is aimed at the mystery, not the people in it.
  - Write in our own words; facts aren't owned, but other channels' scripts and articles' wording are.
  - Description: one-line summary, then "Sources:" with the sources, then the hashtags.
  - Episodes 001 and 002 were written as fiction before this rule; the owner chose to post them as they are, without a fiction label.

## Quality gate
- **Nothing reaches the owner's review without passing `pipeline/QA_CHECKLIST.md`.** Production runs the
  automatic checks (`pipeline/qa_video.py`) and leaves the episode at `state: "qa"`; the QA reviewer
  (`pipeline/QA_REVIEWER.md`) looks at the per-shot contact sheet and passes it (`ready`) or sends it back.
- **Every mistake that needs a fix becomes a checklist item** the day it's found (owner's rule,
  2026-12-14), with a machine check wherever one can be written and tested.

## Ideas for later (not approved, owner 2026-12-15)
- **Shorts only for now.** The owner wants to see how the daily Short performs first.
- Later, if the numbers support it: one ~10-minute long-form video a week (a deep-dive on one case, or a themed
  set), plus "best of" compilations of past Shorts. Needs a public repo or split renders, a long-form script
  format and probably ElevenLabs Creator. The analyst may recommend it as an `owner` item when the data backs it.

## Learning from the numbers
- A daily analyst (`pipeline/ANALYST.md`) reads YouTube performance and writes `insights/latest.json`:
  recommendations for the script writer (`writer`), for the shot planner / video editor (`editor`), and
  for the owner (`owner`, anything that would change a rule here).
- **Before writing an episode**, read `insights/latest.json`. Follow `writer` and `editor` advice of
  medium or high confidence, as long as it fits these rules; low-confidence advice is worth trying on
  some episodes, not all, so its effect can be seen. Never treat `owner` items as approved.
- Note in `episode.json` under `applied_insights` which recommendations the episode follows, so the
  analyst can tell later whether they helped.

## Budget and running
- Total under about $15/month at one a day: Seedream ~$4, ElevenLabs Starter $6 (30k credits, about 25-30
  episodes), GitHub Actions / R2 free tiers. Two a day needs ElevenLabs Creator ($22).
- **One episode a day for now** (owner, 2026-12-14), posted at 12:00 ET. Going to two a day (12:00 and 19:00 ET)
  comes later, once the videos are optimized from the analyst's findings.
- Keys live only in GitHub Actions secrets: ARK_API_KEY, ELEVENLABS_API_KEY, R2_ACCESS_KEY_ID,
  R2_SECRET_ACCESS_KEY. Never commit or print them.
- Renders must be resumable (chunked), since the environment can stop mid-job.
- **Episodes are made in parallel**, one GitHub job each, up to 3 at once (owner, 2026-12-15). Anything a job
  writes to a shared place (main, the bank index, the pipeline-status branch) must merge with other jobs' writes,
  never overwrite them (`run_pending.commit`, `live_status.report`).
