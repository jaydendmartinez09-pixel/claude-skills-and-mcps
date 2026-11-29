---
name: roblox-studio-playbook
description: Use for any hands-on Roblox Studio work through the Studio MCP (execute_luau, multi_edit, playtests, video_capture) - editing scripts, moving instances between Studio windows, procedural or keyframe character animation without uploading assets, scripted moves that glitch, and verifying gameplay by measurement instead of eyeballing. Load alongside the topic skill (roblox-animation, roblox-camera, roblox-characters...).
---

# Roblox Studio playbook (hard-won, from real sessions)

Practical rules for driving Roblox Studio through its MCP server. Topic knowledge lives in the
other `roblox-*` skills; this one is about *how to work* so changes land and are proven.

## 0. Before touching anything
- `list_roblox_studios` first; several windows are often open. Pass the right `studio_id` on every
  call and confirm by place name.
- Check `get_studio_state`. The user often leaves Studio in **Play** mode: Edit-datamodel tools
  fail with "Edit datamodel is not available in Play mode". Stop the playtest
  (`start_stop_play false`) before edits, and say so.
- Load the official skills Studio ships (`list_roblox_skills`) when the task touches their area
  (Open Cloud, permissions, perf profiling, unit tests).
- Read before writing: `script_grep` for the names you will touch, then `script_read` the hits.
  Other sessions may have added systems (e.g. a combat client) that share keys or poses.

## 1. Editing scripts safely
- **million darlosr is file-based now (26 Nov 2026).** Studio Script Sync mirrors its scripts
  two-way into the git repo `C:\Users\Jayden . M\RobloxDev\Will Power\src` (roots: Shared,
  ServerScriptService, StarterPlayerScripts, StarterCharacterScripts, CombatConfig,
  CombatAnimations, MomentumMathSpec). Read, grep and edit those files with the normal file
  tools: saving a file changes the script in Studio at once (Edit datamodel; restart a running
  playtest to pick it up). **The files are live - never use them for experiments.** Gate every
  change with `node tools/check.js` (~3 s: Selene, luau-lsp against a known-errors baseline, Lune
  unit tests) and commit. Read `CLAUDE.md`, `PROGRESS.md` (the running log), `HANDOVER.md` and
  `PLACEHOLDERS.md` in that repo first (`RobloxDev\million-darlosr` is a link to the same folder).
- **Script Sync can be OFF** (after a Studio restart it may wait on a conflict dialog, or not resume).
  Then edits on disk never reach Studio, Studio's newer scripts never reach disk, and the next sync or
  checkout overwrites one side. Before editing, compare: fingerprint every script in Studio with
  `execute_luau` (adler-32 of `Source` with `\r` stripped, one `Path|bytes|hash` line each) and run
  `node tools/compare-studio.js <that list>`. Studio newer = pull those scripts down first.
- (Removed 26 Nov 2026 with the old movement system; git tag `before-movement-wipe` has it.)
  Movement checks: `StarterPlayerScripts.DevTools.MovementMatrix` ran 22 moves in one playtest
  (`start()` then `result(40)` from the Client datamodel; a run takes ~60 s, longer than one MCP
  call). It drives input through the Studio-only `PlayerScripts.MoveTestHook`.
- Other places / non-synced scripts: `multi_edit` with exact `old_string`s. **`replace_all: true`
  can silently apply zero replacements** — after any edit, `script_grep` for the old text to prove
  it is gone.
- Opening Studio with computer use (`open_application`) starts a SECOND empty Studio; close that
  one with its own title-bar X (force-killing processes is blocked). Studio file dialogs only
  accept typing in the name box: navigate by double-clicking folders.
- `execute_luau` output is expensive: return summaries, not dumps. If a big result is needed on
  disk, pull it out of the session's `.jsonl` transcript with node instead of retyping it.
- For whole-file rewrites or very large sources, avoid pasting twice: write the file locally,
  wrap it in an `.rbxmx` (see §2) and set it with
  `ScriptEditorService:UpdateSourceAsync(script, function() return src end)`.
