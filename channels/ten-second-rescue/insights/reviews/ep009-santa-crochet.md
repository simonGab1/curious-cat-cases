# Review: ep009-santa-crochet (growth analyst, 2026-12-23)

## Verdict: YES with changes. Post on Dec 25 at 12:00 ET. Gingerbread moves to Dec 26 and the elf to Dec 27.

This is the right bet for Christmas Day. Santa (ep006) had the best start on the channel: 742 views in about 3 hours
(YouTube Studio, 2026-12-22), plus comments on TikTok. A second Santa in a new danger and a new art style works as a
small series ("Santa's having a bad Christmas") without repeating a template. The sand answer is defensible: people
throw sand or grit on icy paths for grip, and it works the moment it lands. It's an everyday item with a real-world
answer, like the coat and the butter. The umbrella is a good trap ("parachute!"), and the candle gives a second
argument ("melt the ice!"). That one is wrong too, because melted ice is wet ice, which is even more slippery, and a
candle takes minutes. The balloon is a clear joke option. The tease "Only one stops him slipping" sets the goal as
*not sliding*, which rules out the umbrella as a parachute. Keep it. Confidence: low. The seasonal and
everyday-answer hypotheses rest on 2-3 videos, and both Santa numbers are holiday-skewed.

Fixed since the ep008 review: `fx: "snow"` now exists in `render.py` (falling flakes drifting sideways, plus the
growing tremble), so frame one has movement. That fits the hook-and-loop experiment, and it suits an icy roof better
than `flop`, since a bounce would look like he's standing firm. Keep `snow`.

Timing: the items line has four short items, built like ep006's "A plunger... butter... a ladder... or a cookie?".
That one fitted with room for the tease (items at 2.06 s, tease 6.29 s, count 8.44 s), and the hook is the same
length as ep006's. So "Three... two... one!" fits inside the 10 s, and so does the tease. My item reorder below keeps
the same words and length. Check the timing file: `count` must be in `T` (the gingerbread episode lost it).

## Changes to apply to plan.json

1. Move the answer from slot 2 to slot 1. Slot 1 has never been the answer, ep006 already used slot 2 for Santa, and
   the next two days use 3 (gingerbread) and 4 (elf). Low confidence; it's a pattern breaker, not a proven win.
   - `answer` -> `1`
   - `item_words` -> `["sand", "umbrella", "balloon", "candle"]`
   - `lines[items].text` -> `"Sand... an umbrella... a balloon... or a candle?"`
   - Swap the item prompts: `art[item1].prompt` becomes the sand prompt (change 5), `art[item2].prompt` the umbrella.
2. `lines[reveal].text` -> `"Number one! Sand gives his boots grip, so he stops sliding."`
   (It uses the tease's goal word, so the reveal plainly answers the question asked.)
3. Keep `lines[hook]`, `lines[tease]`, `lines[count]` and `lines[win]` as written.
4. Items: **paint them as normal, instantly readable objects with only a light yarn texture, not fully crocheted.**
   A crocheted bag of "sand" turns into a woolly sack that could be flour, coffee or a pillow. That's the same failure
   as the elf's wooden items. Add a `style` override to all four items (make_assets uses `a.style` before
   `plan.style`):
   `"style": "Soft, cosy handmade look with a light crochet yarn texture only on the surface, but the object keeps its real shape, colours and materials so it is recognisable at a glance, even at small size. Warm soft light."`
5. `art[item1].prompt` (sand) -> `"A small red metal bucket full of golden beach sand, a little heap of loose sand grains spilling out in front, a small scoop resting on top. The sand is clearly loose grains, not yarn. Single object, centred."`
   (A pail of spilling sand reads as sand. A burlap bag reads as a sack of anything.)
6. `art[item2].prompt` (umbrella) -> `"A classic open red umbrella with a curved handle, seen from the side. Single object, centred."`
7. `art[item3].prompt` (balloon): keep. `art[item4].prompt` (candle) -> `"A lit white candle with a bright flame, standing in a small brass holder. Single object, centred."`
8. `art[puppy].prompt` -> `"A cute crocheted amigurumi Santa Claus with a fluffy yarn beard, red suit and black boots, slipping: boots sliding out in front of him, arms flailing for balance, leaning back, comically alarmed, not crying. Full figure, centred. Generic Santa, no logos or brand marks, no reindeer."`
   (No crying, per the policy watch. Boots are named because the answer is about boot grip.)
9. `art[puppy_happy].prompt` -> `"The same crocheted Santa from the reference image, same face, beard and suit, now standing steady with boots planted, laughing, sprinkling sand from a small red bucket onto the ground at his feet with one hand, thumbs up with the other. Full figure, centred."`
   (Matches the sand item in change 5. The draft's "crocheted bag of sand" doesn't match the panel.)
