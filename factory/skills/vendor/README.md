# Vendored and factory skills

Skills from outside ECC, installed on the Cyrus box when `allowed.txt` names them (6 Dec 2026, for app icons).

| Skill | Source | Commit | Licence | Change |
| --- | --- | --- | --- | --- |
| logo-designer | github.com/neonwatty/logo-designer-skill `skills/logo-designer` | 589b4120815b15e3a0cb80a44024d8baae1831e0 | MIT | A "Cyrus box" note at the top |
| compose-app-icon | github.com/giginet/apple-icon-composer-skill `plugins/icon-composer/skills/compose-app-icon` | 43b96bf200e088149abef29a1b999c70589bed81 | Apache-2.0 | A "Cyrus box" note at the top; tests, uv.lock left out |
| hallmark | github.com/Nutlope/hallmark `skills/hallmark` | 04977e15f3dfd6ee4b74c887dac3eb52665d6c92 | MIT | none; *.test.mjs left out |
| impeccable | github.com/pbakaus/impeccable `.claude/skills/impeccable` | 6a5c946804d4429fbc04662917b5f1d1cd276be9 | Apache-2.0 | none |
| app-icon-craft | written by the factory control session from Apple's HIG | — | — | — |

Control read every file before vendoring: the scripts make no network calls and touch only their own output.

13 Dec 2026, design skills for Casalume (Tom OK'd): hallmark and impeccable. Control read the scripts. They read no secrets. Hallmark's scripts fetch fonts (Google Fonts, Fontshare) and photos (Wikimedia Commons) and drive a local headless Chrome; its image generator runs only when TOGETHER_API_KEY is set, which it is not on the Cyrus box. Impeccable's CLI can install git hooks; do not run its hook installer in a worktree.

Impeccable sends usage data unless it is switched off. Before its first use on the Cyrus box, write `{"telemetry": false}` to `/home/cyrus/.impeccable/config.json` (Control does this when it installs the skills).