- Syntax-check Luau locally before pushing:
  `C:\Users\Jayden . M\RobloxDev\tools\luau\luau-analyze.exe file.lua` and look only for
  `SyntaxError` lines (it doesn't know Roblox globals, so ignore unknown-global warnings).

## 2. Moving data/instances between Studio windows or from disk
- `game:GetObjects("rbxasset://name.rbxmx")` loads a model file from Studio's **content** folder
  (`%LOCALAPPDATA%\Roblox\Versions\<version>\content\`). Write the `.rbxmx` there, load it in
  `execute_luau`, then delete the file. Works where `InsertService:LoadLocalAsset` is blocked.
- rbxmx basics: `<roblox version="4"><Item class="..." referent="RBX1"><Properties>...`.
  Enum properties are `<token>` with the numeric Value (e.g. PoseEasingStyle Linear=0,
  AnimationPriority Action=2). Script source: `<ProtectedString name="Source"><![CDATA[...]]>`.
- `HttpService` to `http://localhost:<port>` works from some places but each place has its own
  MCP **HTTP allowlist**; a published place usually blocks localhost. Use the content-folder trick
  instead of asking the user to change settings.
- Serialise in the source window with `execute_luau` (JSON, rounded numbers, one request per item
  — posts over 1024 KB are refused), then rebuild on the other side.

## 3. Assets and permissions
- Assets made through MCP (e.g. `generate_animation`) are owned by the account signed into
  Studio. If the place belongs to a different account, playback fails with "experience doesn't
  have access permission". Don't rely on uploads; play keyframes procedurally (§4).
- Studio scripts can't change game settings like avatar type (`GameSettingsAvatar` needs
  RobloxScript). Force R6 with an R6 `StarterPlayer.StarterCharacter`
  (`Players:CreateHumanoidModelFromDescription(desc, Enum.HumanoidRigType.R6)`) plus a server
  script that `ApplyDescription`s each player's own avatar onto it.

## 4. Animation without uploads
- Drive joints by writing `Motor6D.Transform` in `RunService.PreSimulation` (runs after the
  Animator, before physics). Blend: `motor.Transform = motor.Transform:Lerp(target, weight)`.
  Remember what you wrote; if the Animator didn't overwrite it next frame, treat the base as
  identity so poses don't stick when fading out.
- **Play KeyframeSequences directly**: per joint, collect (keyframe.Time, pose.CFrame); map pose
  names to joints by Part1 (R6: Torso→RootJoint, Head→Neck, Right Arm→Right Shoulder, ...);
  lerp between neighbours (check `Pose.EasingStyle` — note PoseEasingDirection In/Out are
  reversed vs TweenService). Exact, no asset needed, works for every viewer.
- Animate *everyone* on every client (iterate `Players:GetPlayers()`), and replicate only a
  short state string per player (RemoteEvent → server validates against a whitelist → character
  attribute). Client-side Transform/C0 changes never replicate on their own.
- R6 joint axes (Transform space): limbs swing about their joint Z
  (`R: Angles(-out,0,+fwd)`, `L: Angles(-out,0,-fwd)`); RootJoint: +X = lean forward,
  +Y = roll head toward the left, Z = yaw, translation (0,0,-d) lowers the body.
- Matching a reference video: pull frames at full quality, measure limb angles per drawing
  relative to vertical, convert to joint angles (add the body lean), then **measure back** from
  the posed rig. Other scripts that change `RootJoint.C0` (lean scripts) stack on top — measure
  the real torso angle in game and compensate.
- Smooth cyclic poses: Catmull-Rom through the keyposes (not smoothstep, which stops at each pose).

## 5. Scripted moves (vault, mantle, ledge hang, bar swing)
- Never teleport the root each frame with `root.CFrame =` in PreSimulation — gravity and
  collisions shove it back and it glitches. Use rigid `AlignPosition` + `AlignOrientation`
  (OneAttachment, `RigidityEnabled = true`) driven to the path point each frame, with
  `Humanoid.PlatformStand = true`.
- Let the body pass through the edge it climbs: register a collision group once in Edit
  (`PhysicsService:RegisterCollisionGroup`, set non-collidable with Default) and switch the
  character's parts into it only during the move.
- Velocity-driven moves (dash, slide, wall run): `LinearVelocity` (Plane mode keeps gravity).
- While a move orients the body, set `Humanoid.AutoRotate = false`, or camera-relative rotation
  fights it every frame (visible jitter, worst with shoulder cameras).

## 6. Cameras
- Set custom `Humanoid.CameraOffset` in a RenderStep bound **before** `Enum.RenderPriority.Camera`
  (setting it after makes the shoulder offset a frame late = jitter on fast turns).
- Read the player's chosen zoom from the camera controller
  (`require(PlayerModule):GetCameras().activeCameraController:GetCameraToSubjectDistance()`),
  not the actual camera distance, or the wall pull-in and your offset feed back and wobble.
- The camera follow point is `root.CFrame * (0,1.5,0)` rotated with the root; when the root tilts
  (swings, flips), counter it: `offset = root.CFrame:VectorToObjectSpace(UP*1.5 + shift) - UP*1.5`.

## 7. Prove it works (measure, don't eyeball)
- Playtest via `start_stop_play`, wait for the character, then install probes in `execute_luau`
  that store results in `_G` (each call is a fresh chunk): state-change logs, per-frame body
  jerk `(p3 - 2p2 + p1).Magnitude`, camera spikes (camera-relative position jump, turn angle,
  focus distance), per-frame limb angle steps. Ignore frames where dt > 1/40 (capture hitches).
- Drive input with `user_keyboard_input` (keyDown/wait/keyUp sequences). Scripted
  `humanoid:Move()` is overwritten by the PlayerModule unless controls are disabled.
- Side-view footage: bind a RenderStep at `Last + 5` that sets `camera.CFrame` beside the root;
  switch to free/MovementRelative rotation so the body faces where it runs.
- `video_capture` stops at ~30 s per recording and drops the game to ~30 fps while it runs (a
  free low-fps test: timing windows within one frame of their edge can fail). For a longer
  sequence, record it in parts. If the display sleeps Studio stops rendering: wake it first.
  Use Windows paths (`C:\\...`) for ffmpeg output from Git Bash, or files land nowhere.
- `video_capture` start → actions → stop; then ffmpeg contact sheets
  (`fps=10,crop=...,scale=220:-1,tile=8x3`) and read the PNG. Captures sometimes come out ~1 s
  long — check the duration with ffprobe and re-record.
- Always check `get_console_output` for errors from your scripts (plugin noise like
  "Touched is not a valid member of Plugin" is unrelated).
- Stop the playtest when done and remove temporary files, test rigs, local servers.

## 8. Reference material on this PC
- `C:\Users\Jayden . M\RobloxDev\references\` — cloned skill packs (nonlooped roblox-suite,
  roblox-brain, dig1t, gamedev-skills), awesome-roblox list, RbxUtil (Trove, Signal, Promise,
  Component...), ProfileStore (player saves), 00826/cc (humanoidless character controller).
- `C:\Users\Jayden . M\RobloxDev\PLAN.md` — why each skill was chosen.
- `C:\Users\Jayden . M\RobloxDev\MOVEMENT-WORKFLOW.md` — the stage-by-stage checks for movement work;
  the saved `roblox-movement-build` workflow runs them. Follow the same gates when doing movement work by hand.

## Studio vs disk (27 Nov 2026)
- Before editing synced files, prove disk = Studio. Script Sync pauses after a Studio restart (Explorer >
  right-click > Script Sync shows "Resume Sync"), and other chats edit Studio directly, so Studio can be
  ahead: on 27 Nov 9 scripts were newer in Studio, and a disk edit would have overwritten them. Compare
  fingerprints (`tools/compare-studio.js` in the Will Power repo), then Resume Sync > "Keep Studio
  version" (the dialog lists every file it changes) before editing on disk. Also check that a module isn't
  overridden later in the same file (MovePoses reassigns `POSES.DashForward.keys` near the bottom).
- `execute_luau` resets any CameraType change it makes, and scripts it creates during a playtest don't run,
  so a scripted side camera for recordings doesn't work that way.
