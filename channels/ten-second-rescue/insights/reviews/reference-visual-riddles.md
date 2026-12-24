# Review: the visual-riddle reference video, two ways to adapt it (growth analyst, 2026-12-24)

The owner's reference: "How Many of These 15 Riddles Can You Solve? | Test Your Brain" by s quiz (1.21K subscribers).
It's 10:03 long and got 61K views in 3 weeks (#puzzles #riddles #iqtest). The thumbnail says "WHO IS THE BANK ROBBER?"
and shows 3 numbered suspects, with the clue inside the picture (cash sticking out of one bag). The suggested videos
next to it are the same kind: Bright Side Quizzes (2h15, 271K, 1 month), Sherlock Paws "15 Tricky Visual Riddles"
(10:00, 97K, 6 days), Mind Games "30 Mind-Bending Riddles" (21:57, 563K, 4 months), plus kids' riddle Shorts ("Guess
what I'm describing" 1M, "Find the Odd One Out" 109K).

What this tells us: **numbered picture choices with an answer you can find by looking** work at both lengths, and a
channel this small (1.2K subscribers) can get suggested-feed reach with a 10-minute compilation. Our layout is already
almost exactly this picture, so both ideas fit. The question is when to try them, not whether.

Our numbers (Studio, 2026-12-23): Santa 1,303, snowman 1,254, space cat 770, puppy 187, bunny 19; 10 subscribers.
Retention data for the batch isn't in yet, so confidence on everything below is **low**.

---

## Idea 1: "Spot the clue" rescue Shorts

### Verdict: YES with changes, as its own experiment, **starting after short-loop closes** (posts from about Jan 7).

### Why
- It's the reference's mechanic (find the answer in the picture) inside our own layout, voice and countdown. Same
  format means it builds the same following, and a different puzzle type means a new kind of reason to watch. Both
  help with the policy watch on near-identical templated videos.
- **Looking makes people rewatch.** Someone who missed the clue goes back to find it. That's exactly the
  average-view-% / loop signal we're chasing, and it suits the seamless loop: on the second pass you can find the clue.
