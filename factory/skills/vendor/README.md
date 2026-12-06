# Vendored and factory skills

Skills from outside ECC, installed on the Cyrus box when `allowed.txt` names them (6 Dec 2026, for app icons).

| Skill | Source | Commit | Licence | Change |
| --- | --- | --- | --- | --- |
| logo-designer | github.com/neonwatty/logo-designer-skill `skills/logo-designer` | 589b4120815b15e3a0cb80a44024d8baae1831e0 | MIT | A "Cyrus box" note at the top |
| compose-app-icon | github.com/giginet/apple-icon-composer-skill `plugins/icon-composer/skills/compose-app-icon` | 43b96bf200e088149abef29a1b999c70589bed81 | Apache-2.0 | A "Cyrus box" note at the top; tests, uv.lock left out |
| app-icon-craft | written by the factory control session from Apple's HIG | — | — | — |

Control read every file before vendoring: the scripts make no network calls and touch only their own output.
