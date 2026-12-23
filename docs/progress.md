# Progress: 2026-12-23 audit fixes

Read this and `git log` first when resuming. Findings and their IDs are in `docs/audit/2026-12-23.md`. Owner rule for now: at most 4 open PRs, each based on `main`, no stacking. Force push is blocked: update a branch by merging `main` into it.

## Merged

| PR | Finding |
|---|---|
| #98 | Audit report, this file |
| #99 | F1, F3: hf counter on tokenizers 1.x; released as 3.1.2 |
| #100 | F2: YAML alias expansion budget |
| #94–#97 | Dependabot bumps (setup-uv v10.4.2, pyyaml, anthropic, tokenizers 1.0) |

## Open

| PR | Branch | Finding |
|---|---|---|
| #101 | `ci/security-setup` | F5, F10 |
| #102 | `fix/reader-errors` | F6 |
| #103 | `fix/claude-cache-digest` | F7 |
| #104 | `ci/test-matrix` | F9; raises the `pyyaml` and `numbers-parser` floors (owner to confirm) |

## Ready, pushed, no PR yet

| Branch | Finding | Notes |
|---|---|---|
| `docs/accuracy-fixes` | F8, F12 docs; marks F1/F2/F3/F8/F12 fixed and restores the F2 reproduction table | Assumes it becomes #105; fix the status rows if the number differs. |
| `build/pep639-license` | F11 | Conflicts in `classifiers` with #104 (3.14 line): keep both. Replaces the stacked `build/license-metadata`, which can be deleted. |

## Known merge friction

Each PR flips its own row in the audit status table. The rows are adjacent lines, so after one merges, the others may conflict there. Resolve by merging `main` in and keeping every "Fixed in" value.

## Owner decisions (2026-12-23)

- CHANGELOG.md stays frozen after 3.1.0; release notes come from commit and PR titles. No CHANGELOG entries in fix PRs.
- Fix order: F2, F6, F7, F9, then F5/F10/F12. P1 and P2 stay proposals.
- Each fix PR marks its finding "Fixed in #N" in the audit status column.
- Releases are cut automatically: merging a `fix:` PR to `main` runs `release.yml` (semantic-release tags and creates the GitHub Release), then `publish.yml` publishes to PyPI. The agent never triggers releases.

## Open questions for the owner

- #104: OK to raise the floors to `pyyaml>=6.0.1` and `numbers-parser>=4.10.5`? The older versions cannot be installed from wheels on Python 3.12+. The alternative is to drop the `lowest-deps` job.
- #101: turn on private vulnerability reporting before merging; the other settings are listed in the PR body.
