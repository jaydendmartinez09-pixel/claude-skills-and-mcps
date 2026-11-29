export const meta = {
  name: 'roblox-movement-build',
  description: 'Build or change a movement tech in the Roblox place, gating every stage with checks (baseline, spec review, static checks, measured playtest, full regression, visual compare)',
  whenToUse: 'When Jay asks for a new movement tech, a change to an existing one (dash, slide, wall run, vault, swing...), or a full movement check-up. Pass args: { request: "<what to build or change>", place: "million darlosr", reference: "<kit clip name, video path or URL, optional>", maxFixRounds: 2 }. Leave request empty to only run the checks (no edits).',
  phases: [
    { title: 'Baseline', detail: 'read the movement scripts, syntax check, measure the noise floor' },
    { title: 'Spec', detail: 'write the spec with measurable acceptance checks' },
    { title: 'Spec review', detail: 'two reviewers look for conflicts and feel problems' },
    { title: 'Build', detail: 'edit the scripts, then static checks' },
    { title: 'Measure', detail: 'playtest the new tech against its acceptance checks' },
    { title: 'Regression', detail: 'run every existing tech on the test course' },
    { title: 'Look', detail: 'record it and compare with the reference' },
    { title: 'Cleanup', detail: 'stop the playtest and remove temporary things' },
  ],
}

// ---------------------------------------------------------------- inputs
const A = args || {}
const request = (A.request || '').trim()
const place = A.place || 'million darlosr'
const reference = (A.reference || '').trim()
const MAX_FIX = Number.isFinite(A.maxFixRounds) ? A.maxFixRounds : 2
const checkOnly = request === ''

// ---------------------------------------------------------------- shared rules
const STUDIO_RULES = `You are working on Jay's Roblox game through the Roblox Studio MCP tools (load them with
ToolSearch "roblox studio"). Load the roblox-studio-playbook skill first and follow it, plus the topic
skills that fit (roblox-animation, roblox-characters, roblox-camera, roblox-physics).
- Call list_roblox_studios and use the window whose place name contains "${place}". Never touch the
  "Movement system.rbxl" window except to read reference animations from it.
- Claude's movement files: StarterPlayerScripts.MovementClient, StarterPlayerScripts.LockedCamera,
  ServerScriptService.MovementServer, ServerScriptService.R6Appearance, ReplicatedStorage.MovementAnimations,
  ReplicatedStorage.MovementAssets, ReplicatedStorage.MovementState, Workspace.MovementTestCourse.
  Do NOT edit StarterCharacterScripts.R6LeanLook (Jay's own script, keep verbatim) or CombatClient/CombatServer.
- Never save, publish or upload anything (no save_place, no asset uploads). Jay saves himself.
- Keep the PC load light (it hard-resets under heavy load): videos at most 8 seconds, one ffmpeg at a time,
  no generate_* tools.
- Temporary files go in your scratchpad. Delete any .rbxmx you put in Studio's content folder.
- If you start a playtest, stop it before you finish (start_stop_play false).`

const COURSE = `Test course (Workspace.MovementTestCourse): WallLeft and WallRight (wall run / wall hop), WallSolo,
VaultLow (vault), StepBox, ClimbWall (climb, ledge hang, mantle), SwingBar1/SwingBar2 (tagged "SwingBar"),
LandingPad (high drop for hard landing). Place the character next to a part by setting the root CFrame on the
client before each test, wait 0.5 s for it to settle, then drive keys with user_keyboard_input.`

const PROBES = `Measurement probes (install with execute_luau in the playtest client, store results in _G):
1. State log: every change of the character attribute "MoveState" with a timestamp.
2. Body motion: per frame root position and velocity; jerk = (p3 - 2*p2 + p1).Magnitude. Skip frames where dt > 1/40.
3. Camera: per frame camera position relative to the root, camera turn angle, focus distance. Count spikes.
4. Invariants after a move ends (0.5 s after MoveState returns to Walk/Sprint/Air): no enabled LinearVelocity,
   AlignPosition or AlignOrientation left on the character, Humanoid.PlatformStand false, Humanoid.AutoRotate true
   (unless the locked camera owns it), every character part back in collision group "Default", no part anchored.
5. get_console_output: any error or warning from Claude's scripts (plugin noise like "Touched is not a valid
   member of Plugin" does not count).`

