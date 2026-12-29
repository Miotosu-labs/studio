# studio
Shared reusable CI workflow, agent role prompts, and isolation test package

## v27

- `ci-reusable`: two checks that install a browser on the same machine wait for each other, and try again when the machine's own update holds the package lock (THO-2158).

## v26

- `merge-when-green`: a second run of the merge job no longer gives up when GitHub still calls the pull request blocked. It tries again, five times at most (THO-2927). Proven on `product-miotosu-labs` pull request 8, which was held on a red main and merged on its second run.
- `ci-reusable`: `studio-ref` and `pr-rules` point at v26.

## v25

- `merge-when-green.yml` merges nothing while the checks on main are red, except the repair: a pull request with a title that starts with `fix` and the words "Fixes main" in its text (THO-1204). The caller gives the merge job `actions: read`. Without it the job warns and merges as before. Only jobs named `checks / ...` count, so a failed deploy holds nothing.
- A merge that loses the race with another merge tries again, five times at most (THO-2927).
- `.github/actions/pr-rules` holds three rules for a pull request (THO-3153): only a person changes a gate file, a risky change of the database gives its reason, and a pull request that takes tests out or skips them says why. `ci-reusable.yml` runs it. A product with its own `checks.yml` adds the step to `gate-guard`.
- Self-tests: `python3 -m unittest discover -s factory/tests`.
- Proven on real pull requests of `product-miotosu-labs` on 29 December 2026: 2 and 3 were refused, 5 was held on a red main, 6 repaired it.
