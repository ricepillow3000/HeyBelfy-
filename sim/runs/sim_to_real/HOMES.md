# Do our practice homes look like real homes to her?

## The rule, written before any judged flight

Question: today our air is one straight wind that blows through every wall. Real air turns at walls. Does that change what she does?

- Homes 44000 to 44299, whole houses (level 9), never flown before. I looked at 43000 to 43103 while I chose what to fix.
- Each home flies twice, from the same start, for 180 s: `swirl` off, then on. The simple pilot, her front sensor only, today's `body.json`.
- The main run is at 0.05 m/s of air. It changes what she does if the 95% range of on minus off leaves out 0, for floor seen or for share of time touching something. If it doesn't, I say it doesn't.
- The air she feels must be about as fast both ways, within 0.005 m/s. If it isn't, the test isn't fair and I say so.
- A second run at 0.10 m/s counts hard hits. I report it, but the main run decides.
- The code doesn't change after this.

Run: `python air_race.py 44000 44299 0.05`, then the same with `0.10`.
