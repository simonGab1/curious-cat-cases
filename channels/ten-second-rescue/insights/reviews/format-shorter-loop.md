# Review: shorter ending + seamless loop (growth analyst, 2026-12-23)

Owner's question: "Could we make the video shorter? Should we try to have a perfect loop if it's not already in the flow?"

## Verdict: YES to both, as an experiment from ep010 on. Leave ep009 (crochet Santa, Dec 25) as it is.

**Shorter.** Today every video runs 17.3-18.5 s, and 7.3-8.3 s of that comes after the reveal at 10.15 s. In ep009 the
reveal line alone is 4.0 s, the win line 2.4 s, and there's 0.75 s of tail. The puzzle is solved at 10.15 s, so
everything after that has to earn its place. The only retention curve we have (test001) shows the biggest drop in the
last quarter: the reveal explanation and the win line (watch ratio 1.68 -> 1.34). Cutting there is the cheapest gain
we can get. My earlier "18-20 s" goal was set when test001 was 25.6 s. We've reached it, and the ending is still the
weak part, so I'm going further.

**Perfect loop.** It isn't really in the flow yet. What we have is a 0.35 s picture crossfade, and three things give
the restart away:
1. **Audio jumps.** The mix fades to silence over the last 0.25 s. Frame 0 then starts the hook and the snow/wind bed
   at full volume. The ear hears "end, new video".
2. **Pose and layout jump.** The last frame is the happy pose, the reveal room, dimmed panels, no ring, and the FOLLOW
   text. Frame 0 is the danger pose, the danger room, bright panels and the ring at 10. A 0.35 s blend of two
   different pictures reads as a ghosted cut.
3. **Zoom jump.** The scene zooms 1.00 -> 1.03 over the whole video (`zoom = 1 + 0.03 * smooth(t / END)`), so the
   restart snaps back 3%.

Average view % over 100% is the clearest loop signal we have (test001: 179%, and it rewatched the most). Shorts
replay on their own. If the replay is seamless, people take in a second pass before deciding to swipe, and the
start of the video is our strongest part (hook, danger, panels and timer from frame one). This is not a trick on the
viewer. The video is the same puzzle again, with nothing hidden or false.

**Data caveat.** `insights/latest.json` still holds only test001's numbers (Dec 19). I don't have average view % or
the stayed proxy for the batch, apart from the snowman's 53% stayed proxy. The latest Studio views (Santa 1,301,
snowman 1,254, space cat 770, puppy 187, bunny 19) tell us *what* does well (seasonal, everyday answers), not *how
long* people watch. So confidence is **low**. That's why this is an experiment and not a rule.

## The format I want (ep010 onwards)

**Target length: 13.0-14.0 s** (10 s countdown + reveal ≈ 2.3 s + loop return ≈ 0.4 s). That's a deliberate test
below the playbook's 15-25 s band. If it wins, I'll update the playbook.

| Line | Status | Notes |
|---|---|---|
| hook | stays | Under 1.7 s, on screen from frame 0, exactly as now. |
| items | stays | As now. |
| tease | stays | Only when it fits (the renderer already drops it if not). |
| count | stays | "Three... two... one!" must end as the ring empties. |
| reveal | **shorter** | One sentence, **at most 7-8 words, at most 2.5 s spoken**. |
| win ("Did you get it? Comment your number!") | **goes** | Not recorded. The prompt moves to on-screen text (below). |

**Reveal template:** `"Number <N>! <Item> <does the one thing that saves them>!"`
- The verb is the tease's goal word, so the reveal plainly answers the question asked.
- No "because...", no second clause. The full "why" stays in the pinned comment and in replies. It's what people
  argue about, so leaving it out of the video helps comments.
- It ends on a strong stressed word with a falling, finished tone. It must not trail off.
- Examples: ep009 would be "Number one! Sand gives his boots grip!" (~2.2 s, vs 4.0 s now). Snowman style: "Number
  two! The coat keeps the cold in!". Fire style: "Number three! The blanket smothers the flames!"
- Write it so the hook can follow it straight away, out loud. "...grip!" -> "Santa's sliding off the roof!" works,
  and the "again?!" effect is part of the joke. Don't force a sentence bridge ("...and that's why / [hook]"). It
  sounds gimmicky and breaks on the first watch.

**On-screen text (no voice):**
- `COMMENT YOUR NUMBER 👇`: small (about 44 px, same style as the FOLLOW line), bottom centre, from about C0+3 s until
  the reveal. Asking *before* the answer makes people commit to a guess, and that's what drives our comments. It must
  not cover the panel numbers. It sits under the panels, where FOLLOW sits now.
- `FOLLOW FOR TOMORROW'S RESCUE`: from the reveal (REVEAL + 0.3 s) until END − 0.45 s, same place, replacing the
  comment prompt.
- Both are gone by END − 0.45 s, because frame 0 has neither.

**Timing (renderer):** with no `win` line, `END = T['reveal'] + dur['reveal'] + 0.35`. For ep009's numbers with the
short reveal: 10.5 + 2.2 + 0.35 ≈ 13.1 s.

