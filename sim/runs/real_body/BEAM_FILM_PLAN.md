# How the filmed flight gets picked

I wrote this before flying or looking at any of these flights.

**The home.** The real apartment `site85_10aa8e7b`, with its furniture and its two standing people. Belfy is her real size, one 36 inch balloon, 69.7 cm wide. The tightest door is 70 cm, so she fits with 2.5 mm to spare. That door goes to the kitchen.

**The flights.** Seeds 10300 to 10319, one flight each, 4 minutes long. All 20 fly twice: once with only the nose sensor, which is her true body today, and once with both sensors. The second one is bought but not wired, so it's planned. That's 40 flights. The brain is the one in the repo, `real_body_brain.json`. The room has a 0.05 m/s draft.

**What counts as a touch.** Any step where she presses on a wall, furniture or a person starts a touch. If she lets go for less than 1 second, it's still the same touch. A touch is hard if she hits anything faster than 0.06 m/s at any point in it. Every other touch is soft.

**The pick, once for each sensor setting:**

1. Drop any flight that fails the check of its own file (`lies` in `trip.py`).
2. Drop any flight with a hard hit.
3. Of the rest, take the one that saw the most floor. If two tie, take the lowest seed.
4. If none are left, no flight gets filmed for that setting, and we say so.

**The table.** Every flight goes in it, the bad ones too. The video says how many flights were flown and how many had a hard hit.

**The film moments.** They come only from the two picked flights. Each is 10 to 20 seconds long. Her sensor has to go from seeing nothing within 0.9 m to a reading under 0.9 m, and then she has to turn, fly back, or get backed off by her firmware within 3 seconds. The best ones come closest without a touch, and don't overlap. If there are none, we say so.

I won't fly any seed again to get a nicer picture.
