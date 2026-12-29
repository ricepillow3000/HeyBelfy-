# Getting Belfy through a real door, 28 December

Simulator only. She has never flown. This is work in progress, so some of it is wrong and says so.

**Where we are:** she finds about 0.34 new rooms a trip after practice, a pilot that knows the map finds 1.95. With a perfect "the door is there" note she finds 1.07 and 0.93. She can't have that note in real life, so a spotter that uses her own sensor comes next.

**Read this first:** the drag in these scores (0.0171 N per m/s) is about 5 times too strong at her speed. See `practice/CHECK.md`. A new body with speed squared drag is being built. Treat every score here as a comparison, not a promise.

| Folder | What's inside |
|---|---|
| `team/` | One page with the facts, the four versions of the body and who does what |
| `plan/` | Every pass line, written before its run, and what happened |
| `shape/` | Why two 28 inch balloons stacked, 0.54 m wide, for a 0.71 m door |
| `body_outline/` | Notes on using her true outline in the simulator |
| `practice/` | Practice and scoring logs, results and the second check |
| `door_note/` | The perfect door note: its rules, practice logs and scores |
| `farther_credit/` | Points that reach further back. It didn't help in run 1 |
| `research/` | What we read, which sources we opened ourselves, what to try next |

**How she learns:** PPO with an LSTM of 128, 1,024 copies at once, 12 million moves in about 5 minutes. One front distance sensor, one choice every 1.2 seconds.

**Not in here yet:** the scripts, which need a tidy before our checks let them in, and the trained brains (3 MB each).

**Good places to push back:** the drag and push numbers, whether room air of 4 to 10 cm/s beats her top speed, and what she does once her nose turns away from a door.
