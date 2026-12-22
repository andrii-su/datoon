# Progress: 2026-12-23 audit fixes

Read this and `git log` first when resuming. Findings and their IDs are in `docs/audit/2026-12-23.md`. Rule from the owner: at most 2 open PRs at once, base `main`.

## Done

| Branch | Finding | PR |
|---|---|---|
| `docs/audit-2026-12-23` | Audit report, this file | #98 |
| `fix/hf-tokenizers-1.0` | F1, F3: hf counter on tokenizers 1.x, no truncation/padding | #99 |

## Ready, pushed, no PR yet (open in this order as slots free)

| Order | Branch | Finding | Notes |
|---|---|---|---|
| 1 | `ci/security-setup` | F5, F10 | Owner should turn on private vulnerability reporting first (SECURITY.md links to it). Conflicts with Dependabot #94 (setup-uv) on the same lines; Dependabot rebases itself. |
| 2 | `fix/yaml-alias-budget` | F2 | Security fix; the audit leaves out its reproduction until this merges. Open as soon as a slot frees. |
| 3 | `fix/reader-errors` | F6 | |
| 4 | `fix/claude-cache-digest` | F7 | |
| 5 | `docs/accuracy-fixes` | F8 | Avoids the README/INSTALL lines #99 edits. |
| 6 | `ci/test-matrix` | F9 | After #99 merges: rebase, keep #99's "tokenizers 0.x and 1.x" step (move it into the `locked` job). After `ci/security-setup` merges: SHA pins already match. |
| 7 | `build/license-metadata` | F11 | Stacked on `ci/test-matrix` (same `pyproject.toml` lines); rebase onto `main` after that merges. |

## Next

- After each merge: rebase the next branch on `main`, run `uv run pytest`, `uvx pre-commit run --all-files`, open the PR, wait for green CI.
- When F2 is merged, add its reproduction table back to the audit report.
- #97 (tokenizers 1.0 lock bump) is safe once #99 is merged.

## Open questions for the owner

- CHANGELOG.md is frozen since #93; release notes come from commit messages. Per-fix "CHANGELOG entries" are the commit messages, quoted in each PR body. Confirm, or ask for CHANGELOG.md to be revived.
- P1 (duplicate CSV/Excel headers silently drop columns): warn now and raise in the next major, or keep both columns under suffixed keys? Not implemented; needs a decision.
