# QA history: 005-dancing-plague-1518

## Fix 2 (2026-12-15, QA reviewer)
- F2: 82.4 s, over the 82 s limit. Script trimmed from 185 to 173 words ("She danced on for nearly a week.", "More than thirty within a week.", "Later scholars blamed ergot, a rye fungus...", "believed in the curse", "taken to Saint Vitus's shrine."). Cues of shots 8 ("She danced on") and 16 ("Later scholars blamed ergot") follow.
- C2/C9: the stone wall Hex sits on (shots 17, 20, 27) is painted as a band across the middle with nothing below it, so it hovers over the street. Removed `near_old_stone_wall` from the bank and rewrote its prompt so the wall face runs down to the bottom edge.
- C9: the bread basket (shot 21) came with its own wooden board, which floats. Removed `empty_bread_basket` from the bank; prompt now asks for the basket alone.
- C9: the band's stage (shots 13, 26) hovers above the cobbles. Placed it lower and larger (y 0.99, h 0.6) so the platform runs off the bottom and sides of the frame.
- Last allowed fix: if it fails again it goes to qa_failed.

## QA 2026-12-15 16:00 UTC: passed
- All checklist items pass after fix 2 (78.6 s). Wall, basket and stage no longer float. Review copy in the control room.
