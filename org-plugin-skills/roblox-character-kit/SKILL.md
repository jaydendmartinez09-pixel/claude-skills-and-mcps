---
name: "roblox-character-kit"
description: "Use when Jay wants a new battlegrounds character, a new move, or a balance change: fill move data, hook scaling, add tests and dummies, playtest every counter case."
---

# Adding or tuning a character

Follow roblox-battlegrounds-combat for code conventions and roblox-studio-workflow for the test loop.

## Before writing code

1. Restate the move in one line per field: input key, what it does, flags (blockable? parryable? dodgeable? physical? grab?), what it beats, what beats it.
2. Check the plan doc's keymap for conflicts. Flag any clash to Jay before building.
3. Flag balance risks plainly (uncapped scaling, stacking multipliers, no counterplay). Jay wants honest pushback, not agreement.
4. Any unclear mechanic (e.g. what counts as a Speedster "mess up") gets one direct question before building.

## Build steps

1. Create move files in `src/shared/Moves/<Character>_<Move>.luau` with full data.
2. Register the kit in `src/shared/Characters/<Character>.luau`: base stats, can-block flag, moves by key, tier unlocks.
3. Add meter hooks: which events fill this character's meter and by how much; tier moves locked until reached.
4. Add Lune tests: counter cases for each new flag combo, meter math, caps.
5. Add or reuse a scripted dummy that blocks / parries / dashes so every counter case can be shown.
6. Animations: default R6 animations or existing R6 anims as placeholders (never `generate_animation`, it's R15 only); mark Hit markers. Final anims come from Moon Animator.
7. VFX: register a key; placeholder particles until Arc effects exist.

## Verify (required before saying done)

- Playtest each case: move hits idle dummy, vs block, vs parry, vs dash. Read the Output log; capture screenshots only for visual checks.
- Check output log is clean.
- Report a short table: case, expected, seen.

## Balance changes

Edit numbers in move data only. Note old value -> new value and the reason in the commit message.