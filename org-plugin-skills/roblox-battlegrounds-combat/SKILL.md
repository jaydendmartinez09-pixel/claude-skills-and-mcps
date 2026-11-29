---
name: "roblox-battlegrounds-combat"
description: "Use when writing or changing combat code for Jay's Roblox battlegrounds game: moves, hitboxes, counter rules, state machine, networking, scaling meters, VFX hooks."
---

# Battlegrounds combat conventions

Source of truth for rules: the plan doc https://claude.ai/artifact/AphASc8UFEYnpDMkfiQtqo. Read its "Core combat rules" and "Characters and scaling" sections before changing game rules. If code and doc disagree, ask Jay which is right.

Setup and build route: https://claude.ai/artifact/YEaRpZPvkbH6NymtAFKSKA (Roblox Fighting Game: AI Toolkit and Build Route). Movement is Roblox default (reset Nov 26, 2026); no custom movement techs unless Jay asks. The project's CLAUDE.md is the current rule set and wins over this file.

## Authority

- Server decides every hit, damage, stun, knockback and meter gain. Client only predicts visuals (anim, wind-up VFX, local flash).
- Never trust client positions or hit claims. Client sends `Attack(moveId, aimDir, clientTime)`; server runs the hitbox.
- Lag compensation: server keeps ~0.25 s of HumanoidRootPart CFrame history per character and rewinds targets to the attacker's view time, clamped to a max rewind.
- Validate every remote: type, range, cooldown, current state, rate limit.

## Moves are data

One ModuleScript per move in `src/shared/Moves`: id, startup/active/recovery (seconds), damage, hitstun, knockback, flags {Physical, Unblockable, Undodgeable, Unparryable, Grab}, hitbox {shape, size, offset}, vfx key, flash color (Light white, Heavy red, Kick yellow), meter gains per character. No numbers hard-coded in systems.

## Counter rules

`CounterRules.resolve(attackFlags, defenderState) -> "Hit" | "Blocked" | "Parried" | "Dodged"` is a pure function with a Lune test for every cell of the doc's counter table. Add a test before adding any new flag.

## State machine

One server-owned state per character: Idle, Startup, Active, Recovery, Blocking, Parry, Dashing, Stunned, Grabbed, Ragdolled. Every action checks the transition table. Replicate state as an attribute for client anims.

## Hitboxes

- Fists/kicks: `workspace:GetPartBoundsInBox` with OverlapParams excluding the attacker; dedupe per target per swing.
- Fast moves (Speedster dash-through, leaps): shapecast/blockcast along the path so nothing tunnels.
- Hit timing comes from animation markers (Moon Animator / AnimationEvents), mirrored server-side by the move's own timers.

## Networking

All remotes defined in `src/shared/net.blink` (Blink). Unreliable channel for cosmetic broadcasts, reliable for hits and state.

## Scaling

ScalingService receives events (BlockedDamage, Parried, Dodged, DamageDealt, DamageTaken, MessUp). Meter per life, tiers 33/66/100 unlock moves. Every multiplier has a cap; Speedster's meter source is open since the movement techs that fed it are gone: use whatever CLAUDE.md says, and if it says nothing, ask Jay before building it. Whatever it is, the server verifies it (real distance, real hits), never raw input count.

## Effects

Client-only: flashes, camera shake, Arc effects, debris (VoxelDestruct). Server only sends the event. Clean up with Trove.

## Server Authority

If the project uses Roblox Server Authority: core logic in shared modules bound with `RunService:BindToSimulation()`, use `RobloxGlobals.time()` not tick/os.clock, inputs via InputActions, no Destroy/Parent changes inside bound functions, effects only in RenderStepped, look up AnimationTracks each frame with `GetTrackByAnimationId()`.