10. `art[room].prompt` -> `"A snowy rooftop on Christmas night in cute crochet amigurumi style: a sloped roof made of knitted and crocheted yarn tiles with snow on it, a shiny glassy patch of ice across the slope in the lower middle where a character will stand, the roof edge and a drop to the snowy garden visible at one side, a starry yarn sky, warm window light glowing from the house below. No people, no Santa, no reindeer, no animals, no chimney in the centre, no text, no logos."`
    (The ice and the drop have to show in the scene, because the cutout gets no floor. That's how you can see the
    danger at frame one. The renderer adds the falling snow, so it isn't painted in.)
11. `style`: keep the crochet, and add at the end `" Photographed like a real handmade craft piece, shallow depth of field."`
    (Amigurumi is a big adult hobby. A real-craft photo look reads as made by an adult maker, not as a kids' cartoon.)
12. `youtube.title` -> `"Santa Is Sliding Off the Roof… Only 1 Stops Him! 🎅❄️"`
    ("Saves Him" lets the umbrella-as-parachute count as right. The title must set the same goal as the tease.)
13. `youtube.description` -> `"Santa hit an icy patch and has 10 seconds before he slides off the roof. Only ONE of these stops him slipping. Comment your number before the reveal! 👇\n\n#shorts #christmas #santa #crochet #puzzle #brainteaser #tensecondrescue"`
14. `youtube.tags` -> `["christmas", "christmas puzzle", "santa", "puzzle", "brain teaser", "riddle", "choose the right item", "10 second challenge", "ten second rescue", "crochet", "amigurumi"]`
15. `youtube.publish_at`: keep `"2026-12-25T12:00:00-05:00"`.
16. `why` -> `"Sand gives his boots grip on the ice straight away, the same trick people use on icy paths and steps."`
17. `trap` -> `"The umbrella: people picture a parachute, but it can't stop him sliding. Second argument: the candle 'melts the ice', but melting ice makes it wetter and even more slippery, and it takes minutes."`
18. `applied_insights` -> `["seasonal theme (Christmas Day)", "Santa again after ep006's best start (series)", "everyday-item, real-world answer", "tempting wrong answer (umbrella) + second argument (candle)", "frame-one hook with snow fx, ~18 s loop", "answer in slot 1 (pattern breaker, low confidence)", "items readable, light yarn texture only (elf lesson)", "growth review 2026-12-23 (insights/reviews/ep009-santa-crochet.md)"]`
19. Add `"hero": "channels/ten-second-rescue/cast/out/santa-crochet-roof.png"` once the cutout exists, and add the card
    to the idea board (`episode`, `post: 2026-12-25`, `review`) as the channel rules require.

## Posting order (12:00 New York time)

| Date | Episode | Status |
|---|---|---|
| Dec 23 | ep004 goldfish | already scheduled, leave it |
| Dec 24 | ep005 panda | already scheduled, leave it |
| **Dec 25** | **ep009 crochet Santa** | new: Santa is the proven Christmas Day winner, and Santa interest collapses after the 25th |
| Dec 26 | ep007 gingerbread | was Dec 25: change `ep007-gingerbread/plan.json` `youtube.publish_at` -> `"2026-12-26T12:00:00-05:00"` (hot cocoa and gingerbread still fit the holiday week) |
| Dec 27 | ep008 elf | was Dec 26: change `ep008-elf-tongue/plan.json` `youtube.publish_at` -> `"2026-12-27T12:00:00-05:00"` |

This supersedes the posting dates in the ep007 and ep008 reviews. Not recommended: swapping crochet Santa into Dec 24.
Christmas Eve is a big Santa day too, but the panda is already scheduled on YouTube, and this episode isn't painted
yet. Moving it would be the owner's call, and the timeline is tight.

## Risks

- **Not ready in time.** It has to be painted, voiced, rendered, QA'd, uploaded as Private and scheduled before
  Dec 25 12:00 ET. If it slips, post gingerbread on Dec 25 as planned. A late Santa on Dec 26 is worth much less.
- **Two Santas in 3 days.** YouTube is strict about near-identical templated videos. The danger, scene, style and
  answer are all different, so this is fine once. Don't make a third Santa this season.
- **Made for kids.** Santa plus a "cute" craft style looks aimed at children. Set "No, it's not made for kids" on
  upload, and keep "kids", "children" and "nursery" out of all text. The real-craft look (change 11) helps.
- **"Sand is too slow, he's already sliding."** Some will argue it. Good for comments, and the reveal holds: grit is
  what you use for grip on ice. Reply draft for later: "The umbrella would be a cool parachute… but he'd still be
  sliding 😏".
- **Experiment skew.** Christmas Day traffic is not normal traffic. Flag ep009 as a holiday outlier in the
  hook-and-loop experiment, like ep006 and ep007. Useful side reading: Santa vinyl (ep006) vs Santa crochet (ep009)
  is the closest thing yet to a style test with the same character, but the posting days differ, so the confidence
  is low.
