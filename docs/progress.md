# Progress: 2026-12-23 audit fixes

Read this and `git log` first when resuming. Findings and their IDs are in `docs/audit/2026-12-23.md`. Rule from the owner: at most 2 open PRs at once, base `main`.

## Done

| Branch | Finding | PR |
|---|---|---|
| `docs/audit-2026-12-23` | Audit report, this file | #98 |
| `fix/hf-tokenizers-1.0` | F1, F3: hf counter on tokenizers 1.x, no truncation/padding. The CHANGELOG entry was added, then reverted by owner decision (CHANGELOG stays frozen). | #99 |

## Ready, pushed, no PR yet (open in this order as slots free)

| Order | Branch | Finding | Notes |
|---|---|---|---|
| 1 | `ci/security-setup` | F5, F10 | Owner should turn on private vulnerability reporting first (SECURITY.md links to it). Conflicts with Dependabot #94 (setup-uv) on the same lines; Dependabot rebases itself. |
| 2 | `fix/yaml-alias-budget` | F2 | Security fix; the audit leaves out its reproduction until this merges. Open as soon as a slot frees. Budget: 100 values per input character, floor 1,000,000, rows only (widened after review: heavy anchor reuse is about 17 per character). |
| 3 | `fix/reader-errors` | F6 | After `fix/yaml-alias-budget` merges: merge `main` in (force push is blocked, so no rebase). `tests/unit/test_readers.py` conflicts at the end of the file: keep both blocks. `errors.py` holds the same `_NestingTooDeepError` on both branches and merges cleanly. |
| 4 | `fix/claude-cache-digest` | F7 | |
| 5 | `docs/accuracy-fixes` | F8, F12 | Avoids the README/INSTALL lines #99 edits. |
| 6 | `ci/test-matrix` | F9: jobs with `--resolution highest` (3.12–3.14) and `lowest-direct` (3.12); floors raised to `pyyaml>=6.0.1`, `numbers-parser>=4.10.5` (older ones have no cp312 wheels) | After #99 merges: merge `main` in, keep #99's "tokenizers 0.x and 1.x" step (move it into the `locked` job). After `ci/security-setup` merges: SHA pins already match. |
| 7 | `build/license-metadata` | F11 | Stacked on `ci/test-matrix` (same `pyproject.toml` lines); open it after that merges (its diff then shrinks to the license lines). |

## Next

- Force push is blocked: bring a branch up to date by merging `main` into it, not by rebasing.
- After each merge: update the next branch from `main`, run `uv run pytest`, `uvx pre-commit run --all-files`, open the PR, wait for green CI.
- When F2 is merged, add its reproduction table back to the audit report.
- #97 (tokenizers 1.0 lock bump) is safe once #99 is merged.

## Owner decisions (2026-12-23)

- CHANGELOG.md stays frozen after 3.1.0; release notes come from commit and PR titles. No CHANGELOG entries in fix PRs.
- Fix order: F2, F6, F7, F9, then F5/F10/F12. Open `ci/security-setup` when a slot is free. P1 and P2 stay proposals.
- Each fix PR marks its finding "Fixed in #N" in the audit status column.
- Release 3.1.2 promptly after #99 merges. The agent does not trigger it.

## Release step (for 3.1.2)

`release.yml` runs on every push to `main`, which includes merging a PR. semantic-release reads the commits since `v3.1.1`; a `fix:` commit makes a patch release, so merging #99 itself tags `v3.1.2` and creates the GitHub Release. `publish.yml` then runs on the Release workflow's `workflow_run` completion, builds from the tag and publishes to PyPI (environment `pypi`, trusted publishing). Nothing else to trigger. If it does not appear: check the Release run, then run Publish by hand with `workflow_dispatch` (it publishes the latest tag).
