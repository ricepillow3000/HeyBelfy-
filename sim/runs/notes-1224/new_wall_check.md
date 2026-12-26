# Does the new wall pilot really beat always forward? (24 Dec, 03:21, checked at d107ed1, PR 280)
**Yes, in the simulator. It won again in 300 new homes, by the rule written before they flew** (`newwall_check/RULE.txt`, 03:02). Drawn bodies, still air, nose only.

| 300 new homes (45600 to 45899) | Rooms, 10 min | Hits, 10 min | Rooms, 37 min | Hits, 37 min |
|---|---|---|---|---|
| Never moves | 0 | 0 | 0 | 0 |
| Random | 0.16 | 0.02 | 0.47 | 0.12 |
| Always forward | 0.46 | 0.49 | 0.80 | 1.61 |
| New wall | 0.46 | 0.09 | 0.95 | 0.36 |
| Gap, wall minus forward | 0.00 (-0.09 to 0.08) | -0.39 | **+0.15 (0.03 to 0.26)** | **-1.26 (-1.57 to -0.94)** |

- **What I changed:** the rule said stop after 5 minutes of flying. The PC was too full for that, so all 300 planned homes flew, in about 9 minutes. The size was set before any score was seen.
- **Still a tie at 10 minutes**, like the first race.
- **Not repeated:** that the win is mostly in 3 room homes. By rooms, no group is clear on its own (2 rooms +0.10, 3 rooms +0.17, 4 rooms +0.17, all with 0 in the range).
- **Not tested:** moving air, holding her height, the real Belfy.
- **Before it lands:** put 269 under it, say in the PR that the first race crashed once and was restarted before any scores were seen, and run the full tests.

The first race, counted again from its saved scores:

| 600 homes | Rooms, 10 min | Hits, 10 min | Rooms, 37 min | Hits, 37 min |
|---|---|---|---|---|
| Always forward | 0.38 | 0.45 | 0.67 | 1.53 |
| New wall | 0.36 | 0.09 | 0.83 | 0.29 |
| Gap | -0.02 (-0.07 to 0.04) | -0.36 | **+0.15 (0.08 to 0.23)** | -1.25 (-1.48 to -1.01) |

- **Weak bodies (a hint, I looked after the scores):** the third with the weakest push gained only +0.03 (give or take 0.14), the strongest +0.33.
- **Does she cheat? No, from reading the code.** She gets her nose reading, her own moves, her reflex distance and the middle of the guess ranges. Never the drawn body, her place or her direction. A failed reading looks like "nothing within 3 m".
