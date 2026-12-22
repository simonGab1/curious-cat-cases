# Review: ep007-gingerbread (growth analyst, 2026-12-22)

## Verdict: GO WITH CHANGES. Post first, on Dec 25 at 12:00 ET.

This one follows what is working. It has a Christmas theme, a non-animal character (a cookie, which fits the
policy watch), the claymation style that our best performer (snowman, 53% stayed) used, and an everyday-item
answer you can defend: the hook of a candy cane works like a crane hook. The marshmallow is a good trap. People
will call it a "life ring" and argue for it, and "the candy cane melts in hot cocoa!" will start a second argument
(it's true, but it takes minutes, not seconds). Neither of the other two items really works: a metal cookie
cutter sinks and can't scoop, and a sugar cube dissolves. So there is one clear right answer. A cookie dunked in
cocoa is funny, not distressing. Confidence: low (seasonal and everyday-answer hypotheses rest on 2 videos).

## Changes to apply to plan.json

1. `lines[hook].text` -> `"The gingerbread man is sinking!"`
   (The current line is about 2 s. Dropping "Save the..." cuts about 0.5 s and makes it sound less like it's for
   kids, the same reasoning as in the Santa review. The sinking mug is on screen from frame one.)
2. `fx` -> `"flop"`
   (The mug is inside the hero cutout. `sink` moves the whole cutout down 190 px, so the mug would sink through
   the counter. `flop` is the struggle bounce that Santa used, chimney included, and it looked fine.)
3. `art[puppy].prompt`: add at the end `" A classic folk-tale gingerbread cookie, generic, not resembling any film or TV character, no gumdrop buttons. Comically panicked, not crying."`
   (Keeps it clear of Shrek's Gingy.)
4. `youtube.description` -> `"He fell into the hot cocoa and has 10 seconds. Only ONE of these pulls him out. Comment your number before the reveal! 👇\n\n#shorts #christmas #gingerbread #puzzle #brainteaser #tensecondrescue"`
5. `youtube.tags` -> `["christmas", "christmas puzzle", "gingerbread man", "hot cocoa", "puzzle", "brain teaser", "riddle", "choose the right item", "10 second challenge", "ten second rescue"]`
6. `youtube.publish_at` -> `"2026-12-25T12:00:00-05:00"`
7. Add `"hero": "channels/ten-second-rescue/cast/out/gingerbread-cocoa.png"` once the cutout exists.

Keep as they are: the items line, the tease, the count, the reveal, the win line, the title, `answer` 3 and `item_words`
(all four match words in the items line). The items line is about as long as the snowman's, which fit, so
"Three... two... one!" still fits inside the 10 s. Check the timing file: `count` must be present in `T`. The tease
may be dropped for lack of room, which is fine.

## Risks

- **Made for kids.** Cookies and claymation look aimed at children. Set "not made for kids" on upload. Keep "kids"
  and "children" out of all text.
- **Holiday skew.** Christmas Day traffic will lift (or flatten) the numbers. Flag this episode as a holiday
  outlier in the hook-and-loop experiment, as with Santa.
- **Answer position.** 3 is fine here, but 8 videos in a row have used answer 2 or 3. See the ep008 review.
- **Housekeeping.** `ep006-santa/plan.json` still says `publish_at` 2026-12-25 even though Santa went live on Dec 22.
  Check that nothing will schedule or post it again into this slot.
