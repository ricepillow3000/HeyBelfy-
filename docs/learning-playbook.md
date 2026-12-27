# How Belfy learns: the playbook

Read this before any simulator work on Belfy's brain. Every score here is from the simulator. The real Belfy hasn't flown yet (27 Dec 2026).

## The biggest gap

**She can't remember where a doorway was.** She has one narrow sensor and turns slowly. Once her nose turns away, the doorway is gone for her.

| Her brain | New rooms in a 10 minute trip |
|---|---|
| Our main brain, `nose_3` | 0.88 |
| The same brain, practised more on the right body | about 0.98 |
| The same practice, plus a perfect note of the doorway she saw | 1.40 |
| A pilot that knows the whole map | 1.74 |

The perfect note isn't real. It shows how much there is to win. Every other idea we tried that she could really use scored about the same as plain practice, or worse. So a better sense of "the door is over there" comes before a fancier way to learn.

The second gap is real flights. Until she flies, we can't tell whether the simulator is right.

## Which kind of learning for which job

| Kind | What it means | Use it for | Where we are |
|---|---|---|---|
| Reinforcement learning | She tries moves and earns or loses points | Picking moves and finding rooms | In use, with a memory |
| Curriculum learning | Easy lessons first, then harder ones | Practice from zero | In use, 5 lessons from "start by a door" to a whole house |
| Learning from examples | She sees many pictures or readings with the right answer | Spotting doorways, hearing her name | Being tested for doorways |
| Learning from a teacher | She copies a pilot that knows more | Only with a teacher that knows what she can't see | Plain copying didn't beat plain practice |
| Practice with changing bodies | Her weight, push and drag change from trip to trip | Getting ready for the real body | In use. Swap the guesses for real numbers after her first flights |
| Continual learning | She keeps learning after practice ends | Real flights, later | Not yet |
| World models | She learns to imagine what happens next | Nothing yet | Later, if the ideas below fail |

Safety and simple rules stay in plain code.

## What to test next

One change at a time, two runs each, with the pass line written first. Do them in this order.

1. **Doorway spotter.** It has to be right often enough in homes she never saw. Then her brain practises with it.
2. **Better points.** Seven point plans against today's, judged by rooms and hard hits.
3. **Credit for looking around.** A full look around takes 1 to 3 minutes. Today a move gets most of its direct credit from about the next 22 seconds, worked out from our settings. Try 0.99 for `smooth` in place of 0.95, which makes it about 80 seconds. That it will help is a guess.
4. **Smarter lessons.** Practise more in homes she gets right about half of the time. Skip the ones she always or never gets.
5. **A teacher that knows what she can't see.** It loses points for moves she couldn't have worked out herself.

## Rules for a fair test

- Compare with plain practice that had the same number of moves, never with an older brain.
- Show every run and the range, not the best run.
- Two runs can drop an idea. A win needs more runs, and then one score in homes nobody has used.
- Change either the points, the lessons or the brain, never two at once.
- If the points go up and the rooms don't, look for a trick.

## When she starts flying

1. Measure her real speed, turning and drifting, and put those numbers in the simulator.
2. Fly with the brain frozen. It doesn't learn in the air. Save what happened.
3. Practise again on the computer, with old and new flights mixed, so she doesn't forget.
4. Keep the old brain. The new one has to pass every old test before it flies.

## Where this comes from

Our own numbers are from our practice runs of 24 and 25 December. These pages were read through a tool that sums them up, so open the page before you build on a number.

- [Smarter lessons in unseen mazes](https://arxiv.org/html/2110.02439v1): 0.5 solved against 0.4 with random mazes. On a computer only, and it lost in some mazes.
- [Picking lessons by how often you win](https://ar5iv.labs.arxiv.org/html/2408.15099): a small win on a pretend laser robot.
- [A teacher that knows what the pupil sees](https://arxiv.org/html/2412.09149v2): 46% against 8% or less for plain copying. Pretend drone.
- [Pupils that don't copy blindly](https://arxiv.org/html/2505.09546): one method opened a real drawer in every one of 12 tries.
- [Choices that matter in this kind of RL](https://ar5iv.labs.arxiv.org/html/2006.05990): it suggests 0.9 for the setting in idea 3. Its robots could sense everything, so we test it ourselves.
- [Long memory](https://ar5iv.labs.arxiv.org/html/2307.03864): the kind of memory we use began to fail at about 250 steps in one maze. For Belfy that's about 5 minutes.
- [From simulator to real robots](https://arxiv.org/html/2602.20220): keeping old practice data while learning on the real robot helped it stay good.
- [A walking robot held up by balloons](https://ar5iv.labs.arxiv.org/html/2303.09597): measuring the body and changing it in practice walked 0.56 m. Also learning what the simulator got wrong walked 1.12 m.
- [Judging a few runs fairly](https://ar5iv.labs.arxiv.org/html/2108.13264): show the range, not one number.
- [World models with weak sensors](https://arxiv.org/html/2410.14616v1): 91% against 82% for RL with memory in one test. On a computer only.

## What we couldn't check

- Nobody we found has scored a slow floating robot with one distance sensor on finding rooms.
- Ideas 3, 4 and 5 are untested on Belfy.
- The mazes, drones and arms above aren't balloons, so their numbers won't carry over as they are.
