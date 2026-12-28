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
