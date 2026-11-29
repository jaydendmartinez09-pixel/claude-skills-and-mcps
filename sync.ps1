# Copies Jay's Claude Code skills, saved workflows and MCP server setup into this repo,
# strips anything secret, refuses to continue if a secret slips through, then commits and pushes.
# Run:  powershell -ExecutionPolicy Bypass -File sync.ps1  [-NoPush]
param([switch]$NoPush)
$ErrorActionPreference = 'Stop'
$repo   = $PSScriptRoot
$claude = Join-Path $env:USERPROFILE '.claude'

function Copy-Tree($src, $dst, [string[]]$xd = @(), [string[]]$xf = @()) {
    if (Test-Path $dst) { Remove-Item $dst -Recurse -Force }
    $rcArgs = @($src, $dst, '/E', '/NFL', '/NDL', '/NJH', '/NJS', '/NP', '/XD', '__pycache__', '.git') + $xd + @('/XF', '*.pyc') + $xf
    robocopy @rcArgs | Out-Null
    if ($LASTEXITCODE -ge 8) { throw "robocopy failed for $src ($LASTEXITCODE)" }
}

# 1. Skills. Left out: the Kiwie YouTube OAuth files and the audit draft (personal email),
#    and the downloaded Poly Haven textures (67 MB; blender-edit/get_polyhaven.py fetches them again).
#    Skills copied from other people's packs are not re-published here: the README links to them.
$thirdParty = @(
    'roblox', 'roblox-animation', 'roblox-audio', 'roblox-core', 'roblox-datastores', 'roblox-gamepasses',
    'roblox-mcp', 'roblox-networking', 'roblox-npcs', 'roblox-open-cloud', 'roblox-physics', 'roblox-rojo',
    'roblox-teleport', 'roblox-testing', 'roblox-user-interfaces', 'roblox-vfx',            # nonlooped/roblox-suite
    'roblox-camera', 'roblox-security', 'roblox-performance', 'roblox-publish-checklist',
    'roblox-game-design',                                                                  # TabooHarmony/roblox-brain
    'roblox-characters',                                                                   # gamedev-skills
    'luau-best-practices', 'luau-roblox-optimizer', 'luau-type-expert',                    # dig1t/skills
    'roblox-dev-skill'                                                                     # MSayib/roblox-dev-skill
) | ForEach-Object { Join-Path $claude "skills\$_" }
$thirdParty += 'remotion-*'                                                                # remotion-dev/skills
Copy-Tree (Join-Path $claude 'skills') (Join-Path $repo 'skills') `
    (@("$claude\skills\blender-edit\assets") + $thirdParty) `
    @('client_secret.json', 'token.json', 'audit-draft.md', '*.mp4', '*.env')

# 2. Skills that now ship in the claude.ai org plugin catalog (local copies retired 29 Nov 2026).
$retired = Get-ChildItem (Join-Path $claude 'skills-retired') -Directory -Recurse -Depth 1 |
    Where-Object { Test-Path (Join-Path $_.FullName 'SKILL.md') }
$orgDst = Join-Path $repo 'org-plugin-skills'
if (Test-Path $orgDst) { Remove-Item $orgDst -Recurse -Force }
foreach ($s in $retired) { Copy-Tree $s.FullName (Join-Path $orgDst $s.Name) }

# 3. Saved workflows.
Copy-Tree (Join-Path $claude 'workflows') (Join-Path $repo 'workflows')

# 4. MCP servers and plugins, with secret values replaced.
node (Join-Path $repo 'tools\export-config.js') $repo
if ($LASTEXITCODE -ne 0) { throw 'export-config failed' }

# 5. Secret guard: stop before committing if anything looks like a key, token or email.
node (Join-Path $repo 'tools\secret-scan.js') $repo
if ($LASTEXITCODE -ne 0) { throw 'Secret scan found something. Nothing was committed.' }

# 6. Commit and push.
Push-Location $repo
try {
    git add -A
    git diff --cached --quiet
    if ($LASTEXITCODE -eq 0) { Write-Output 'No changes.'; return }
    git commit -q -m "Sync skills, workflows and MCP setup ($(Get-Date -Format 'yyyy-MM-dd HH:mm'))"
    if ($LASTEXITCODE -ne 0) { throw 'git commit failed' }
    if (-not $NoPush) {
        git push -q origin HEAD
        if ($LASTEXITCODE -ne 0) { throw 'git push failed' }
    }
    Write-Output 'Synced.'
} finally { Pop-Location }
