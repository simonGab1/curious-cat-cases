# Review: ep006-santa (growth analyst, 2026-12-19)

## Verdict: YES, make it, with the changes below

A Santa puzzle on Dec 25 is worth it. Christmas Day is one of the biggest days of the year for phone viewing,
people search and swipe Christmas content all day, and our Shorts get their first feed test in the first 24-72 h,
which on Dec 25 falls inside the holiday window. Santa is a public-domain figure (no Rudolph or other owned
characters). The butter answer works: you can defend it (grease him so he slides down) but it doesn't come to mind
at once, and the plunger is a strong wrong answer people will argue for ("pull him out!"). Data behind this: one
published video only (test001); confidence low, the decision rests on the playbook and the calendar.

## Changes to apply to plan.json

1. `lines[hook].text` -> `"Santa's stuck in the chimney!"`
   (Shorter, under ~1.2 s. "Save Santa!" adds time and sounds aimed at children.)
2. `lines[items].text` -> `"A plunger... butter... a ladder... or a cookie?"`
3. `lines[tease].text` -> `"Only one gets him down."`
   (Key fix: it sets the goal as *down*, not *out*. "Saves Christmas" lets the plunger and the ladder count as
   correct, so the answer couldn't be defended.)
4. `lines[reveal].text` -> `"Number two! Butter makes him slippery, so he slides right down."`
5. `lines[win].text`: keep `"Did you get it? Comment your number!"`.
6. `fx` -> `"flop"` (the struggle bounce). `"none"` means no movement at frame one, which breaks the hook experiment.
7. `art[room].prompt` -> `"A snowy rooftop on a winter night: snow-covered roof tiles, a clear empty patch of roof in the lower middle where a chimney and character will stand, snow falling, a starry sky, warm window light glowing from the house below, an empty wooden sleigh parked at the roof edge. No people, no Santa, no reindeer, no animals, no chimney in the centre, no text, no logos."`
   (The draft painted Santa's arm and boot and the chimney into the background, while the cutout also shows Santa in
   a chimney: two Santas. Anything that acts must be a cutout. No reindeer at all, so nothing looks like Rudolph.)
8. `art[puppy].prompt`: add at the end `" Generic Santa, no logos or brand marks, no reindeer."`
9. `youtube.title` -> `"Santa Is Stuck in the Chimney… Only 1 Gets Him Down! 🎅🎄"`
   (Matches the tease. Never promise something the video doesn't show.)
10. `youtube.description` -> `"Santa is stuck halfway down the chimney with 10 seconds left. Only ONE of these gets him down. Comment your number before the reveal! 👇\n\n#shorts #christmas #santa #puzzle #brainteaser #tensecondrescue"`
    (Drops "It's Christmas Eve", which reads oddly on Dec 25, and adds #santa.)
11. `youtube.tags` -> `["christmas", "christmas puzzle", "santa", "puzzle", "brain teaser", "riddle", "choose the right item", "10 second challenge", "ten second rescue"]`
12. `style`: keep the designer vinyl toy. It's a new style in the rotation, and collectible-toy art reads as made for
    adults more than storybook art would.
13. `applied_insights` -> `["editor: panels and timer from frame one, hook under 1.5 s", "editor: 18-20 s loop ending", "ideas: tempting wrong answer (plunger)"]`
14. Add `"hero": "channels/ten-second-rescue/cast/out/santa-chimney.png"` once the cutout exists, as the other plans have.

## Risks

- **Made for kids.** Santa, cookies and toy art look aimed at children. Mitigations: the owner sets "No, it's not
  made for kids" on upload; nothing in the title, description, tags or voice addresses children (no "kids",
  "children", "nursery"); the tone stays a logic puzzle. If YouTube flags the channel after this post, stop
  holiday or toy-style content and tell the owner.
- **Short shelf life.** Santa interest falls sharply after Dec 25, so expect a spike, then a fast decay. Optional
  (owner's call, low confidence): swapping this video to Dec 24 and the panda to Dec 25 would catch the Christmas Eve
  Santa peak. Not required.
- **The experiment.** Holiday traffic can skew the numbers. In the hook-and-loop experiment, flag ep006 as a holiday
  outlier and don't let it alone decide the result.
- **Line timing.** Check in the timing file that the count starts by about C0 + 7 s, so "Three... two... one!" ends
  before the 10 s are up.
