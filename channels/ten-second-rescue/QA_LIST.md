# Long riddle videos: the mistake list

Every mistake found, by anyone, is added here the day it is found (owner's idea, 2026-12-28). Where a machine can catch it,
`qa_long.py` gets a check too. No video goes to the owner until `python qa_long.py <dir> video.mp4` passes and a person or agent
who has NOT read the script has done the blind test below.

## Checked by machine (qa_long.py)
| Mistake | Found | Check |
|---|---|---|
| "+1" / "lose a life" text covered the numbers | 2026-12-28, first sample | fixed position at the top, away from the numbers |
| Timer touched number 4; lives touched number 1 | 2026-12-28, first sample | numbers clear of timer, question, counter, lives, logo |
| One word left alone in the captions | 2026-12-28, first sample | no lone word in captions |
| Ship video too quiet (-16.2) | 2026-12-28, first sample | loudness between -16 and -12.5 LUFS |
| Clue too small, too big, covered, off screen or lost in compression | expert review | size, position and before/after comparison on the finished video |
| Emma says a different number from the lit one | precaution | number words in the answer line |
| Timer not 10 s, or voice running into it | precaution | timing |
| Video under 8:10 or over 10:00, missing sound or parts | precaution | length, sound and picture |

## Pace and fun (owner, 2026-12-28: "really slow", "they just seem boring")
- [ ] First answer within about 16 s of the puzzle starting; about 25-30 s per puzzle (the rejected samples took 43-50 s).
- [ ] A new picture or a clear camera move every 1-3 s. No long still pictures.
- [ ] Emma talks at 16 characters a second or faster, and keeps talking during the timer.
- [ ] Someone to root for, and every wrong choice shows its own funny result.
- [ ] In close-ups, numbers stay clear of the hearts and timer. Text at the top never covers a face.
- [ ] Characters move the way the words say (Gary was first painted running down the stairs instead of up).

## Choices videos (found while making the full Gary video, 2026-12-29; checks in `qa_choices.py`)
| Mistake | Found by | Check |
|---|---|---|
| Voice fades: the last joke of a recording was a third as loud as the first line | machine | every line about equally loud (`level()` evens it out) |
| One word ("Next!") was silent in the recording although the word list had it | machine | same check; reuse a line with `voice_from` in script.json |
| Music too loud under a quiet line | machine | Emma clearly louder than the music |
| Numbers behind the captions, the timer or the answer label | contact sheet | numbers clear of timer, hearts and captions |
| Answer label on Gary's face | contact sheet | label sits top right |
| Last seconds of the timer zoomed in, so not all choices were visible | contact sheet | all choices on screen in the last seconds |
- [ ] Count hands, and count the props: one Gary had three hands, one picture had two minibars and two fish.
- [ ] What happens on screen matches the words (the crewman "pointing" was not pointing; two of "four directions" were the same).
- [ ] The story carries on: lost things stay lost (slippers came back), the ending is not given away (the minibar stood in his living room).
- [ ] The same person looks the same in the question and in the answer (the crewman and the magician changed).
- [ ] Real-world facts in pictures: a ship moving left shows its red light, a ship moving right its green one.
- [ ] Every wrong object shows its problem in the picture (the flamingo looked fine until it got a leak).
- [ ] No rough handling of animals, even as a joke.

## PICTURE CHECK (owner, 2026-12-29: "the character need the correct amount of fingers or toes"; required for every picture BEFORE rendering)
Run `python closeup.py <dir>` and look at every sheet. A picture that fails is repainted (free on Seedream). A small overview is not enough: the
six-fingered hand passed on the contact sheets. Repaint, then check the new picture again from the top.
- [ ] **Hands:** two per person; four fingers and one thumb on each; thumb on the correct side; no fingers melted together.
- [ ] **Feet:** two per person; five toes where all are visible; every leg ends in a foot.
- [ ] **Face and body:** two eyes, two ears, one nose; arms and legs join the body and bend the right way.
- [ ] **Holding things:** the hand really grips the object; nothing passes through a hand, a table or a body.
- [ ] **Count the things:** two shoes, one minibar, one fish, one rabbit. No loose pieces, no copies.
- [ ] **Nothing floats** or hangs from nowhere, unless it is the joke.
- [ ] **Clothes and shoes match the last scene:** same colour, same kind, and lost things stay lost.
- [ ] **Places and objects match** between the question and the answer (same boat, same basket).
- [ ] **People:** the right number of people, and no accidental twins.
- [ ] Background people get the same check as the main character.

Found in the published Gary video (all missed by us):
| Picture | Mistake |
|---|---|
| p08_3, phone with no signal | Gary's raised hand has six fingers |
| p12_1, sea water through a sock | two thumbs on one hand |
| p10_2, jumping jacks | three slippers: one flying, two on his feet |
| p04_3, jumping into the pool | the blonde woman's back leg has no foot |
| p02_2, crawling | a piece of a second fish on Gary's back |
| p05_1, the fake captain | two captains instead of one |
| ski, the last joke | ski parts stuck under the minibar |
| p12_scene, thirsty | tape over his wrist; jars and sheet standing on the sea |
| p12_3, rain water | a second sheet hanging from the sky |
| p16_2 and p17_1, island | he wears sandals after Emma says his last slipper is gone |
| slippers | black, then sandals, then white |
| p18_4, rescue | the wire basket becomes a rubber bucket |

### Ten-reviewer test on the published Gary video (2026-12-29, owner's idea)
Eight agents took one section each, one followed the story, one was a first-time viewer. They worked from our own file, never the YouTube page (no fake views).
They found 8 of the 12 mistakes we already knew, and many new ones. Missed: the six-fingered hand at 3:31, the woman without a foot, the second hanging
sheet, the ski parts under the minibar. So: **two reviewers per picture for hands and feet, and the main session confirms the serious ones.** About 2 million tokens for ten.
Worst new finds: three arms (0:43) | seven fingers (0:17) | three hands on the minibar (6:11) | six fingers on the fork (1:39) | legs through the basket (7:40) |
rabbit, minibar and fish hanging in the air (4:27) | rain misses his mouth (5:02) | "He's lost too" about a woman (2:09) | two slippers for "last slipper" (6:25).
Added checks:
- [ ] Count ARMS as well as hands: follow each sleeve to a shoulder.
- [ ] An object in the question looks the same in the answer (hairdryer, karaoke machine, mirror, vest, shelter, ship, fish bowl).
- [ ] Same time of day and weather in question, answers and bridge.
- [ ] Side characters: he/she in the script matches the picture; same person, hat and clothes in question and answer.
- [ ] Captions, hearts, labels and the timer stay off Gary's face, also during zooms.
- [ ] Gary only carries what he picked (he held the phone after choosing the bag).
- [ ] A scene change is explained (ship arrives, then suddenly a helicopter).
- [ ] Difficulty: the first-time viewer must get some wrong. Gary was 18 of 18: too easy. Aim for 12 to 14.

### Review plan for the next video
1. After painting, BEFORE rendering: 3 agents on hands, arms and feet (every picture seen by two) and 1 on continuity. Repaint, check again.
2. After rendering: 1 agent on words against picture and text placement, 1 first-time viewer.

## Checked by eye (blind test and contact sheets in <dir>/qa/)
- [ ] Blind test: look at `blind_NN.jpg` with only the question. Can you find the answer in 10 s? Is there a second answer you could argue for?
- [ ] The clue does not jump out in the first second (the first ship strip glowed so brightly it gave the answer away).
- [ ] No numbers, letters or signs painted into the picture by the AI (the test picture had door numbers).
- [ ] No extra detail that looks like a clue (one lit window, one odd handle, one missing shadow).
- [ ] Hands, faces and legs look right; the same character looks the same from puzzle to puzzle.
- [ ] Everyone is clearly an adult, and nothing looks made for young children.
- [ ] The zoom shows the thing Emma is talking about, while she talks about it.
- [ ] Safety advice in the ship video matches the script word for word.

## Adding a mistake
Write one line above with the date and who found it. If a machine can catch it, add a `ck(...)` line in `qa_long.py` and run it on the
video that had the mistake: it must fail there, and pass once fixed.

- **End screen box over the story (2026-12-29, Gary):** the video box started at 7:50 while the story ran to 8:00. Check both start times in the end screen editor (see `LAUNCH_CHECKLIST.md`).
