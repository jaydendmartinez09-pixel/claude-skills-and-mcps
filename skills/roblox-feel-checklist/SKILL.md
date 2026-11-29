---
name: roblox-feel-checklist
description: The pass/fail quality bar a Roblox movement or combat move must meet before it is called done or shown to Jay - motion, forgiveness, animation, sound, effects, camera, HUD, combat, other players' view, devices, server, proof. Use when finishing, reviewing or scoring any move in a Roblox game (especially million darlosr), and as the brief for a fresh reviewer agent.
---

# Feel checklist (the quality bar)

Jay's standing complaint (26 Nov 2026): work that measures correctly but feels unfinished, with
gaps left unfilled. A move is **done** only when every line below is PASS or is written down as
deliberately left out (in `PLACEHOLDERS.md` of the game's repo). Numbers are starting values from
the game bible; tune in play.

Score each line PASS / FAIL / N/A with evidence (a measured playtest number, a frame from a recording, a file
and line). "Looks fine" is not evidence.

| # | Layer | Must be true | Start value | Evidence |
| --- | --- | --- | --- | --- |
| 1 | Motion | Moves on the same frame as the input; nothing waits for the server | 0 frames | playtest probe: first frame after the press |
| 2 | Motion | Distance matches the config at 30, 60 and 144 fps | within 5% | playtest probe at each fps cap |
| 3 | Motion | Ends at a defined carry speed, never a dead stop | carried speed or 2/3 of move speed | playtest probe: end speed |
| 4 | Motion | Small lips and steps don't snag the body | steps up to 2.2 studs | course run |
| 5 | Forgiveness | A press just before the move is legal still fires | 0.1 s buffer | playtest: a press just before the move is allowed |
| 6 | Forgiveness | Jump works just after leaving a ledge | 0.1 s coyote | |
| 7 | Forgiveness | Timing windows are graded, and the HUD shows a window while it is open | perfect / good / late | screenshot of the HUD mid-window |
| 8 | Animation | Wind-up and follow-through poses | 2-4 frames each | recording frames |
| 9 | Animation | Blends in and out; no pop in a frame-by-frame capture | 0.1 s | contact sheet |
| 10 | Animation | Feet don't slide; cycle speed follows ground speed | side view | side-camera recording |
| 11 | Animation | Body turns into the move, never snaps | < 0.1 s turn | |
| 12 | Sound | Layered: whoosh, body, impact | 3 layers | |
| 13 | Sound | At least 3 variants, random pitch | 0.95-1.05 | |
| 14 | Sound | No stock Roblox sound left in the move | 0 | grep `rbxasset://sounds` |
| 15 | Effects | Fade in and out; nothing pops or covers the screen | < 5% of screen | recording at game camera |
| 16 | Effects | Dust on start and on landing, scaled by speed | above half top fall speed | |
| 17 | Camera | Reacts before and during: FOV ease, shake along the travel direction | 0.2 s | |
| 18 | HUD | Cost, cooldown and any stacks or meter visible | always | |
| 19 | HUD | A refused press gets a flash and a sound | within 1 frame | |
| 20 | Combat | Hits freeze attacker and victim, scaled by damage, capped | 2-5 frames light, cap 12 | |
| 21 | Combat | I-frames front-loaded with a punishable tail; the server knows the window | first 25-50% | config + server code |
| 22 | Other screens | Another player sees the animation and effects, no teleporting | at 150 ms lag | Studio 2-player test + network simulator |
| 23 | Devices | Keyboard, gamepad (with rumble) and touch all work | all three | Device Simulator / Controller Emulator |
| 24 | Server | The server owns cooldowns and checks distance per move; no MoveRejected in normal play | config + lag allowance | console and MoveRejected log during the playtest |
| 25 | Proof | Unit tests for the maths, a measured playtest, a side-by-side clip against the reference | all three | committed files |

## How to run the review

1. Build every layer, not just motion. Missing sound or effects = FAIL, not "later".
2. Run `node tools/check.js` (lint, types, any Lune tests) and measure the move in a playtest:
   install a probe through `execute_luau` that records the body per frame (Heartbeat), drive the
   input, and read back the numbers this list asks for. The old movement matrix and the movement
   Lune tests were removed with the 26 Nov movement wipe; add tests for new movement maths as it is
   built (see the game's `HANDOVER.md`).
3. Record the move at the real game camera, plus the reference clip. Give both, the checklist and
   no code to a fresh reviewer agent; it scores every line. Fix every FAIL, then re-run.
4. Only then show Jay: a short clip, the scored checklist, and what was left out on purpose.
5. Any defect Jay finds first becomes a new line here so it can't recur.