// ---------------------------------------------------------------- schemas
const STR_LIST = { type: 'array', items: { type: 'string' } }

const BASELINE = {
  type: 'object',
  properties: {
    studioId: { type: 'string' },
    placeName: { type: 'string' },
    states: { ...STR_LIST, description: 'every MoveState string the client can send' },
    modes: STR_LIST,
    keybinds: { type: 'array', items: { type: 'object', properties: { key: { type: 'string' }, action: { type: 'string' } }, required: ['key', 'action'] } },
    tunables: { type: 'array', items: { type: 'object', properties: { name: { type: 'string' }, value: { type: 'string' } }, required: ['name', 'value'] } },
    whitelistMissing: { ...STR_LIST, description: 'client states missing from the MovementServer whitelist' },
    syntaxOk: { type: 'boolean' },
    syntaxErrors: STR_LIST,
    noiseFloor: {
      type: 'object',
      description: 'measured while plain sprinting in a straight line and turning, 5 s',
      properties: {
        jerkP95: { type: 'number' }, jerkMax: { type: 'number' },
        camJumpP95: { type: 'number', description: 'studs per frame, camera position relative to root' },
        camTurnP95: { type: 'number', description: 'degrees per frame' },
      },
      required: ['jerkP95', 'jerkMax', 'camJumpP95', 'camTurnP95'],
    },
    consoleErrors: STR_LIST,
    notes: { type: 'string' },
  },
  required: ['studioId', 'placeName', 'states', 'modes', 'keybinds', 'tunables', 'whitelistMissing', 'syntaxOk', 'syntaxErrors', 'noiseFloor', 'consoleErrors', 'notes'],
}

const SPEC = {
  type: 'object',
  properties: {
    summary: { type: 'string' },
    states: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          name: { type: 'string' }, kind: { type: 'string', enum: ['new', 'changed'] },
          enter: { type: 'string' }, exit: { type: 'string' },
          mover: { type: 'string', description: 'LinearVelocity Plane/Vector, rigid Align hold, none...' },
          animation: { type: 'string', description: 'kit clip name, static pose, or procedural' },
          effects: { type: 'string' },
        },
        required: ['name', 'kind', 'enter', 'exit', 'mover', 'animation', 'effects'],
      },
    },
    inputs: { type: 'array', items: { type: 'object', properties: { key: { type: 'string' }, condition: { type: 'string' } }, required: ['key', 'condition'] } },
    tunables: { type: 'array', items: { type: 'object', properties: { name: { type: 'string' }, value: { type: 'string' }, why: { type: 'string' } }, required: ['name', 'value', 'why'] } },
    serverChanges: { type: 'string' },
    cameraNotes: { type: 'string' },
    interactions: { ...STR_LIST, description: 'how it behaves when chained with or interrupted by every existing mode' },
    acceptance: {
      type: 'array',
      description: 'measurable checks the playtest will run',
      items: {
        type: 'object',
        properties: {
          id: { type: 'string' }, check: { type: 'string' },
          measure: { type: 'string', description: 'how to measure it with the probes' },
          threshold: { type: 'string' },
        },
        required: ['id', 'check', 'measure', 'threshold'],
      },
    },
    testSetup: { type: 'string', description: 'where to stand and which keys to press' },
  },
  required: ['summary', 'states', 'inputs', 'tunables', 'serverChanges', 'cameraNotes', 'interactions', 'acceptance', 'testSetup'],
}

const REVIEW = {
  type: 'object',
  properties: {
    blocking: { type: 'array', items: { type: 'object', properties: { issue: { type: 'string' }, fix: { type: 'string' } }, required: ['issue', 'fix'] } },
    suggestions: STR_LIST,
  },
  required: ['blocking', 'suggestions'],
}

const BUILD = {
  type: 'object',
  properties: {
    changes: { type: 'array', items: { type: 'object', properties: { script: { type: 'string' }, what: { type: 'string' } }, required: ['script', 'what'] } },
    syntaxOk: { type: 'boolean', description: 'luau-analyze shows no SyntaxError on every edited script' },
    syntaxErrors: STR_LIST,
    whitelistMissing: { ...STR_LIST, description: 'states the client sends that MovementServer does not whitelist' },
    editsLanded: { type: 'boolean', description: 'script_grep proves every replaced old string is gone and every new string is present' },
    tunablesInConstants: { type: 'boolean', description: 'new numbers live in the tuning block at the top, not inline' },
    notes: { type: 'string' },
  },
  required: ['changes', 'syntaxOk', 'syntaxErrors', 'whitelistMissing', 'editsLanded', 'tunablesInConstants', 'notes'],
}

