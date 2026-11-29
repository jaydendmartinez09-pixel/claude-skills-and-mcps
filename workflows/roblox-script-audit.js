export const meta = {
  name: 'roblox-script-audit',
  description: 'Audit every script in an open Roblox Studio place (security, performance/leaks, correctness) and verify each finding',
  whenToUse: 'Before publishing a Roblox place, or when the user asks to review/audit/clean up the scripts in Studio. Pass args: { place: "<part of the Studio window name>" }.',
  phases: [
    { title: 'Inventory', detail: 'list every script in the place through the Studio MCP' },
    { title: 'Review', detail: 'one reviewer per dimension reads all scripts' },
    { title: 'Verify', detail: 'a skeptic tries to refute each finding' },
  ],
}

const place = (args && args.place) || ''

const STUDIO_RULES = `Work through the Roblox Studio MCP tools (load them with ToolSearch: "roblox studio").
Call list_roblox_studios first and pick the window whose name contains "${place}" (or the only
place that is not "Movement system.rbxl" if that is empty). Use datamodel_type "Edit".
If Studio is in Play mode, read scripts with script_read anyway (it works in either mode) but do
NOT stop the playtest or edit anything — this audit is read-only.
Ignore Roblox's own scripts (PlayerModule, Animate, RbxCharacterSounds, Health) and plugin noise.`

const INVENTORY = {
  type: 'object',
  properties: {
    studioId: { type: 'string' },
    placeName: { type: 'string' },
    scripts: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          path: { type: 'string', description: 'dot path, e.g. game.ServerScriptService.MovementServer' },
          className: { type: 'string' },
          purpose: { type: 'string', description: 'one line: what it does' },
        },
        required: ['path', 'className', 'purpose'],
      },
    },
  },
  required: ['studioId', 'placeName', 'scripts'],
}

const FINDINGS = {
  type: 'object',
  properties: {
    findings: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          script: { type: 'string' },
          line: { type: 'number' },
          title: { type: 'string' },
          severity: { type: 'string', enum: ['high', 'medium', 'low'] },
          scenario: { type: 'string', description: 'concrete inputs/state that make it go wrong, and what happens' },
          fix: { type: 'string' },
        },
        required: ['script', 'line', 'title', 'severity', 'scenario', 'fix'],
      },
    },
  },
  required: ['findings'],
}

const VERDICT = {
  type: 'object',
  properties: {
    refuted: { type: 'boolean' },
    reason: { type: 'string' },
  },
  required: ['refuted', 'reason'],
}

const DIMENSIONS = [
  {
    key: 'security',
    focus: `Security and server authority: RemoteEvents/RemoteFunctions that trust client values,
missing type/range validation, missing rate limits, client-decided damage/currency/items,
anything an exploiter could abuse. Use the roblox-security and roblox-networking skills.`,
  },
  {
    key: 'performance',
    focus: `Performance and leaks: connections never disconnected (especially on respawn or player
leave), per-frame work that allocates heavily or scans the whole workspace, instances created
every frame, tables keyed by players/characters that are never cleared, wait()/polling loops.
Use the roblox-performance and luau-roblox-optimizer skills.`,
  },
  {
    key: 'correctness',
    focus: `Correctness and lifecycle: logic bugs, nil indexing, races on CharacterAdded/respawn,
state that is not reset, physics constraints left enabled, animations or poses that stick,
code paths that can never run, mismatched names between client and server (remote names,
state strings, attributes). Use the luau-best-practices and roblox-characters skills.`,
  },
]

phase('Inventory')
const inventory = await agent(
  `${STUDIO_RULES}\n\nList every script (Script, LocalScript, ModuleScript) the place's own developers wrote,
using search_game_tree with instance_type "LuaSourceContainer" and max_depth 10. For each one, read
just enough to describe its purpose in one line.`,
  { label: 'inventory', phase: 'Inventory', schema: INVENTORY },
)
if (!inventory || !inventory.scripts.length) {
  return { error: 'Could not list any scripts (is the right Studio window open?)', inventory }
}
log(`${inventory.scripts.length} scripts in ${inventory.placeName}`)

const scriptList = inventory.scripts.map((s) => `- ${s.path} (${s.className}): ${s.purpose}`).join('\n')
const MAX_VERIFY = 6

const results = await pipeline(
  DIMENSIONS,
  (d) => agent(
    `${STUDIO_RULES}\nStudio id: ${inventory.studioId}.\n\nScripts in the place:\n${scriptList}\n\n` +
    `Read every script above in full with script_read and review it for:\n${d.focus}\n\n` +
    `Report only real problems with a concrete failure scenario and the exact line. No style nits.`,
    { label: `review:${d.key}`, phase: 'Review', schema: FINDINGS },
  ),
  (review, d) => {
    const findings = (review && review.findings) || []
    const order = { high: 0, medium: 1, low: 2 }
    const sorted = findings.slice().sort((a, b) => order[a.severity] - order[b.severity])
    if (sorted.length > MAX_VERIFY) log(`${d.key}: verifying top ${MAX_VERIFY} of ${sorted.length} findings; ${sorted.length - MAX_VERIFY} lower-severity ones reported unverified`)
    const toVerify = sorted.slice(0, MAX_VERIFY)
    return parallel(toVerify.map((f) => () =>
      agent(
        `${STUDIO_RULES}\nStudio id: ${inventory.studioId}.\n\nA reviewer claims this ${d.key} problem:\n` +
        `${f.script} line ${f.line}: ${f.title}\nScenario: ${f.scenario}\n\n` +
        `Read the script (and anything it talks to) and try to REFUTE the claim. It is refuted if the ` +
        `scenario cannot happen, is already handled elsewhere, or the line is wrong. Default to refuted=true if uncertain.`,
        { label: `verify:${d.key}`, phase: 'Verify', schema: VERDICT },
      ).then((v) => ({ ...f, dimension: d.key, verdict: v })),
    )).then((verified) => ({
      dimension: d.key,
      verified: verified.filter(Boolean),
      unverified: sorted.slice(MAX_VERIFY).map((f) => ({ ...f, dimension: d.key })),
    }))
  },
)

const confirmed = []
const refuted = []
const unverified = []
for (const r of results.filter(Boolean)) {
  for (const f of r.verified) (f.verdict && !f.verdict.refuted ? confirmed : refuted).push(f)
  unverified.push(...r.unverified)
}
return {
  place: inventory.placeName,
  scriptsReviewed: inventory.scripts.length,
  confirmed,
  unverified,
  refutedCount: refuted.length,
}
