# Five pilots in the same home

A picture of how 5 pilots explore the same made-up home with only her nose sensor. It's all the simulator. The real Belfy hasn't flown.

| pilot | new rooms in the home shown | average over 100 homes (95% range) | left her room |
| --- | --- | --- | --- |
| never moves | 0 | 0.00 (0.00 to 0.00) | 0 of 100 |
| random moves | 0 | 0.10 (0.04 to 0.16) | 10 of 100 |
| old wall pilot | 0 | 0.24 (0.15 to 0.33) | 22 of 100 |
| fixed wall pilot | 1 | 0.38 (0.25 to 0.51) | 27 of 100 |
| always forward | 0 | 0.36 (0.24 to 0.48) | 29 of 100 |

- The fixed wall pilot and always forward tie. Home by home the gap is -0.02 (-0.14 to +0.10), so one home where the wall pilot wins proves nothing.
- Nobody hit anything hard, and that isn't skill. Her top speed in these trips was 5.1 cm/s, and a hard hit starts at 6 cm/s. She did touch things softly.
- One middle body, still air and made-up homes. Moving air or a different push could change the order.

The rule is in `RULE.md`, written before the flights. Every trip's score is in `scores.csv`, and `recount.txt` is the count done again with separate code.

## Make it again

The saved paths are 20 MB, so they aren't here. Run these in this folder with the Python in `sim/.venv`. The flights take about 10 minutes on a busy PC.

```
python fly.py trips.npz
python recount.py trips.npz
python draw.py trips.npz five_pilots.png
```

`draw.py` can also draw a film (`five_pilots.mp4`), but I stopped it before it finished, so that part is not proven. Single test frames came out right. It was too slow on a full PC because it redraws the whole page for every frame.
