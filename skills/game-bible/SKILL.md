---
name: game-bible
description: Jay's Roblox battlegrounds game "Will Power" (place "million darlosr", placeId 92211013107728) - the design rules every move is built against, the reference games' exact movement numbers, and how the game's current movement works and where its live numbers are. Load before designing, tuning or reviewing any movement or combat move in that game, and alongside roblox-feel-checklist before calling one done.
---

# Game bible: Will Power

Third-person movement PvP ("battlegrounds"). The bodies are R15 since 28 Nov (AnimationConstraint
joints, a procedural run on every body; R6 clips from the r6anim toolkit also play): check `PROGRESS.md`
for the current rig. Speed is earned by moves and carried; moves are fast,
readable and forgiving to execute but graded for precision. Pitch for outsiders: Claude Docs "Will Power:
Game Overview" (https://claude.ai/artifact/KoDQFCtYQDPGM6ngjVjr5F). Reference research with sources:
"Roblox Studio: quality-first master plan" (https://claude.ai/artifact/ARfsBsg2dW7LrckzY9dYxB), section 3.

## Read this first: the live numbers

Jay redesigns movement often (wiped 26 Nov; Flow and stamina 26-27 Nov; carry, Dash Rush and the
tap-dash-only Q on 28-29 Nov). **The source of truth is `ReplicatedStorage.Shared.MovementConfig` in
Studio**: every section opens with a comment quoting what Jay asked for and when. Read those comments
before touching movement. In the repo (`RobloxDev\Will Power`; `million-darlosr` is a link to it) read
`CLAUDE.md`, then `PROGRESS.md` (the running log of every step and decision), then `HANDOVER.md` and
`PLACEHOLDERS.md`. Studio can be ahead of the git repo when Script Sync is off: compare first
(`node tools/compare-studio.js`).
The table below is a snapshot, not a spec.

## Design rules (copy these)

1. **Speed is earned, carried and bled.** Moves feed speed; it holds briefly, then drains. Jumping
   never pauses the drain (no free bunny-hop speed).
2. **Earn it with timing, not mashing.** A dash only adds speed if it is pressed after the last one's
   burst (a stack gate), and techs rest on their own cooldowns. A move still happens on cooldown; it
   just feeds nothing.
3. **Forgive the input, grade the timing.** Short buffers (0.1-0.15 s) make a move *happen*; a PERFECT
   window (0.04-0.08 s) rewards *precision*. A buffered press is never PERFECT. Show timing on screen
   (Jay asked for a hop beat bar).
4. **Warn before it happens.** The camera eases before a move, not during (Titanfall's lesson). No
   camera motion without player input.
5. **Front-load safety.** Dodge/i-frames at the start of a move, a punishable tail (Guilty Gear
   backdash: ~25% invulnerable). The server knows the window. (Since combat step 4, 28 Nov, a Q tap
   dash opens a dodge window the server grants; the counter table is complete and checked.)
6. **Commit costs.** The attacking dash is server-checked; evasive dashes are client-instant
   (The Strongest Battlegrounds splits them the same way).
7. **Hits have weight.** Hit-stop scaled by damage and capped (Smash Ultimate: 6 + 0.65 x damage
   frames, cap 30). Both fighters freeze; the victim shakes. Getting hit costs your carried speed.
8. **Never make a frame-perfect input mandatory** (Apex superglide is the anti-pattern: it depends
   on frame rate). Windows are in seconds on the server's clock.

## How movement works now (snapshot, 29 Nov 2026)

Run speed 26 + class bonus (Tank -2, Tactic 0, Berserker +2, Speedster +4); only the server writes
WalkSpeed. Your speed = **run (raised by Dash Rush) + carry**.

| System | How it works | Key numbers |
| --- | --- | --- |
| Sprint | Full speed fast; letting go slows quickly, not a cut | 0.18 s up, 0.35 s down |
| **Dash Rush** | Every dash adds a flat amount to your run, up to a cap. It doesn't drain on a timer: it goes when you hold no direction for 1 s, or get hit (blocking keeps half). Only a dash pressed after the last one's burst adds (mashing adds nothing). | +6 per dash (Speedster +8), cap 50, gate 0.45 s |
| **Carry** (Redliner-style momentum) | Speed above your run from dashes and techs. Held briefly, then drains; above a soft cap (run + 14) it bleeds and feeds count half; a hard ceiling for all but Speedster. Reversing or a hit empties it; sharp turns shed some. | front dash feeds 8 (chains +3), hold 0.35 s, drain 16/s ground, 8/s air; Speedster: no ceiling, slower drain |
| **Q: tap dash** | The only dash (the held spring dash was removed 28 Nov). Front: a bound off one foot onto the other; press Q as the foot lands for PERFECT / GOOD and the next goes farther. Side: a hop sideways. Back: a quick dodge. One per airtime. | bound 1.1 s, back dodge 0.45 s |
| **Dash-jump techs** | A jump during (or 0.15 s after) a dash opens: AIR ROLL (Space again: short boost roll), DASH CONVERT (C in the air from 3+ studs: on landing your speed becomes height), WALL CLING (Space near a wall: stick up to 5 s, Space again to jump off the other way) | roll +6, 0.8 s cooldown |
| **Hops** | Space = a small camera-steered hop, foot to foot ("Geppo on the ground"), graded on a beat bar. Hops give no speed now. | 1.1 studs over 0.3 s, beat 0.38 s, PERFECT 0.04, GOOD 0.08 |
| **Slide** (C) | Keeps your speed (carry's drain waits), uphill loses speed, downhill gains nothing | 0.6 s, needs 14 studs/s, 1.2 s cooldown |
| **Techs** | SLIDE HOP (jump in the last half of a slide) and ROLL (C as you land from 6+ studs) feed carry, each on a cooldown | slide hop +2 (+3 PERFECT), roll 0.3 per stud fallen, max 4 |
| Server speed check | Measures how far the body really went; log only | 140 studs/s short window |

Removed and kept in git history: the slam slide, charges, stamina, Flow, the spring dash, directional
dashes, double jump, the old wall moves, mantle, vault, swing.

## Reference numbers

| Game | Rule | Numbers |
| --- | --- | --- |
| Quake 3 (`bg_pmove.c`) | Accel capped only along the push direction | ground accel 10, air accel 1, friction 6, stop speed 100, run 320, gravity 800, jump 270 |
| Source (`gamemovement.cpp`) | Air push clamped | air wish-speed cap 30 (9% of run 320), air accel 10, friction 4 |
| Titanfall 2 | Walls and slides give speed | wall run ~2x sprint, 1.75 s; wall kick graded 1 / 2-3 / 4-5 ticks; lurch 0.5 s after a jump |
| Apex | Lurch window | 400 ms: full for 200 ms, then fading to 0 |
| Deadlock | Stamina budget | 3 bars, 4.5 s each; ground dash 10 m at 2-2.3x run; air dash 8 m once per airtime; dash-jump = 2 bars; slide needs 8.9 m/s; firing = 75% speed |
| Redliner | Carried momentum | the model the current carry system follows (see `momentum-plan-redliner.md` in the repo) |
| Ultrakill | Fast dash, fast recharge | dash 3.0x walk; 1.43 s per charge; slide-jump bonus 100/50/25% over 3 frames |
| Blox Fruits | Dash feel | Jay's reference for the Dash Rush: speed carries with you, no slipping |
| The Strongest Battlegrounds | Evasion vs commitment | forward+back dash 5 s shared, side 2 s; evasive dashes client-side, forward dash server-side |
| Jujutsu Shenanigans | Long commit vs short steerable | front ~25 studs / 6 s; side+back ~17.5 studs / 2 s, steerable; hit stun 0.75 s, attacker pulled 1 stud |
| Celeste (`Player.cs`) | Forgiveness | coyote 0.1 s; dash 2.67x run for 0.15 s, exits at 2/3 speed; 0.05 s freeze at dash start; corner correction 4 px; afterimage every 0.08 s; 0.2 s directional shake |
| Guilty Gear Strive | Backdash | 16-24 frames, invulnerable frames 1-5/6 |
| Smash Ultimate | Hit-stop | 6 + 0.65 x damage frames, cap 30 |

## Working rules for this game

- Every number lives in `Shared/MovementConfig` (and its class overrides); never hard-code one in a
  controller. Keep Jay's words in the section comment when he changes a value.
- Jay changes direction mid-build often: build in small, measured stages and confirm before the next.
- The movement tests (Lune specs and the in-game movement matrix) went with the old system. Add
  tests for new movement maths as it is built, and measure moves in a playtest, not by eye.
- Before calling a move done: `roblox-feel-checklist`.
