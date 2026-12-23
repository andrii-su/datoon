# CLAUDE.md - datoon

This file is the maintainer guide for agents working in this repository. It explains source-of-truth files, generated mirrors, and checks that must stay green.

## Project Overview

`datoon` is a smart JSON-to-TOON gateway for LLM data workloads. It converts structured JSON only when the payload is a good TOON candidate and estimated token savings clear the configured threshold.

It ships as:

- Python package under `src/datoon/`;
- CLI command `datoon`;
- Claude Code plugin metadata under `.claude-plugin/`;
- Codex plugin under `plugins/datoon/`;
- standalone skill artifact `datoon.skill`;
- docs and benchmarks.

## Repository Layout

```text
datoon/
├── README.md                         # Product overview and benchmark summary
├── INSTALL.md                        # User install guide
├── CONTRIBUTING.md                   # Contributor workflow
├── CLAUDE.md                         # Maintainer guide for agents
├── SECURITY.md
├── pyproject.toml
├── uv.lock
│
├── src/datoon/                       # Python package source
│   ├── analyzer.py                   # Payload structure suitability checks
│   ├── converter.py                  # JSON normalization, TOON encoder call, policy gating
│   ├── models.py                     # Config/report/outcome dataclasses
│   ├── tokenizers.py                 # Token counter specs and estimates
│   └── cli.py                        # CLI entrypoint
│
├── skills/datoon/                    # Skill source of truth
│   ├── SKILL.md                      # LLM-facing behavior
│   └── README.md                     # Human-facing skill docs
│
├── SKILL.md                          # Mirrored skill copy
├── datoon/SKILL.md                   # Mirrored skill copy for .skill layout
├── plugins/datoon/                   # Codex plugin distribution
├── datoon.skill                      # ZIP artifact containing datoon/SKILL.md
│
├── benchmarks/
│   ├── payloads.json                 # Main benchmark payload config
│   ├── run.py                        # JSON/TOON efficiency benchmark
│   └── agent_skill_eval/             # Saved subagent evaluation artifacts
│
├── scripts/
│   ├── validate_skill_sync.py        # Mirror/archive consistency check
│   ├── ab_skill_benchmark.py         # Claude CLI A/B benchmark harness
│   └── summarize_agent_skill_eval.py # Summarizes saved subagent artifacts
│
├── tests/                            # Unit and integration tests
├── docs/                             # Static docs site
└── .github/workflows/                # CI, release, publish, skill sync
```

## Source Of Truth

Edit these files directly:

| Area | Source |
|---|---|
| Conversion policy | `src/datoon/converter.py` |
| Payload analysis | `src/datoon/analyzer.py` |
| Public data contracts | `src/datoon/models.py` |
| Token counters | `src/datoon/tokenizers.py` |
| CLI behavior | `src/datoon/cli.py` |
| Skill behavior | `skills/datoon/SKILL.md` |
| Human skill docs | `skills/datoon/README.md` |
| Main benchmark inputs | `benchmarks/payloads.json` |
| README benchmark table | `benchmarks/run.py --update-readme` |
| Agent eval report | `scripts/summarize_agent_skill_eval.py` |

## Mirrored Files

`skills/datoon/SKILL.md` is mirrored to:

- `SKILL.md`
- `datoon/SKILL.md`
- `plugins/datoon/skills/datoon/SKILL.md`
- `datoon.skill` archive member `datoon/SKILL.md`

Do not hand-edit mirrors unless the task is specifically to repair sync. Prefer editing `skills/datoon/SKILL.md`, then syncing mirrors through the workflow or an explicit patch.

Validate sync:

```bash
uv run python scripts/validate_skill_sync.py
```

CI workflow:

```text
.github/workflows/validate-artifacts.yml
```

It runs on pull requests and pushes to `main`. The old auto-sync-on-main flow was removed; PRs must include updated mirrors and `datoon.skill` before merge.

## Plugin Version

