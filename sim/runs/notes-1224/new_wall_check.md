# Does the new wall pilot really beat always forward? (24 Dec, 03:12, checked at d107ed1, PR 280)
**The saved win is real, but nobody has repeated it. DON'T LAND yet.** Simulator, drawn bodies, still air, nose only.

- **I flew 0 new homes.** The PC was so full that my run got about 11 seconds of computer time in 7 minutes and never finished warming up. So this isn't "too few homes", it's none.
- **Rule first: yes.** Pushed 02:18:02, race started 02:18:06. The homes, bodies, 37 minutes and what counts as a win never changed after that.
- **One slip.** The first try crashed. It was fixed and restarted at 02:26:31. No scores were saved or seen before that, but the rule promised to say so and the answer doesn't.
- **Race homes used for tuning: no.** Every tuning run I found used 43100 to 43219. The race used 40700 to 42899.
- **My own recount matches every practice home number I checked.** 600 homes, a new body in each, same start for all 5 pilots.

| 600 homes | Rooms, 10 min | Hits, 10 min | Rooms, 37 min | Hits, 37 min |
|---|---|---|---|---|
| Always forward | 0.38 | 0.45 | 0.67 | 1.53 |
| New wall | 0.36 | 0.09 | 0.83 | 0.29 |
| Gap | -0.02 (-0.07 to 0.04) | -0.36 | **+0.15 (0.08 to 0.23)** | -1.25 (-1.48 to -1.01) |

- **By rooms, 37 min:** 2 rooms +0.07 (0.00 to 0.15), 3 rooms +0.27 (0.12 to 0.41), 4 rooms +0.12 (-0.05 to 0.29). Not repeated.
- **Weak bodies (a hint, I looked after the scores):** the third with the weakest push gained only +0.03 (give or take 0.14), the strongest +0.33.
- **Does she cheat? No, from reading the code.** She gets her nose reading, her own moves, her reflex distance and the middle of the guess ranges. Never the drawn body, her place or her direction. A failed reading looks like "nothing within 3 m".
- **Before it lands:** repeat the race, say the crash happened, land the race-ground work under it, and run the full tests. GitHub ran none on this PR, and I didn't either.

**To finish** (300 homes, about 3 in 4 chance to settle it if the win is real; what counts as "holds" is in newwall_check/RULE.txt, written before I flew; fly.py hasn't finished a home yet):
`cd C:/Users/john4/AppData/Local/Temp/claude/s/182903762591/scratchpad/newwall_check && P=C:/Users/john4/Claude/Projects/HeyBelfy/sim/.venv/Scripts/python.exe && $P fly.py mine.csv 45600 7200 && $P recount.py mine.csv`
