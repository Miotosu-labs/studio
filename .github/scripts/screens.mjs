// Screenshot the pages a product lists in e2e/screens.json (THO-1499).
// Usage: node screens.mjs <base-url> <screens.json> <out-dir>
// screens.json: [{"name": "home", "path": "/de/"}, ...]
// Every page is taken at a phone and a desktop width. A page that answers
// 400 or more, or throws an uncaught error, fails the run; the other pages
// are still taken, so the artifact shows them all.
import { readFileSync, mkdirSync, appendFileSync } from 'node:fs';
import { join } from 'node:path';
import { chromium } from 'playwright';

const [base, listFile, out] = process.argv.slice(2);
if (!base || !listFile || !out) {
  console.error('usage: node screens.mjs <base-url> <screens.json> <out-dir>');
  process.exit(2);
}
const pages = JSON.parse(readFileSync(listFile, 'utf8'));
if (!Array.isArray(pages) || pages.length === 0) {
  console.error(`${listFile} must be a non-empty array of {name, path}`);
  process.exit(2);
}
const sizes = [
  { tag: 'phone', width: 390, height: 844 },
  { tag: 'desktop', width: 1440, height: 900 },
];
const shots = join(out, 'screens');
mkdirSync(shots, { recursive: true });

// PROOF_CHROMIUM points at a local Chrome when Playwright's own cannot run.
const browser = await chromium.launch({ executablePath: process.env.PROOF_CHROMIUM || undefined });
const rows = [];
let failed = 0;
for (const p of pages) {
  if (!/^[a-z0-9-]+$/.test(p.name || '') || typeof p.path !== 'string' || !p.path.startsWith('/')) {
    console.error(`bad entry ${JSON.stringify(p)}: name is [a-z0-9-], path starts with /`);
    failed++;
    continue;
  }
  for (const s of sizes) {
    const ctx = await browser.newContext({ viewport: { width: s.width, height: s.height } });
    const page = await ctx.newPage();
    const errors = [];
    page.on('pageerror', (e) => errors.push(String(e.message || e)));
    let status = 0;
    try {
      const res = await page.goto(new URL(p.path, base).href, { waitUntil: 'networkidle', timeout: 30000 });
      status = res ? res.status() : 0;
    } catch (e) {
      errors.push(String(e.message || e));
    }
    const file = `${p.name}-${s.tag}.png`;
    try {
      await page.screenshot({ path: join(shots, file), fullPage: true });
    } catch (e) {
      errors.push(`screenshot: ${e.message || e}`);
    }
    const ok = status > 0 && status < 400 && errors.length === 0;
    if (!ok) failed++;
    rows.push(`| ${p.name} | ${p.path} | ${s.tag} | ${status || '-'} | ${ok ? 'ok' : 'FAILED: ' + errors.join('; ').replace(/\|/g, '/').slice(0, 200)} |`);
    console.log(`${ok ? 'ok    ' : 'FAILED'} ${p.path} ${s.tag} ${status} ${errors.join('; ')}`);
    await ctx.close();
  }
}
await browser.close();

appendFileSync(join(out, 'summary.md'),
  `### Screens\n\n${pages.length} page(s), ${failed} failure(s). Screenshots are in the artifact proof-screens.\n\n` +
  `| Page | Path | Size | Status | Result |\n| --- | --- | --- | --- | --- |\n${rows.join('\n')}\n\n`);
process.exit(failed ? 1 : 0);
