# Factory skills

Skills that OpenCode loads on the Cyrus box. A skill is knowledge. A skill is not a control.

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

Run on the Mac:

```bash
factory/skills/install-skills
```

The script replaces `/etc/opencode/skills` on the box. The files belong to `root`.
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
