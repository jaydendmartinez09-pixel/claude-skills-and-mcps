# Jay's Claude Code setup

The skills, saved workflows, MCP servers and plugins I use with Claude Code, mostly for building
**Will Power**, a Roblox battlegrounds game, through Roblox Studio's MCP server. There is also
video editing: Blender titles, YouTube Shorts and the Kiwie channel.

## What's in here

| Folder | What it is |
| --- | --- |
| [`skills/`](skills) | Skills written for my own projects (below) |
| [`org-plugin-skills/`](org-plugin-skills) | Three Roblox skills that now ship from a claude.ai organization plugin catalog |
| [`workflows/`](workflows) | Saved multi-agent workflows (`roblox-movement-build`, `roblox-script-audit`) |
| [`mcp/servers.json`](mcp/servers.json) | The MCP servers I run, with no keys in it |
| [`plugins.json`](plugins.json) | The Claude Code plugins I have on, and the marketplaces they come from |
| `sync.ps1`, `tools/` | Refreshes this repo from my PC, runs a secret scan, then commits and pushes |

### My skills

| Skill | What it does |
| --- | --- |
| [game-bible](skills/game-bible/SKILL.md) | Will Power's design rules, how its movement works now, and exact movement numbers from reference games (Quake, Titanfall 2, Apex, Deadlock, Celeste, The Strongest Battlegrounds and more) |
| [roblox-feel-checklist](skills/roblox-feel-checklist/SKILL.md) | The 25-line pass/fail quality bar a move must meet before it's called done: motion, forgiveness, animation, sound, effects, camera, HUD, combat, other players' view, devices, server, proof |
| [roblox-studio-playbook](skills/roblox-studio-playbook/SKILL.md) | Hard-won rules for driving Roblox Studio through its MCP: safe script edits, Script Sync gotchas, animation without uploads, scripted moves, cameras, measuring instead of eyeballing |
| [blender-edit](skills/blender-edit/SKILL.md) | 3D titles and motion graphics rendered headless in Blender, plus the local video-editing toolchain. Textures are left out; `get_polyhaven.py` downloads them again |
| [kiwie-publish](skills/kiwie-publish/SKILL.md) | One-prompt YouTube Shorts: pick a source, edit for retention, upload. Bring your own Google OAuth `client_secret.json` (not included) |
| [watch-video](skills/watch-video/SKILL.md) | "Watch" a video from one text digest plus a few timestamped contact sheets |

### Organization plugin skills

| Skill | What it does |
| --- | --- |
| [roblox-studio-workflow](org-plugin-skills/roblox-studio-workflow/SKILL.md) | Toolchain setup, driving Studio through MCP, and the write-test-playtest-verify loop |
| [roblox-battlegrounds-combat](org-plugin-skills/roblox-battlegrounds-combat/SKILL.md) | Combat code: moves, hitboxes, counter rules, state machine, networking, scaling meters |
| [roblox-character-kit](org-plugin-skills/roblox-character-kit/SKILL.md) | Adding a character or move: move data, scaling, tests, dummies, counter-case playtests |

The organization catalog also has `r6anim-author`, `r6anim-to-game`, `r6anim-setup-and-rig` (an
R6 animation toolkit for Blender) and `reference-match`. Those aren't stored on disk, so they
aren't included here.

### Other people's skills I also use

These are installed on my PC but not copied here. Get them from their authors:

| Skills | Source |
| --- | --- |
| `roblox` (router) plus 15 topic skills: animation, audio, core, datastores, gamepasses, mcp, networking, npcs, open-cloud, physics, rojo, teleport, testing, user-interfaces, vfx | [nonlooped/roblox-suite](https://github.com/nonlooped/roblox-suite) |
| `roblox-camera`, `roblox-security`, `roblox-performance`, `roblox-publish-checklist`, `roblox-game-design` | [TabooHarmony/roblox-brain](https://github.com/TabooHarmony/roblox-brain) |
| `roblox-characters` | [gamedev-skills/awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills) |
| `luau-best-practices`, `luau-roblox-optimizer`, `luau-type-expert` | [dig1t/skills](https://github.com/dig1t/skills) |
| `roblox-dev-skill` | [MSayib/roblox-dev-skill](https://github.com/MSayib/roblox-dev-skill) |
| `remotion-*` (14 skills) | [remotion-dev/skills](https://github.com/remotion-dev/skills) |

## MCP servers

| Server | What it does | Setup |
| --- | --- | --- |
| **Roblox_Studio** | Roblox Studio's own MCP server: run Luau, edit scripts, playtest, capture screens and video, generate assets | Ships with Roblox Studio: the command is `StudioMCP.exe` in your current Roblox Studio version folder (see Roblox's Studio MCP docs) |
| **blender** | Drives a live Blender: runs Python, looks at the viewport, imports assets | `uvx mcp-for-blender` plus its Blender add-on |
| **context7** | Up-to-date library docs | HTTP: `https://mcp.context7.com/mcp` |

To add one to Claude Code, copy its entry from `mcp/servers.json` and run, for example:

```powershell
claude mcp add-json --scope user blender '{"type":"stdio","command":"uvx","args":["mcp-for-blender"],"env":{"DISABLE_TELEMETRY":"true","BLENDER_MCP_SAFE_MODE":"1"}}'
```

## Plugins

From [`plugins.json`](plugins.json): `superpowers`, `claude-code-setup`, `claude-md-management`,
`code-simplifier` and `security-guidance` from
[anthropics/claude-plugins-official](https://github.com/anthropics/claude-plugins-official);
`document-skills` from [anthropics/skills](https://github.com/anthropics/skills); `marketing`
from [anthropics/knowledge-work-plugins](https://github.com/anthropics/knowledge-work-plugins);
and `watch` from [bradautomates/claude-video](https://github.com/bradautomates/claude-video).

## Using these skills

Copy a skill folder into `~/.claude/skills/` (user-wide) or `<project>/.claude/skills/`.
Several skills name paths on my PC and my own projects; adjust those to yours.

## Keeping it up to date

```powershell
powershell -ExecutionPolicy Bypass -File sync.ps1
```

It copies the latest skills, workflows and config, then scans for keys, tokens, credential files
and personal emails. If the scan finds anything, it stops before committing.