The `version` in `.claude-plugin/plugin.json`, `plugins/datoon/.codex-plugin/plugin.json` and `scripts/validate_plugin_metadata.py` is the plugin's own version, not the package version (owner, 2026-12-23). Bump it by hand, in all three places, only when the plugin itself changes. The plugin descriptions keep the "JSON-to-TOON" wording: the skill converts JSON only.

## Critical Invariants

- Never change semantic values or key names during conversion.
- Invalid JSON must fail loudly.
- An encoder failure must not break auto mode; fallback to JSON unless `force=True`.
- `--force` is for controlled experiments and should bypass gating, not hide conversion errors.
- Auto mode skips before conversion when analysis rejects the payload, and skips after conversion when estimated savings are below `min_savings_ratio`.
- Keep skip reasons user-facing, specific, and stable enough for CLI troubleshooting.
- Token counts are estimates, whichever tokenizer produced them (`claude:` counts included). Be precise about whether a number is payload-token estimate, visible output estimate, or real model usage, and name the tokenizer it came from.
- Only the `auto` tokenizer falls back silently; an explicit spec with a missing package or credentials must raise `DatoonError`, in auto and force mode alike.
- Benchmarks in README must come from committed scripts/artifacts.
- Keep generated caches out of commits: `.venv/`, `.pytest_cache/`, `.ruff_cache/`, `__pycache__/`, local benchmark result JSON under `benchmarks/results/`.

## Test Commands

```bash
uv sync --all-extras
uv run pytest
uv run --with mypy mypy src/datoon
uv run python scripts/validate_skill_sync.py
uv run python scripts/validate_plugin_metadata.py
uvx pre-commit run --all-files
```

CI (`tests.yml`) runs the suite on Python 3.12, 3.13 and 3.14 with every extra at the newest allowed version (`uv run --isolated --resolution highest --with ".[dev,all]"`), once on Python 3.12 with every direct dependency at its floor (`--resolution lowest-direct`), once on the exact `uv.lock` versions with coverage (`--cov-fail-under=88`), and `mypy`. The newest-versions jobs catch a breaking release of an optional dependency (tokenizers 1.0 broke `hf:` while the lock still pinned 0.23); the lowest job proves the floors.

Floors must install from wheels on the oldest supported Python. `pyyaml>=6.0.1` (6.0 has no cp312 wheel and does not build with Cython 3) and `numbers-parser>=4.10.5` (older releases pin `regex<2023`, `pendulum<3` or `python-snappy<0.7`, none of which have cp312 wheels) were raised for that reason; no version that installs from wheels on Python 3.12+ was dropped.

Conversion is pure Python (`toon-format`); no Node.js is needed for tests.

## Benchmark Commands

```bash
PYTHONPATH=src python benchmarks/run.py --dry-run
PYTHONPATH=src python benchmarks/run.py
PYTHONPATH=src python benchmarks/run.py --update-readme
python scripts/summarize_agent_skill_eval.py
```

`scripts/ab_skill_benchmark.py` calls the Claude CLI and can use real token/cost telemetry when the local Claude setup supports it. Do not run it casually without checking budget and plugin state.

## Release Flow

The release workflow runs on pushes to `main`:

```text
.github/workflows/release.yml
```

Artifact validation runs as a separate required CI check before merge. The release workflow assumes `main` is already consistent and then runs semantic-release. PyPI publish runs from GitHub Releases through:

```text
.github/workflows/publish.yml
```

Use Conventional Commits so semantic-release can classify changes correctly.

semantic-release must not commit to `main`: the `protect-main` ruleset requires PRs and signed commits, and its only bypass is the admin role, which `GITHUB_TOKEN` lacks. So `.releaserc.yaml` has no `@semantic-release/git` or `@semantic-release/changelog`; the release job only pushes the `vX.Y.Z` tag and creates the GitHub Release. Releases from 2026-12-16 to 2026-12-17 failed with `GH013 ... refs/heads/main` for this reason. `CHANGELOG.md` is frozen at 3.1.0; release notes live in GitHub Releases. The package version comes from the tag (`dynamic = ["version"]`), so no version-bump commit is needed.