**Loop, picture (last ~0.45 s, END − 0.45 -> END):** move every layer back to its frame-0 state, rather than
blending the whole frame.
- Panels: un-dim and un-grey (dim goes from 1 back to 0), the right panel loses its glow, the numbers come back to
  full.
- Ring: fades back in, full, showing "10", not pulsing.
- Room: from the reveal/saved room back to the danger room (fire comes back, red tint off).
- Hero: at about END − 0.3 s, swap the happy pose back to the danger pose with a quick squash/slip (a 2-3 frame
  wobble), so it looks like motion rather than a cross-dissolve. Comedy reading: "...and he's slipping again".
- Zoom: change the slow push so it's back at 1.00 at END (for example a hold, or a push that eases back in the last
  0.5 s). No 3% snap.
- Caption: none in the last 0.3 s, so the hook caption is the first text you see on the restart (as now).
- Keep a 0.15 s whole-frame blend to the real frame 0 at the very end, only to hide what's left (snow/flame particle
  positions, tremble phase).

**Loop, audio:**
- No fade to silence at the end. The last 0.4 s brings the danger bed (snow/wind/fire) back in, up to the level it has
  at t = 0, so the restart is continuous.
- The last reveal word ends at least 0.3 s before END. With the hook starting at 0.1 s in the file, the gap between
  the last word and "Santa's..." is ~0.4-0.5 s: a natural pause between sentences, not dead air.
- No reveal or win sound in the last 0.4 s. A tick at END is fine, and even helps, because the countdown restarts
  with a tick at C0.
- Check it by playing the MP4 on loop (`ffplay -loop 0`) twice. If you can hear where it restarts, it fails.

**QA additions (machine-checkable):** duration 12.5-14.5 s. Last-frame vs frame-0 mean pixel difference under a small
threshold (it's large now). Audio RMS of the last 0.1 s within ~3 dB of the first 0.1 s. No `win` line in the plan
for loop-format episodes. Reveal clip ≤ 2.6 s.

## ep009 (crochet Santa, Dec 25): leave as is

- It's already voiced and rendered (17.8 s), and it posts in about 36 h. A shorter reveal means a new voice line, a
  renderer change, a new render and a new QA pass, all on the most valuable posting day of the season. If any of
  that slips, we lose Christmas Day.
- Christmas Day traffic is an outlier anyway (see the ep009 review), so a format change there would teach us nothing
  clean.
- It's also useful as the last old-format video: the vinyl Santa (ep006) and the crochet Santa (ep009) remain
  directly comparable.
- Same for ep007 gingerbread (Dec 26) and ep008 elf (Dec 27): they're rendered, so post them as they are. They're the
  baseline.

## How to measure it (experiment "short-loop")

- **Change (one thing, the ending):** short reveal, no win line, on-screen comment prompt, seamless loop. Hook, layout
  and countdown stay the same.
- **Videos:** at least 3 short-loop videos vs at least 3 old-format videos on non-holiday days. Best is to alternate
  new and old from ep010 (new, old, new, old, new, old) so the days and topics are spread. Start with episodes posted
  Dec 28 or later. Dec 24-27 are holiday outliers. Each video is read at 3 days old.
- **Decides on:**
  1. **Average view %** (main). A shorter video raises it a little on its own (+15-25 points), so the bar is **at
     least 40 points above the old-format median**, read at the same age.
  2. **Relative retention at 100%** (fairer, since YouTube compares with Shorts of the same length): short-loop must
     be at least as high as old-format.
  3. **Rewatch on the curve:** `audience_watch_ratio` at elapsed ratio ~0.1 should be over 1.0 and higher than
     old-format, because the second pass is counted there.
- **Guardrails** (if one fails, the format doesn't win even if 1-3 improve): stayed proxy no more than 5 points below
  old-format (the start is unchanged, so it shouldn't move). **Comments per 1,000 views** no more than 30% below
  old-format: dropping the spoken "Comment your number" is the biggest risk to our engine. Subscribers per 1,000 views
  not lower (the FOLLOW text is still on screen).
- **Result:** adopt it if 1 and 2 improve and the guardrails hold. If average view % improves but comments drop, try
  a 1-second spoken prompt "Comment your number!" right after the reveal (~14.5 s total) as the next variant.

## Risks

- **Fewer comments.** The spoken call to action may be doing more than the text would. The guardrail covers it, and
  the prompt now comes before the reveal, when people are still guessing.
- **Reveal too short to convince.** Without the "because", some viewers won't get why it works. Within limits that's
  good, because they'll ask and argue in the comments. Keep the pinned comment with the full why, and reply to early
  comments (drafts only, the owner approves).
- **Less watch time per view.** ~13 s at 250% is still more time watched than ~18 s at 170%, but only if the loop
  really holds people. If average view % doesn't climb, we've just made the videos shorter. The experiment checks
  exactly that.
- **Loop looks like a glitch.** If the pose swap is clumsy, the restart reads as a stutter. Do the QA loop listen and
  watch on a phone before approving.
- **Small samples.** We have 9 videos and holiday skew. 3 vs 3 gives a direction, not proof. I'll call it
  low-medium at best.
- **Template sameness.** This changes nothing about variety. Characters, dangers and styles must keep changing (policy
  watch).