const CHECKS = {
  type: 'object',
  properties: {
    pass: { type: 'boolean' },
    results: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          id: { type: 'string' }, pass: { type: 'boolean' },
          value: { type: 'string', description: 'what was measured' },
          expected: { type: 'string' }, evidence: { type: 'string' },
        },
        required: ['id', 'pass', 'value', 'expected', 'evidence'],
      },
    },
    consoleErrors: STR_LIST,
    files: { ...STR_LIST, description: 'absolute paths of recordings or contact sheets made' },
    notes: { type: 'string' },
  },
  required: ['pass', 'results', 'consoleErrors', 'files', 'notes'],
}

const VERDICT = {
  type: 'object',
  properties: {
    pass: { type: 'boolean' },
    issues: { type: 'array', items: { type: 'object', properties: { issue: { type: 'string' }, fix: { type: 'string' } }, required: ['issue', 'fix'] } },
    notes: { type: 'string' },
  },
  required: ['pass', 'issues', 'notes'],
}

const CLEANUP = {
  type: 'object',
  properties: {
    studioMode: { type: 'string', description: 'Edit / Play after cleanup' },
    removed: STR_LIST,
    leftOver: STR_LIST,
  },
  required: ['studioMode', 'removed', 'leftOver'],
}

// ---------------------------------------------------------------- stage 1: baseline
phase('Baseline')
const base = await agent(
  `${STUDIO_RULES}\n\nStage 1 — Baseline. Nothing gets edited in this stage.
1. If Studio is in Play mode, stop the playtest.
2. script_read MovementClient, MovementServer and LockedCamera in full. List every MoveState string the client
   sends, every mode, every key binding and every tuning constant. Compare the client states with the server's
   STATES whitelist.
3. Copy each script's source to a .lua file in your scratchpad and run
   "C:\\Users\\Jayden . M\\RobloxDev\\tools\\luau\\luau-analyze.exe" on it. Report only SyntaxError lines
   (it does not know Roblox globals, so ignore unknown-global warnings).
4. Start a playtest, install the probes below, sprint in a straight line for 2 s and then turn left and right
   with the mouse for 3 s. Record the 95th percentile and max of jerk, camera jump and camera turn. This is the
   noise floor later checks are compared against. Collect console errors. Stop the playtest.

${PROBES}`,
  { label: 'baseline', phase: 'Baseline', schema: BASELINE },
)
if (!base) return { error: 'Baseline stage failed (is Studio open with the place?)' }
log(`Baseline: ${base.states.length} states, syntax ${base.syntaxOk ? 'ok' : 'BROKEN'}, whitelist gaps ${base.whitelistMissing.length}`)

const BASE_INFO = `Studio id: ${base.studioId}.
Current states: ${base.states.join(', ')}.
Modes: ${base.modes.join(', ')}.
Keys: ${base.keybinds.map((k) => `${k.key}=${k.action}`).join(', ')}.
Noise floor while sprinting: jerk p95 ${base.noiseFloor.jerkP95}, max ${base.noiseFloor.jerkMax}; camera jump p95 ${base.noiseFloor.camJumpP95}; camera turn p95 ${base.noiseFloor.camTurnP95}.`

