---
name: "roblox-studio-workflow"
description: "Use for any Roblox Studio work on Jay's games: toolchain setup (Rokit/Rojo/Wally/Lune), driving Studio through the Studio MCP server, and the write-test-playtest-verify loop."
---

# Roblox Studio workflow

Plan doc: https://claude.ai/artifact/AphASc8UFEYnpDMkfiQtqo (Battlegrounds Game - Build Plan).
Setup and build route: https://claude.ai/artifact/YEaRpZPvkbH6NymtAFKSKA (Roblox Fighting Game: AI Toolkit and Build Route). Movement is Roblox default (reset Nov 26, 2026); no custom movement techs unless Jay asks.
Project folder: %USERPROFILE%\RobloxDev\MillionDollars (made by setup.ps1).

## 1. Check what is connected first

1. Look for Studio MCP tools (names contain `Roblox_Studio`, possibly behind the `mcp__remote-devices__` prefix). Load them with ToolSearch.
2. Call `list_roblox_studios` to get the `studio_id`; every tool call needs it.
3. Check a project folder is connected (get_device_info). If none, ask Jay to add it with + > Add folder in the desktop app.
4. If Studio MCP is missing, give Jay these exact steps: Studio > Assistant > ... > Manage MCP Servers > turn on "Enable Studio as MCP server"; Assistant Settings > MCP Servers > Quick connect > turn on Claude Code (and Claude Desktop if wanted); fully restart the Claude desktop app; confirm the green indicator. Windows manual config: `cmd.exe /c %LOCALAPPDATA%\Roblox\mcp.bat`.

## 2. Toolchain (once per project)

- `rokit.toml` pins: rojo, wally, lune, selene, stylua (and luau-lsp for the editor). Run `rokit install`.
- `rojo init`, `wally init`, `selene generate-roblox-std`. Add `Packages` to `default.project.json`.
- Layout: `src/shared` (Config, Moves, Characters, CounterRules, net.blink), `src/server` (services), `src/client` (controllers), `tests/` (Lune).
- Jay installs the Rojo Studio plugin and clicks Connect while `rojo serve` runs.

## 3. Ownership rule (never break)

- **Rojo owns scripts.** Edit code only in the files. Never use MCP `multi_edit` on a Rojo-synced script; Rojo overwrites it.
- **MCP owns the place:** playtests, `execute_luau` (spawn dummies, read state, set attributes), map building, `search_asset`/`insert_asset`, `generate_mesh` for placeholders only. Don't use `generate_animation`: it makes R15 and the game is R6.

## 4. The loop for every change

1. Change move data or code in files.
2. Run `lune run tests`, `stylua src`, `selene src` and `luau-lsp analyze`; all must pass.
3. `start_stop_play` (start_play) > `user_keyboard_input` / `user_mouse_input` to perform the moves (e.g. Q then M1 hold) > `get_console_output` first; `screen_capture` only when the bug is visual (each capture costs about a page of text).
4. Stop the playtest. Fix and repeat.
5. Only report done after a play test with a clean Output log (no red, no AntiCheat warnings). Say exactly what was verified and what wasn't (e.g. 2-player latency still needs a human test).

## 5. Limits to tell Jay honestly

- MCP controls one player. Real trades and latency need Jay plus a friend or Studio multi-client test.
- `generate_animation` makes R15 only; R6 games need Moon Animator work.
- `save_place` saves but does not publish; publishing is Jay's action.