## Installer

`install.sh` wraps `scripts/install.py` and supports `--dry-run`, `--install`, and `--uninstall` for the `claude` and `codex` targets. Keep installer behavior testable in Python helpers; the shell script should stay a thin wrapper.

User-facing installer docs must stay explicit about the write surface:

- `claude` runs Claude Code plugin commands and leaves file ownership to Claude Code;
- `codex` defaults to `.agents/plugins/marketplace.json` and manages only the `plugins[]` entry named `datoon`.

Config writes must:

- preserve unrelated JSON entries;
- create timestamped backups before overwriting existing files;
- remove only `datoon`-owned entries on uninstall;
- keep dry-run side-effect free.

Security and privacy docs should state that the installer does not read or upload user payloads, but selected targets may call external tooling: Claude Code through `claude plugin ...`, Python package resolution through `uvx`; TOON conversion runs in-process through the `toon-format` package and calls no external tooling.

## Known Gaps

- The saved subagent eval reports payload-token savings, not full end-to-end model token savings.
- The 2026-12-23 health and security audit is `docs/audit/2026-12-23.md`: findings F1–F12, proposals P1–P2 and the fix order. Mark a finding fixed there in the PR that fixes it.
- HF tests use a fake tokenizer; the real `tokenizers` API changed in 1.0 (`compile()`), so test against a real in-process tokenizer too.

## CI Hardening

Checked with Plumber (`plumber analyze`, getplumber.io; CI/CD config only, not code or dependency scanning):

- Every action, `actions/*` included, is pinned to a full commit SHA with an exact version comment (`# v7.0.1`); Dependabot bumps them in one grouped PR.
- semantic-release is pinned in `.github/release/package.json` + `package-lock.json` and installed with `npm ci`; `release.yml` must not use `npx` with unpinned packages. 25.x is the last line that runs on Node 22 (26.x needs Node >= 26.13); bump Node in `release.yml` together with a 26.x bump.
- `zizmor` fails the Workflow lint check on findings. Suppress only with an inline `# zizmor: ignore[...]` and a comment saying why (see `publish.yml`, `workflow_run`).
- Permissions are `contents: read` at workflow level; write scopes (`contents`, `id-token`, `pages`, `attestations`, `security-events`) are granted per job.
- `scorecard.yml` runs OpenSSF Scorecard weekly and on pushes to `main`, uploading SARIF to code scanning. CodeQL uses default setup, so there is no CodeQL workflow file (an advanced CodeQL workflow would conflict with it).
- `publish.yml` attests build provenance (`actions/attest-build-provenance`) and publishes with trusted publishing, which also uploads PEP 740 attestations.
- Every `actions/checkout` sets `persist-credentials: false`. Workflows need no git push via persisted token (semantic-release uses `GITHUB_TOKEN` env).
- Every workflow declares `permissions:` (default `contents: read`).
- Tag ruleset `protect-tags` (repo setting, all tags) restricts only deletion and non-fast-forward. Plumber ISSUE-510 stays open (score 90/100) by owner decision, 2026-12-17: it also wants Restrict creations/updates, but those block semantic-release, which pushes tags with `GITHUB_TOKEN`. Verified with a probe PR (#91): `GH013 ... Cannot create ref due to creations being restricted.` Personal repos cannot add GitHub Actions to the bypass list; the alternative (deploy key or GitHub App in bypass) was rejected as a long-lived write secret. Do not enable those two rules without changing how `release.yml` pushes tags.
- CodeQL default setup (python, actions) is enabled.
- Dependabot alerts, security updates, secret scanning and push protection are enabled (owner, 2026-12-17). Alerts are on transitive deps in `uv.lock`; fix with `uv lock --upgrade-package <name>` and confirm with `uv export --all-extras --no-hashes --no-emit-project > req.txt && uvx pip-audit -r req.txt --no-deps --disable-pip`.
