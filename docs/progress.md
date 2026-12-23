# Progress: 2026-12-23 audit fixes

Read this and `git log` first when resuming. Findings and their IDs are in `docs/audit/2026-12-23.md`. Owner rule for now: at most 4 open PRs, each based on `main`, no stacking. Force push is blocked: update a branch by merging `main` into it.

## Merged

| PR | Finding |
|---|---|
| #98 | Audit report, this file |
| #99 | F1, F3: hf counter on tokenizers 1.x; released as 3.1.2 |
| #100 | F2: YAML alias expansion budget |
| #101 | F5, F10: supply-chain hardening, SECURITY.md |
| #103 | F7: Claude cache keyed by digest |
| #102 | F6: reader errors reported as `datoon error:` |
| #104 | F9: test matrix (newest and lowest deps, Python 3.12–3.14); `pyyaml>=6.0.1`, `numbers-parser>=4.10.5` floors |
| #106 | F8, F12: docs accuracy |
| #94–#97 | Dependabot bumps (setup-uv v10.4.2, pyyaml, anthropic, tokenizers 1.0) |

## Open

| PR | Branch | Finding |
|---|---|---|
| #107 | `build/pep639-license` | F11 (partly): SPDX license, `Typing :: Typed` |
| #108 | `chore/ruff-fly002` | Unblocks Dependabot #105: keeps a deliberate `"".join` in a refcount test and silences ruff FLY002 |
| #105 | Dependabot | pre-commit hooks 6.0.0, ruff 0.17.8, mdformat 1.0.0; comment `@dependabot rebase` after #108 merges |

The stacked `build/license-metadata` branch is obsolete and can be deleted.

## Still open in the audit

- F4: stays proposal P1 (owner).
- F10: owner-only repo settings (see questions below).
- F11 rest: plugin `version` 1.4.1 (owner question below); optional sdist pruning. The plugin descriptions say "JSON-to-TOON", which is accurate: the skill converts JSON only, and only the CLI reads the other formats. Left unchanged.

## Known merge friction

Changes to adjacent rows of the audit status table conflict. Resolve by merging `main` in and keeping every "Fixed in" value. Before committing a merge, check that `git diff --name-only --diff-filter=U` is empty and `git grep '^<<<<<<< '` finds nothing: a merge once got committed with conflict markers still in it.

## Owner decisions (2026-12-23)

- CHANGELOG.md stays frozen after 3.1.0; release notes come from commit and PR titles. No CHANGELOG entries in fix PRs.
- Fix order: F2, F6, F7, F9, then F5/F10/F12. P1 and P2 stay proposals.
- Each fix PR marks its finding "Fixed in #N" in the audit status column.
- Releases are cut automatically: merging a `fix:` PR to `main` runs `release.yml` (semantic-release tags and creates the GitHub Release), then `publish.yml` publishes to PyPI. The agent never triggers releases.

## Open questions for the owner

- Plugin `version` (1.4.1, package is 3.1.x): bump it by hand, drop it, or leave it as the plugin's own version?
- Repo settings from #101 (owner only): private vulnerability reporting, required status checks in `protect-main`, `pypi` environment protection, secret-scanning extras.
