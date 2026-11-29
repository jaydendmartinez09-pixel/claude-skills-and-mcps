// Fails (exit 1) if any file in the repo looks like it holds a key, token, credential file or email.
const fs = require('fs');
const path = require('path');

const repo = process.argv[2];
const BAD_NAMES = /^(client_secret.*\.json|token\.json|\.env.*|.*\.pem|.*cookie.*)$/i;
const PATTERNS = [
  [/[A-Za-z0-9._%+-]+@(gmail|outlook|hotmail|yahoo|icloud|proton)\.[a-z]{2,}/i, 'personal email'],
  [/\b\d{6,}-[a-z0-9]{20,}\.apps\.googleusercontent\.com/, 'Google OAuth client id'],
  [/GOCSPX-[A-Za-z0-9_-]{10,}/, 'Google client secret'],
  [/\bAIza[0-9A-Za-z_-]{30,}/, 'Google API key'],
  [/\bgh[pousr]_[A-Za-z0-9]{30,}/, 'GitHub token'],
  [/\bsk-(ant-)?[A-Za-z0-9_-]{20,}/, 'API key'],
  [/\bxox[abprs]-[A-Za-z0-9-]{10,}/, 'Slack token'],
  [/\b[MN][A-Za-z\d]{23,}\.[\w-]{6}\.[\w-]{27,}/, 'Discord bot token'],
  [/_\|WARNING:-DO-NOT-SHARE-THIS/, 'Roblox cookie'],
  [/"refresh_token"\s*:\s*"[^"<]/, 'refresh token'],
];
// Stricter check for the exported config files: any key-like name with a long literal value.
const CONFIG_FILES = new Set([path.join('mcp', 'servers.json'), 'plugins.json']);
const CONFIG_PATTERN = /(api[_-]?key|token|secret|password|auth)[^:=\n]{0,20}[:=]\s*"?(?!<your value>)[A-Za-z0-9_\-.+/]{16,}/i;

const hits = [];
(function walk(dir) {
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    if (e.name === '.git') continue;
    const p = path.join(dir, e.name);
    if (e.isDirectory()) { walk(p); continue; }
    const rel = path.relative(repo, p);
    if (rel === path.join('tools', 'secret-scan.js')) continue;
    if (BAD_NAMES.test(e.name)) { hits.push(`${rel}: credential file`); continue; }
    if (fs.statSync(p).size > 5e6) { hits.push(`${rel}: over 5 MB`); continue; }
    const text = fs.readFileSync(p, 'utf8');
    if (text.includes('\u0000')) continue; // binary
    for (const [re, what] of PATTERNS) if (re.test(text)) hits.push(`${rel}: ${what}`);
    if (CONFIG_FILES.has(rel) && CONFIG_PATTERN.test(text)) hits.push(`${rel}: key-like value in config`);
  }
})(repo);

if (hits.length) { console.error('Secret scan failed:\n  ' + hits.join('\n  ')); process.exit(1); }
console.log('Secret scan: clean');