// ---------------------------------------------------------------- stage 2/3: spec + review
let spec = null
if (!checkOnly) {
  phase('Spec')
  const specPrompt = (extra) => `${STUDIO_RULES}\n\n${BASE_INFO}\n\nStage 2 — Spec. Do not edit anything.
Jay's request: "${request}"
${reference ? `Reference to match: ${reference}` : 'No reference given; match the feel of the existing kit animations.'}
Read MovementClient and the kit clips in ReplicatedStorage.MovementAnimations. Write a spec that fits the
existing system: reuse its mode machine, setMover, CLIP_STATES / STATIC_POSES, effects and the MovementState
remote. Every acceptance check must be measurable with the probes, with a number threshold (speeds, durations,
heights, angles, state order). Always include these acceptance checks as well:
- "enters": the new state appears in the MoveState log after the input.
- "exits": it returns to Walk/Sprint/Air within the stated time and the invariants hold afterwards.
- "smooth": jerk during the move stays under 3x the noise floor max except on the entry frame.
- "camera": no camera jump or turn spike above 2x the noise floor p95 caused by the move.
- "chains": it can be entered from and left into the neighbouring moves listed in interactions.
${PROBES}
${COURSE}${extra || ''}`
  spec = await agent(specPrompt(''), { label: 'spec', phase: 'Spec', schema: SPEC })
  if (!spec) return { error: 'Spec stage failed', baseline: base }

  phase('Spec review')
  const LENSES = [
    { key: 'conflicts', focus: 'Conflicts with the existing system: key bindings already used, state names that clash, modes that can be active at the same time, server whitelist, the locked camera (AutoRotate, CameraOffset), the R6LeanLook script stacking on RootJoint, collision groups, what happens on respawn or death mid-move.' },
    { key: 'feel', focus: 'Game feel and the reference: speed, timing and animation choices compared with the existing techs and the reference, whether the acceptance thresholds would actually catch a move that feels bad, missing checks.' },
  ]
  const reviews = await parallel(LENSES.map((l) => () => agent(
    `${STUDIO_RULES}\n\n${BASE_INFO}\n\nStage 3 — Spec review (${l.key}). Read-only.\nJay's request: "${request}"\n` +
    `Spec:\n${JSON.stringify(spec, null, 2)}\n\nRead MovementClient as needed and review the spec for: ${l.focus}\n` +
    `Only list blocking issues that would make the build wrong or the checks useless.`,
    { label: `review:${l.key}`, phase: 'Spec review', schema: REVIEW },
  )))
  const blocking = reviews.filter(Boolean).flatMap((r) => r.blocking)
  if (blocking.length) {
    log(`Spec review: ${blocking.length} blocking issue(s), revising the spec once`)
    const revised = await agent(
      specPrompt(`\n\nYour previous spec:\n${JSON.stringify(spec, null, 2)}\n\nReviewers found these blocking issues; fix every one:\n${blocking.map((b) => `- ${b.issue} -> ${b.fix}`).join('\n')}`),
      { label: 'spec:revise', phase: 'Spec', schema: SPEC },
    )
    if (revised) spec = revised
  } else {
    log('Spec review: no blocking issues')
  }
}

// ---------------------------------------------------------------- stage 4: build + static gate
const buildPrompt = (failures) => `${STUDIO_RULES}\n\n${BASE_INFO}\n\nStage 4 — Build.
Jay's request: "${request}"
Spec:\n${JSON.stringify(spec, null, 2)}
${failures ? `\nThis is a FIX round. These checks failed:\n${failures}\nFix the root cause in the scripts. Do not loosen thresholds, change the acceptance checks or the probes, or special-case the test course.\n` : ''}
Rules:
- Stop the playtest first if Studio is in Play mode.
- Edit with multi_edit using exact old strings. Never use replace_all. After editing, script_grep proves every old
  string is gone and every new string is present.
- New numbers go in the tuning block at the top of MovementClient.
- Add every new state string to the STATES whitelist in MovementServer.
- Syntax-check every edited script with luau-analyze (copy the source to your scratchpad first); fix any SyntaxError.
- Edit only the files the spec needs. Leave Studio in Edit mode.`

let build = null
if (!checkOnly) {
  phase('Build')
  build = await agent(buildPrompt(null), { label: 'build', phase: 'Build', schema: BUILD })
  if (!build) return { error: 'Build stage failed', baseline: base, spec }
}

const staticFailures = (b) => {
  if (!b) return ['build agent returned nothing']
  const f = []
  if (!b.syntaxOk) f.push(`static: syntax errors: ${b.syntaxErrors.join('; ')}`)
  if (b.whitelistMissing.length) f.push(`static: server whitelist missing ${b.whitelistMissing.join(', ')}`)
  if (!b.editsLanded) f.push('static: some edits did not land (script_grep still finds old strings or misses new ones)')
  if (!b.tunablesInConstants) f.push('static: new numbers are inline instead of in the tuning block')
  return f
}

