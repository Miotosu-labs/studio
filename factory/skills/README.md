# Factory skills

Skills that OpenCode loads on the Cyrus box. A skill is knowledge. A skill is not a control.

## Which skills a session sees

OpenCode lists every skill it may load in the prompt, at every step. All 328 skills cost about
25,000 tokens a step and offer the model mostly irrelevant choices. So two filters apply (THO-490):

1. **Installed set.** `install-skills` installs only the skills named in `allowed.txt`: 24 of 328,
   chosen on 2026-12-01 for our stacks (Next.js, TypeScript, Supabase, Playwright; Swift and SwiftUI;
   LLM cost). The other skills stay in `ecc/` and never reach the box. The 5 Cyrus workflow skills
   load as before.
2. **Per project.** Each product repo holds an `opencode.json` copied from `profiles/`. It denies
   the skills of the stacks the product does not use. A denied skill is hidden from the model,
   and loading it fails with `Permission denied: skill`.

| Profile | Products | Skills allowed |
| --- | --- | --- |
| `web` | template, Honest Makan | 16 |
| `web-llm` | PEGY, Vòlledams | 18 |
| `ios` | Night Factory, RRS Diagnostics, Curio | 8 |

`opencode.json` and `.opencode/` are gate files that only a person changes, like `tsconfig.json`.
An agent cannot widen its own skill set.

Add a skill: add a line to `allowed.txt`, regenerate the profiles if a stack changes, merge,
then run `install-skills`. Read the whole skill first: 37 skills tell the agent to save new skills,
8 to push or merge, 52 to install packages, 31 to demand 80% coverage. None of those is allowed.

## Source

| Fact | Value |
| --- | --- |
| Repository | `affaan-m/ECC` |
| Commit | `4adeee6732a12d1540f49a4d50a38ce8c97f9a53` |
| Copied on | 2026-11-30 |
| Licence | MIT, see `LICENSE-ECC` |
| Skills | 328 |
| Files | 462, all Markdown, not edited |

## Not copied

198 files that are not Markdown: 110 `.py`, 16 `.sh`, 17 `.js` and `.mjs`, and others.
25 skills refer to a script that is not here. The agent must not run code that nobody read.

## Install

Run on rex-incus, never on the Mac:

```bash
factory/skills/install-skills
```

The script replaces `/etc/opencode/skills` on the box with the skills in `allowed.txt`. It uses the Incus remote `incus-1`. The files belong to `root`.
The agent user `cyrus` has no `sudo`. The agent user cannot change a skill.

Run the script again after a rebuild of the box.

The script also makes 3 directories in the agent's home empty and owned by `root`:
`~/.claude/skills`, `~/.agents/skills`, `~/.config/opencode/skills`. OpenCode loads skills from them.
5 ECC skills tell an agent to save "learned" skills there. The agent can still rename such a directory on purpose.

## Cyrus workflow skills

Cyrus ships 5 skills: `implementation`, `verify-and-ship`, `summarize`, `debug`, `investigate`.
The Cyrus prompt tells the agent to load them. OpenCode did not search their directory.
14 of 25 sessions before 2026-11-30 show the error `Unable to load skill`.

`install-skills` writes `/etc/opencode/opencode.json` with a `skills` path to the Cyrus package directory.
A Cyrus upgrade updates the skills. If an upgrade moves the directory, `install-skills` stops with an error.

3 of the 5 say that a new test is not mandatory. `gate-guard` demands a test for each `src/**` change. `AGENTS.md` rule 9 is the rule.

## Change a skill

1. Change the file in `factory/skills/ecc/`.
2. Merge the pull request.
3. Run `factory/skills/install-skills`.

## Known conflicts with the gates

- 2 skills demand 80% coverage. No gate checks coverage.
- 5 skills tell the agent to install a package. `gate-guard` refuses a package that is not in `allowed-deps`.
- 1 skill tells the agent to edit `.github/workflows`. `gate-guard` refuses that edit in a product pull request.

## Scan, 2026-11-30

A script checked all 462 files: 0 hidden Unicode characters, 0 encoded blobs, 0 commands that send a secret to a network address.
A person read 14 of the 462 files.
