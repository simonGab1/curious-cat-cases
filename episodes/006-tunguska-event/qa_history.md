# QA history: 006-tunguska-event

## Fix 2 (2026-12-15, QA reviewer)
- C7/C10: in all three Hex shots (18, 22, 29) on the taiga only Hex's head and hat show, floating above the horizon; his body is hidden behind the ground layer (C7 fallback in a layered outdoor scene). Moved those shots to the cabin interior (a single backdrop, where the same fallback worked in ep 007) with explicit `hex.seat` [0.45, 0.8].
- C5: the farmer cutout (shots 7-9) still carries a teal log wall and a window behind him; the automatic C5 check called it clean. Removed `farmer_thrown_1908` from the bank; prompt now says only the man, his chair and his hat.
- P1: "For days, night skies glowed" (shot 11) looked like a sunny day (night sky over day-lit far and ground layers). Added a cool night `tint` to that shot.
- Last allowed fix: if it fails again it goes to qa_failed.

## QA 2026-12-15 16:00 UTC: qa_failed
- F2: 82.6 s, over the 82 s limit, after both allowed fixes. All visual items pass (fix 2 worked: Hex in the cabin, clean farmer, night sky). Needs about 1-2 s cut from the script (e.g. "Convenient." or "Asteroid or comet? Scientists still argue.") and a re-render, in a working session.

## QA 2026-12-16 01:50 UTC: passed
- Auto all pass; every visual item passes. Review copy added to the control room.
