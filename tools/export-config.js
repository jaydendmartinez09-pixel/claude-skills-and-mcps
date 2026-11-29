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

const SECRETY = /(key|token|secret|password|passwd|auth|cred)/i;

function cleanUrl(u) {
  try {
    const url = new URL(u);
    if (url.username) url.username = 'user';
    if (url.password) url.password = 'your-value';
    for (const name of [...url.searchParams.keys()]) url.searchParams.set(name, '<your value>');
    url.pathname = url.pathname.split('/')
      .map((seg) => (/^[A-Za-z0-9_\-]{24,}$/.test(seg) && /\d/.test(seg) ? 'your-value' : seg)).join('/');
    return url.toString().replace(/%3Cyour\+value%3E/g, '<your value>');
  } catch { return u; }
}

function cleanArgs(args) {
  return args.map((a, i) => {
    if (typeof a !== 'string') return a;
    const m = a.match(/^(--?[\w-]+)=(.*)$/);
    if (m && SECRETY.test(m[1])) return `${m[1]}=<your value>`;
    const e = a.match(/^([A-Za-z_][A-Za-z0-9_]*)=(.*)$/);
    if (e) return SAFE_ENV.has(e[1]) ? a : `${e[1]}=<your value>`;
    if (/^(authorization|x-api-key|[\w-]*(key|token|secret|auth)[\w-]*)\s*:/i.test(a)) return a.replace(/:.*/, ': <your value>');
    const prev = args[i - 1];
    if (typeof prev === 'string' && /^--?[\w-]+$/.test(prev) &&
        (SECRETY.test(prev) || /^(-e|--env|-H|--header)$/.test(prev))) return '<your value>';
    if (/^(sk-|ghp_|gho_|xox[bap]-|AKIA)/.test(a) || /^[A-Za-z0-9_\-]{32,}$/.test(a)) return '<your value>';
    return generalise(/^https?:\/\//.test(a) ? cleanUrl(a) : a);
  });
}

function clean(server) {
  const out = {};
  for (const [k, v] of Object.entries(server)) {
    if (k === 'env' || k === 'headers') {
      out[k] = Object.fromEntries(Object.entries(v || {}).map(([ek, ev]) =>
        [ek, k === 'env' && SAFE_ENV.has(ek) ? ev : '<your value>']));
    } else if (k === 'url') out[k] = cleanUrl(v);
    else if (Array.isArray(v)) out[k] = cleanArgs(v);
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