// ---------------------------------------------------------------- stage 5-7: measured checks
const TECHS = `Every existing tech must still work. Run each one at least once and check that the expected state shows up
in the MoveState log and that it returns cleanly (invariants hold):
- Auto sprint: hold W 1.5 s -> Sprint, speed near SPRINT_SPEED.
- Q dash on the ground -> DashF (also try A+Q -> DashL, D+Q -> DashR, S+Q -> DashB), back to Sprint/Walk.
- C while sprinting -> Slide, then back to Sprint/Walk.
- Space twice -> double jump (Flip or Leap state), Q in the air -> AirDash.
- Jump next to WallLeft / WallRight while running along it -> WallRunL / WallRunR; Space during it -> WallHopL/R.
- Run into ClimbWall -> Climb, reach the top -> Hang and/or Mantle, ends standing on top.
- Run at VaultLow -> Vault1/2/3, ends past the box.
- Jump into SwingBar1 -> Swing, Space to release, carries forward.
- Drop onto LandingPad from high up -> Land.
- Ctrl toggles the locked camera and zoom never goes past 15.
Also check that no move leaves the character stuck (moving less than 1 stud in 2 s while W is held) and that no
camera spike above 2x the noise floor p95 happens outside of moves that tilt the body on purpose.`

const runMeasure = (round) => agent(
  `${STUDIO_RULES}\n\n${BASE_INFO}\n\nStage 5 — Measure the new tech (round ${round}). Do not edit scripts.
Spec:\n${JSON.stringify(spec, null, 2)}\n
Start a playtest, install the probes, then follow the spec's testSetup and run every acceptance check at least
3 times. A check passes only if it passes every time. Report each acceptance id with the measured value.
Add a result "console" that fails if any error from Claude's scripts showed up. Stop the playtest at the end.
${PROBES}
${COURSE}`,
  { label: `measure:r${round}`, phase: 'Measure', schema: CHECKS },
)

const runRegression = (round) => agent(
  `${STUDIO_RULES}\n\n${BASE_INFO}\n\nStage 6 — Regression (round ${round}). Do not edit scripts.
Start a playtest, install the probes and run the full tech list. One result per tech (id = tech name) plus
"stuck", "camera" and "console". Stop the playtest at the end.
${TECHS}
${PROBES}
${COURSE}`,
  { label: `regression:r${round}`, phase: 'Regression', schema: CHECKS },
)

const wantLook = !checkOnly || reference !== ''
const runLook = async (round) => {
  const rec = await agent(
    `${STUDIO_RULES}\n\n${BASE_INFO}\n\nStage 7a — Record (round ${round}). Do not edit scripts.
${spec ? `Record the new tech from the spec:\n${JSON.stringify(spec, null, 2)}` : `Record the techs that match this reference: ${reference}`}
Start a playtest and use a side-view camera (BindToRenderStep at Last + 5, beside the root). Record it twice with
video_capture (each at most 8 s): once from the side, once from the normal locked camera. Check the duration with
ffprobe and re-record if it came out about 1 s long. Make an ffmpeg contact sheet of each
(fps=10, crop to the character, scale=220:-1, tile=8x3) in your scratchpad. Stop the playtest.
${reference ? `Also prepare the reference: if it is a kit clip name, pose a copy of the R6 rig through the clip and
make a contact sheet of it; if it is a video file or URL, pull about 8 evenly spaced frames into a contact sheet.` : ''}
Return the absolute paths of every contact sheet in files (reference sheet last, if any). Set pass true if
the recordings were made.`,
    { label: `record:r${round}`, phase: 'Look', schema: CHECKS },
  )
  if (!rec || !rec.files.length) return { pass: false, results: [{ id: 'look', pass: false, value: 'no recording', expected: 'contact sheets', evidence: rec ? rec.notes : 'record agent failed' }], consoleErrors: [], files: [], notes: '' }
  const judge = await agent(
    `Stage 7b — Judge the look. You did not build this; be strict but fair. Read these contact sheets with the Read
tool:\n${rec.files.join('\n')}\n
${spec ? `What it should look like (spec): ${spec.summary}\nStates: ${spec.states.map((s) => `${s.name}: ${s.animation}`).join('; ')}` : ''}
${reference ? `Reference: ${reference} (its contact sheet is the last file, if one was made).` : ''}
Look for: limbs clipping through the body, poses that snap between frames, the body tilting or hunching the wrong
way, sliding feet, the character floating or sinking into the floor, the camera cutting through walls, and how close
it is to the reference. Pass only if nothing would look broken to a player.`,
    { label: `judge:r${round}`, phase: 'Look', schema: VERDICT },
  )
  if (!judge) return { pass: false, results: [{ id: 'look', pass: false, value: 'judge failed', expected: 'verdict', evidence: '' }], consoleErrors: [], files: rec.files, notes: '' }
  return {
    pass: judge.pass,
    results: judge.issues.length
      ? judge.issues.map((i, n) => ({ id: `look:${n + 1}`, pass: false, value: i.issue, expected: 'looks right', evidence: `suggested fix: ${i.fix}` }))
      : [{ id: 'look', pass: true, value: judge.notes, expected: 'looks right', evidence: rec.files.join(', ') }],
    consoleErrors: [],
    files: rec.files,
    notes: judge.notes,
  }
}

