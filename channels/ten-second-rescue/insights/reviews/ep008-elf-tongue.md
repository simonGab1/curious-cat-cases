# Review: ep008-elf-tongue (growth analyst, 2026-12-22)

## Verdict: GO WITH CHANGES. It is not postable as written. Post second (Dec 26, or Dec 24 if the owner moves the panda).

Warm water is the right fix. Health guides such as HealthLinkBC and MyHealth Alberta ("Frozen or stuck tongue")
say to pour warm, not hot, water on the stuck spot and not to pull. The draft breaks the one-clear-answer rule,
though. **Hot cocoa would also work.** People drink hot cocoa, so it doesn't scald a tongue, and any warm liquid
melts the thin ice. Commenters will rightly say "the cocoa works too", and the reveal ("hot cocoa would burn him")
would be the video that's wrong. The two items also differ only by a temperature you can't see in a panel. Other
problems: `fx: "snow"` doesn't exist in `render.py` (supported values: fire, heat, space, wind, flop, sink, none),
so frame one has no movement. The brick style looks like LEGO (trade dress, and it reads as made for kids). A tongue
on a frozen pole at Christmas recalls *A Christmas Story*'s flagpole scene, so it has to look clearly different.

## Changes to apply to plan.json

1. Replace the hot cocoa with an ice scraper, and move warm water to slot 4 (all 8 videos so far have used answer 2 or 3):
   - `answer` -> `4`
   - `item_words` -> `["snowball", "ice", "hammer", "warm"]`
   - `art[item1].prompt` -> `"A round snowball. Single object, centred."`
   - `art[item2].prompt` -> `"A plastic car ice scraper with a flat blade and a handle. Single object, centred."`
   - `art[item3].prompt` -> `"A big hammer. Single object, centred."`
   - `art[item4].prompt` -> `"A cup of warm water with one faint wisp of steam. Single object, centred."`
2. `lines[items].text` -> `"A snowball... an ice scraper... a hammer... or warm water?"`
3. `lines[hook].text` -> `"His tongue's stuck to the North Pole!"`
   (About 1.4 s. The North Pole joke is aimed at adults, and it sets the scene apart from a schoolyard flagpole.)
4. `lines[reveal].text` -> `"Number four! Warm water melts the ice, so his tongue pops free."`
5. `why` -> `"Warm (not hot) water melts the thin layer of ice between tongue and metal, so he comes off without tearing (first-aid advice, e.g. HealthLinkBC)."`
6. `trap` -> `"The ice scraper: it's the tool for ice, so it seems right, but scraping would tear his tongue."`
7. `fx` -> `"flop"` (struggle bounce, like Santa).
8. `style` -> `"Hand-carved, hand-painted wooden toy style: visible wood grain, glossy enamel paint, simple rounded shapes, warm workshop light."`
   (New in the rotation, fits the toy workshop, and doesn't look like LEGO. Goldfish on Dec 23 is already a plush style.)
9. `art[puppy].prompt` -> `"A young adult Christmas elf in a red-and-green patchwork tunic, striped stockings and a pointy hat with a bell, tongue stuck to a frozen red-and-white striped North Pole post with a blank wooden sign, eyes crossed, comically surprised, not crying or in pain. The whole post visible. Centred. Generic elf, not resembling any film character."`
   (No green tunic with yellow tights, which is Buddy's look from *Elf*. No flagpole, no school, no children.)
10. `art[room].prompt`: keep, and add `" No flagpole, no school, no children."`
11. `youtube.title` -> `"His Tongue Is Stuck to the North Pole… Only 1 Frees Him! 🎄🥶"`
12. `youtube.description` -> `"His tongue is frozen to the North Pole and the sleigh leaves in 10 seconds. Only ONE of these gets him free. Comment your number before the reveal! 👇\n\n#shorts #christmas #northpole #puzzle #brainteaser #tensecondrescue"`
13. `youtube.tags` -> `["christmas", "christmas puzzle", "elf", "north pole", "puzzle", "brain teaser", "riddle", "choose the right item", "10 second challenge", "ten second rescue"]`
14. `youtube.publish_at` -> `"2026-12-26T12:00:00-05:00"` (or Dec 24 if the owner moves the panda to Dec 26).
15. Add `"hero"` once the cutout exists.

The new items line is shorter than the Santa line, so "Three... two... one!" fits inside the 10 s with room for the tease.

## Risks

- **Film association.** Even with the changes, some viewers will think of *A Christmas Story*. A shared joke in the
  comments is fine. Copying the scene (flagpole, schoolkids, "triple dog dare") is not. Never use that wording in any text.
- **Distressing tone.** A stuck tongue is mildly painful. Keep the face comic and the voice playful, with no
  wincing sound effects. Keep the hammer as a joke option, and don't show it being swung.
- **Answer pattern.** Moving the answer to 4 is a low-confidence change. Watch whether wrong-answer comments drop.
- **Made for kids.** Set "not made for kids" on upload. The adult elf and the North Pole joke help.
- **Holiday decay.** On Dec 26, Christmas interest is falling, so expect fewer views than the gingerbread episode.
  Don't read that as a verdict on the format.