- The risk is to our **comment engine**. Our best comments are arguments over a tempting wrong answer ("the coat makes
  him melt faster!"). A clue answer can't be argued with once you've seen it. Expect "I got it in 2 seconds" comments
  rather than debates. That could be fewer comments, or more, because bragging is easy. We have to measure it, not
  assume it.
- The kids' riddle Shorts in the suggestions show this mechanic leans young. We aim at teens and adults and must not
  be classed as made for kids. Keep the humour and dry tone of Emma's lines, and keep out "kids", "for children" and
  "easy for kids" wording.

### How it fits the format (changes)
1. **The clue goes in the four panels, not in the danger scene.** Each panel shows a version of the same object (four
   ladders, four ice patches, four gift boxes), and exactly one has the clue. The top half stays the character in danger.
   That keeps the layout, the panel numbers, the ring and the highlight timing in `render.py` unchanged.
2. **Don't ask Seedream to paint the clue into the item.** It won't reliably put one crack on one ladder and none on the
   others. Instead, following the repo's art rule that changing details are separate elements:
   - Paint **one clean base object** once (one ladder), checked for having no flaws at all.
   - Make the four panels from it, each with a different colour or tint, and a slight change of angle or crop, so they
     aren't four identical copies.
   - Paint **the clue as its own transparent cutout** (a cracked rung, a crack pattern, a tail tip), and composite it
     onto the answer panel in the renderer, at a set position and size.
   This is cheaper (fewer paintings), and it makes the clue checkable by a machine.
3. **One question, one difference.** The tease names what to look for, without saying where: "One of them will snap.
   Look closely!" The answer is the panel that *differs*. Never ask "which is safe?" when three are flawed: that means
   three clues, triple the risk.
4. **The reveal shows the clue.** At the reveal, a 1.6x magnifier circle (or a crop push) on the clue in the answer
   panel, for about 0.8 s, then the loop return. Reveal line, short-loop template: `"Number <N>! <The clue>!"`, for
   example "Number three! The rung is cracked!" No "because". The clue *is* the because.
5. **Keep the hook the same.** Danger, panels and ring on screen at frame 0. The hook line states the danger as now
   ("The elf is climbing a broken ladder!").
6. **Title formula:** a visual challenge plus stakes, no IQ claims ("only geniuses", "high IQ" are unprovable, so
   they're misleading under our rules). Example: "Spot the Broken Ladder Before He Climbs! 🎄🔍". The pinned comment
   asks "What number, and how fast did you spot it?" The "how fast" part brings back the bragging/arguing we'd
   otherwise lose.
7. **Keep it difficult but fair.** It should take a few seconds, not one glance. Calibrate the clue size (QA below).
   Too obvious kills the 10 s countdown. Too hidden feels like a cheat and makes people swipe away.

### Example puzzles (Christmas)
1. **The elf's ladder.** An elf at the top of a giant Christmas tree, putting the star on, stretching for it. The panels
   show four wooden step-ladders (red, green, blue, gold). Clue: one rung split across with a hairline crack and a
   splinter. Question: "Which ladder will snap?" Reveal: "Number two! Its rung is cracked!"
2. **The kitten in the presents.** A kitten has crawled into one of four wrapped gifts, about to be loaded onto Santa's
   sleigh. Panels: four gift boxes in different papers and bows. Clue: the tiny tip of a striped tail poking out under
   one lid. Question: "Which present is she hiding in?" Reveal: "Number four! There's her tail!" This one has a
   positive clue, so it isn't a "broken thing" puzzle, and it varies the type. The kitten is playful, not in distress.
3. **The frozen pond.** A penguin in a scarf has to skate across the pond to the Christmas market. Panels: four paths of
   ice, the same pond seen from above, different lanes marked by lanterns. Clue: one lane has a white crack spreading
   from a dark spot. Question: "Which ice will crack?" Reveal: "Number one! See the crack?" The penguin isn't a puppy
   (policy watch), and nothing falls in: the loop return resets him.

Example 3 (ice) and example 1 (ladder) also work as plain winter themes in January, if the owner moves past Christmas.

### Production risks and QA checks (add to the TSR QA list for spot-the-clue episodes)
- **The clue exists, and only once (machine):** the answer panel differs from its own base render inside the clue
  box. The three other panels have no clue layer in the plan. The base object passes a human "no flaws" check before
  the panels are built.
- **Clue size (machine):** clue box between about 2% and 8% of the panel's area, with its shortest side at least
  28 px in the 1080x1920 output. Smaller can't be seen on a phone. Bigger can be seen in one glance.
- **Not covered (machine):** the clue box doesn't overlap the panel number badge, the countdown ring, any caption,
  the COMMENT/FOLLOW text, or the highlight glow before the reveal.
- **Clue survives encoding:** check on a frame taken from the encoded MP4 (after grain, vignette and compression), not
  the PNG.
- **Blind test (human):** the QA reviewer looks at frame 0 at phone size (about 360 px wide) *before* reading the
  plan. They must find the answer within 10 s, and it must not stand out in under about 1 s. If it fails either way,
  resize the clue.
- **No second answer:** nothing else in the four panels can be read as the clue (knots in wood, shadows on the ice,
  paper folds). Seedream adds textures, so the reviewer checks every panel.
- **Reveal matches:** the magnifier is centred on the clue, and the reveal line names what's in it.
- **Loop:** the magnifier is gone, and the panels are back to their frame-0 state, by END - 0.45 s (short-loop rules).

### How to measure it (experiment "spot-the-clue")
- **Change (one thing, the puzzle type):** clue in the picture instead of "what does the item do". Everything else is
  the format that wins short-loop (or the old one if short-loop loses).
- **Videos:** 3 spot-the-clue vs 3 regular, alternating (clue, regular, clue, regular, clue, regular), non-holiday
  days, each read at 3 days old.
- **Decides on:**
  1. **Average view %** (main): at least 15 points above the regular median at the same length and age (the looking
     is meant to cause rewatches).
  2. **Comments per 1,000 views:** must not fall more than 30% below regular (our engine). If it rises, that's a
     strong win.
  3. **Stayed proxy:** no more than 5 points below regular (frame 0 should look equally gripping).
  4. Rewatch on the curve: `audience_watch_ratio` at ~0.1 elapsed above regular.
- **Result:** if 1 improves and 2 and 3 hold, **mix it into the rotation at about 1 in 3**, not every day. Don't let it
  replace the "which item saves them" puzzle: variety is what protects us from the template rule, and the argument
  puzzles are our proven comment-getters.

### Own experiment, not mixed in yet
Run it **as its own experiment** first. If clue videos slip into the regular rotation during short-loop, a jump in
average view % can't be told apart: was it the loop or the clue? After both experiments close, mix it in.

### When to start
- **Not before short-loop is read.** Short-loop starts with ep010 on Dec 28 or later. With alternating 3 new + 3 old
  it runs to about Jan 3, and the last video is read at 3 days (about Jan 6). Spot-the-clue posts from about Jan 7.
- **Not on Dec 26 (the empty slot).** It's a holiday outlier day, the clue renderer step doesn't exist yet, and
  painting plus QA for a new mechanic in two days is the kind of rush that ships a bad clue. Fill Dec 26 with a
  regular-format episode if there's one ready, or leave it empty.
- **What can start now** (doesn't touch any posted video): the producer builds the clue-overlay step in `render.py`
  and the QA checks, and test-paints example 1 (one base ladder + one crack cutout, about 2-4 images, well under
  $0.10, so the owner's OK on spend as usual). It shows the art is achievable before any episode is planned. The
  test must not go into the posting schedule.
- Theme in January: Christmas themes now, but by Jan 7 the season is over. Ask the owner whether January runs winter
  or New Year themes. Examples 1 and 3 can be repainted without the Christmas props.

---

## Idea 2: a ~10-minute long-form compilation of ~15 rescues

### Verdict: LATER. Prepare the format now, post the first one after both Shorts experiments close (mid-to-late
January at the earliest), once we have about 15 good episodes. Save a Christmas compilation for early December 2027.

### Why later
- **Not enough material.** We have 9 episodes (10 with test001), and two of them (puppy 187, bunny 19) shouldn't be
  rerun. 15 decent puzzles need about 6 more episodes.
- **The Christmas window is closing.** A Christmas compilation on Dec 30 is a Christmas video nobody is searching for.
  Christmas compilations are seasonal evergreen: posted around Dec 1, 2027 with a year of Christmas Shorts in it, it's
  the right video at the right time.
- **It would confound the Shorts experiments.** Long-form brings browse/suggested traffic and subscribers onto the
  channel, which moves the subscriber and comment guardrails in short-loop and spot-the-clue.
- **At 10 subscribers, is the channel ready?** Subscribers aren't the problem. The reference had 1.2K and still got 61K
  views from suggested. Long-form puzzle videos live in the suggested feed, next to other puzzle compilations, so they
  don't need a subscriber base. What we lack is material and a tested long-form format. The first one is a test with
  real upside, not a sure thing. Also the root rules list long-form as "not approved, ideas for later", so starting
  it is an **owner decision** (an `owner` item), not ours.

### Format I'd want
- **16:9, native, not vertical-in-frame.** A vertical video in black bars looks like a re-upload in the suggested feed,
  and the 16:9 thumbnail is everything there. Our layered art makes the re-cut cheap: **left half = the danger scene**
  (960x1080, almost the same shape as the top half of the 9:16 frame, 1080x~960, so the existing scenes and cutouts
  fit with little crop), **right half = the 2x2 numbered panels**, ring centred on the seam. Re-render from the
  painted layers, don't crop the MP4s.
- **Length: 9:30-11:00**, about 15 puzzles × ~40 s. Each puzzle gets more time than in the Short: hook, items, a 10 s
  ring with "pause now if you need longer" said only in the first puzzle, then the **full reveal with the why** (the
  part the Shorts cut is useful here, so the old long reveal lines can be reused), and a short running score ("That's
  5, how many did you get?").
- **Structure:** start with the strongest puzzle (Santa roof or snowman) in the first 10 seconds, no intro. Put the
  hardest one last ("only a few get number 15"), with a score tally at the end: "Comment your score out of 15".
  A score is a great comment prompt for long-form.
- **Chapters:** one per puzzle, `0:00 Santa on the icy roof`, `0:41 The melting snowman`, ... It helps search and
  lets people jump.
- **Mix of types:** if spot-the-clue has run by then, mix both kinds. That's what the reference channels do.
- **Title:** count + challenge + theme, no IQ claim. "15 Rescue Puzzles: Can You Save Them All in 10 Seconds?" or
  for a winter set "Can You Save All 15? Winter Rescue Puzzles ❄️".
- **Thumbnail (like the reference):** one scene, 3-4 big numbered choices and a large question ("WHICH ONE SAVES
  HIM?"), with the danger and choices readable at small size. Don't show the answer.
- **Shorts link:** each Short gets a "related video" link to the compilation once it exists, and the compilation's
  description links to the channel. Don't cut the daily Short to make room: it's an extra post (for example a Saturday
  at 15:00 ET), not a replacement.

### Production risks and QA
- **Render length.** 10 minutes at 1080p is roughly 35-40x one Short. Renders must be chunked and resumable (repo
  rule), and the root rules mention needing a public repo or split renders for long-form Actions minutes. Render one
  puzzle per job, then join.
- **Voice credits.** Mostly reused lines, but new linking lines (score, intro to the hardest, outro) cost credits. About
  1-2k characters, fine inside Starter, but check the month's balance first.
- **Reused content.** A compilation of our own Shorts is fine on YouTube, but "re-uploads with little change" is a
  monetisation flag later. The re-layout, the full reveals and the score structure are the added value. Keep them.
- **QA:** no layer edges in the 16:9 crop (`safeCrop`-style check), every panel and number readable at 16:9, chapters
  match the real timestamps, total length within 9:30-11:00, audio level steady across puzzles (loudness check per
  chapter), no reveal sound overlapping the next hook.

### How to measure it
It's one video (n = 1), so judge it against fixed bars, not against our Shorts:
- **At 14 days:** at least 1,000 views, average view duration at least 3:00 (about 30%), suggested + browse at least
  half the traffic (that's the feed it's built for), and impressions click-through at least 4% (from Studio if Windsor
  doesn't have it).
- **Subscribers per 1,000 views** above the Shorts median (long-form viewers follow more).
- **Side effect:** Shorts views in the 7 days after vs the 7 days before. Only read it as a hint.
- If it passes, a second one a month later (and that's when "one long-form a week" becomes an owner question). If it
  fails on click-through, change the title and thumbnail. If it fails on duration, cut the time per puzzle.

---

## Summary for the schedule

| When | What |
|---|---|
| Dec 24-27 | As scheduled (elf, crochet Santa, panda). Dec 26: regular format or empty, **no clue pilot**. |
| Dec 28 - ~Jan 6 | Short-loop experiment as planned (goldfish Dec 28 stays old format). Meanwhile: build the clue overlay + QA checks, test-paint example 1 (not posted). |
| ~Jan 7 - ~Jan 13 | Spot-the-clue experiment, 3 clue vs 3 regular, alternating, in the winning ending format. |
| After ~Jan 16, ~15+ good episodes | Owner decides on the first long-form test (16:9, ~10 min, chapters), posted as an extra, not instead of a Short. |
| Early Dec 2027 | Christmas compilation. |

Ideas in this review are **not added to the idea board**, at the owner's request.
