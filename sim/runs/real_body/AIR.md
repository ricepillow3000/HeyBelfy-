# How moving air pushes a floating Belfy

I wrote this rule and its known answers on 24 December 2026, before the code.

## The rule

Her speed-up = the air's own speed-up + drag + her flaps.

- **The air's own speed-up** means: follow the air around her for a moment, and see how much its speed changes. It's averaged over her whole body, because the air pushes on all of her.
- It's 1 to 1. She floats, so she weighs the same as the air she pushes aside. The extra air she drags along counts the same on both sides, so her size and weight cancel out.
- **Drag** stays as it is now, but it uses the wind averaged over her body.

This is worked out from papers, not measured on her. The rule is equation 1.4 in [Calzavarini and others, 2009](https://ar5iv.labs.arxiv.org/html/0811.4410), for something as heavy as the air it moves. They follow the air, not the floating thing, because of [Auton, Hunt and Prud'homme, 1988](https://doi.org/10.1017/S0022112088003246). I could only read the short summary of that one. [Later simulations of a solid ball](https://www.ideals.illinois.edu/items/120554) say this part holds in thicker, stickier flows too.

Today's simulator only has the drag. At 1,200 places where she fits, in 5 cm/s air, the missing push is about 6 mm/s2 and the drag on a standing Belfy is about 1.

Is the wind at her middle good enough? No. It gets the wind wrong by 22% and the push by 55%. Eight points around her edge get them to 0.4% and 9%, because the push on a whole body can be added up from its edge (Gauss). Nobody has measured her pillow shape, and that alone changes the push by 8%.

## Known answers

1. No drag, and air that speeds up evenly everywhere: she keeps up with it exactly.
2. Still air: every number stays the same.
3. No drag, air that flows at a wall and turns aside, and she starts standing still. The air slows down as it gets near the wall, so it pushes her away from there: her distance from the middle line grows like cosh(k t), where k is how fast the flow spreads. A rule that follows her, not the air, gives no push at all.
4. No drag, air that spins like a plate, and she starts at the air's speed: she goes round in the same circle.
5. The slow and the fast simulator fly the same with the new air on.
6. The new air off: every old flight is the same, number for number.

## Left out

- **Sideways lift** in air that's faster on one side of her. For a solid ball it's small, and it even changes direction at higher speeds, so I can't defend a number.
- **How she changes the air.** She's nearly as wide as a door, so in a doorway she blocks the air that should carry her. Close to a wall the rule is a guess.
- **Being turned round** by air that swirls, and air that moves up or down.