const failed = (r, stage) => {
  if (!r) return [`${stage}: the check agent returned nothing`]
  const f = r.results.filter((x) => !x.pass).map((x) => `${stage}: ${x.id} measured ${x.value}, expected ${x.expected} (${x.evidence})`)
  if (!r.pass && !f.length) f.push(`${stage}: failed (${r.notes})`)
  return f
}

// Run the gates in order and stop at the first stage that fails, so a broken build
// never wastes a regression run.
const history = []
const runGates = async (round) => {
  const out = { round, static: [], measure: null, regression: null, look: null, failures: [] }
  if (!checkOnly) {
    out.static = staticFailures(build)
    if (out.static.length) { out.failures = out.static; return out }
    phase('Measure')
    out.measure = await runMeasure(round)
    out.failures = failed(out.measure, 'measure')
    if (out.failures.length) return out
  }
  phase('Regression')
  out.regression = await runRegression(round)
  out.failures = failed(out.regression, 'regression')
  if (out.failures.length) return out
  if (wantLook) {
    phase('Look')
    out.look = await runLook(round)
    out.failures = failed(out.look, 'look')
  }
  return out
}

let round = 0
let gates = await runGates(round)
history.push(gates)
while (gates.failures.length && !checkOnly && round < MAX_FIX) {
  round++
  log(`Round ${round}: fixing ${gates.failures.length} failed check(s)`)
  phase('Build')
  build = await agent(buildPrompt(gates.failures.map((f) => `- ${f}`).join('\n')), { label: `fix:r${round}`, phase: 'Build', schema: BUILD })
  gates = await runGates(round)
  history.push(gates)
}
if (gates.failures.length) {
  log(checkOnly
    ? `Check-only run: ${gates.failures.length} check(s) failed, nothing was edited`
    : `Stopped after ${round} fix round(s) with ${gates.failures.length} check(s) still failing`)
} else {
  log(`All gates passed${round ? ` after ${round} fix round(s)` : ''}`)
}

// ---------------------------------------------------------------- stage 8: cleanup
phase('Cleanup')
const cleanup = await agent(
  `${STUDIO_RULES}\n\nStudio id: ${base.studioId}.\nStage 8 — Cleanup. Make sure Studio is back in Edit mode (stop any playtest),
that no test rig, probe part or temporary instance from this run is left in Workspace or ReplicatedStorage, and that no
.rbxmx from this run is left in Studio's content folder (%LOCALAPPDATA%\\Roblox\\Versions\\<version>\\content\\).
Do not delete contact sheets in the scratchpad or anything in MovementTestCourse. Do not save the place.`,
  { label: 'cleanup', phase: 'Cleanup', schema: CLEANUP, effort: 'low' },
)

return {
  request: request || '(check-only run)',
  passed: gates.failures.length === 0,
  fixRounds: round,
  stillFailing: gates.failures,
  spec: spec ? { summary: spec.summary, states: spec.states.map((s) => s.name), inputs: spec.inputs, tunables: spec.tunables } : null,
  changes: build ? build.changes : [],
  baseline: { syntaxOk: base.syntaxOk, whitelistMissing: base.whitelistMissing, noiseFloor: base.noiseFloor, consoleErrors: base.consoleErrors },
  rounds: history.map((h) => ({
    round: h.round,
    failures: h.failures,
    measure: h.measure ? h.measure.results : null,
    regression: h.regression ? h.regression.results : null,
    look: h.look ? h.look.results : null,
    files: [h.measure, h.regression, h.look].filter(Boolean).flatMap((r) => r.files),
  })),
  cleanup,
  unsaved: 'Nothing was saved in Studio; Jay saves the place himself.',
}
