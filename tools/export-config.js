// Writes mcp/servers.json and plugins.json from the local Claude Code config, with secrets removed.
const fs = require('fs');
const path = require('path');
const os = require('os');

const repo = process.argv[2];
const home = os.homedir();
const cfg = JSON.parse(fs.readFileSync(path.join(home, '.claude.json'), 'utf8'));
const settings = JSON.parse(fs.readFileSync(path.join(home, '.claude', 'settings.json'), 'utf8'));

// Values that are settings, not secrets.
const SAFE_ENV = new Set(['DISABLE_TELEMETRY', 'BLENDER_MCP_SAFE_MODE']);

const generalise = (s) =>
  typeof s !== 'string' ? s
    : s.split(home).join('%USERPROFILE%')
       .replace(/\\Roblox\\Versions\\version-[0-9a-f]+\\/i, '\\Roblox\\Versions\\<current version>\\');

function clean(server) {
  const out = {};
  for (const [k, v] of Object.entries(server)) {
    if (k === 'env' || k === 'headers') {
      out[k] = Object.fromEntries(Object.entries(v || {}).map(([ek, ev]) =>
        [ek, k === 'env' && SAFE_ENV.has(ek) ? ev : '<your value>']));
    } else if (Array.isArray(v)) out[k] = v.map(generalise);
    else out[k] = generalise(v);
  }
  return out;
}

const servers = Object.fromEntries(Object.entries(cfg.mcpServers || {}).map(([n, s]) => [n, clean(s)]));
fs.mkdirSync(path.join(repo, 'mcp'), { recursive: true });
fs.writeFileSync(path.join(repo, 'mcp', 'servers.json'),
  JSON.stringify({ mcpServers: servers }, null, 2) + '\n');

const plugins = {
  enabledPlugins: settings.enabledPlugins || {},
  marketplaces: Object.fromEntries(Object.entries(settings.extraKnownMarketplaces || {})
    .map(([n, m]) => [n, m.source])),
};
fs.writeFileSync(path.join(repo, 'plugins.json'), JSON.stringify(plugins, null, 2) + '\n');
console.log(`MCP servers: ${Object.keys(servers).join(', ')}`);
