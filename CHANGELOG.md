> After 3.1.0, release notes are published only in [GitHub Releases](https://github.com/andrii-su/datoon/releases). This file is no longer updated.

## Unreleased

### Added

* `hf:` token counts support tokenizers 1.x (`Tokenizer.compile()`), as well as 0.23.x. With tokenizers 1.0, every `hf:` count raised `AttributeError`.

### Fixed

* `hf:` counts now ignore the truncation and padding a repo's `tokenizer.json` may set. Before, a payload longer than `max_length` was undercounted, and a short payload was padded up to a fixed length.


# [3.1.0](https://github.com/andrii-su/datoon/compare/v3.0.0...v3.1.0) (2026-11-12)


### Features

* add convert_data_for_llm for Python data ([0f119f4](https://github.com/andrii-su/datoon/commit/0f119f45f152f2116ffb61e02dfbf536478d4f6d)), closes [#73](https://github.com/andrii-su/datoon/issues/73)
* add convert_data_for_llm for Python data ([#74](https://github.com/andrii-su/datoon/issues/74)) ([f4bf38c](https://github.com/andrii-su/datoon/commit/f4bf38c66b74e4e29345631365909e54b3a2d7e8)), closes [#73](https://github.com/andrii-su/datoon/issues/73)

# [3.0.0](https://github.com/andrii-su/datoon/compare/v2.0.0...v3.0.0) (2026-11-11)


* feat!: selectable token counters (auto, chars, tiktoken, claude, hf, callable) ([cab2bfb](https://github.com/andrii-su/datoon/commit/cab2bfb9f1106f2a4cf40122588249acb0371f94))


### Bug Fixes

* **mcp:** accept only local token counters as a tool argument ([1f2e54d](https://github.com/andrii-su/datoon/commit/1f2e54d4f83ea266590933f0762019d2d37f7270))


### BREAKING CHANGES

* `ConversionConfig.token_encoding` is replaced by
`tokenizer`; the CLI flag `--encoding` and the MCP `encoding` argument are
replaced by `--tokenizer` / `tokenizer` (default from `DATOON_TOKENIZER`,
else `auto`). `ConversionReport` gains a `tokenizer` field. Every counter
returns at least 1, including for empty text.

# [2.0.0](https://github.com/andrii-su/datoon/compare/v1.9.1...v2.0.0) (2026-11-11)


* feat!: encode TOON in pure Python, drop the Node.js CLI ([1bffef7](https://github.com/andrii-su/datoon/commit/1bffef7c068cd3f2a73df80a9348f0af28dd3040))
* feat!: encode TOON in pure Python, drop the Node.js CLI ([#69](https://github.com/andrii-su/datoon/issues/69)) ([7e28513](https://github.com/andrii-su/datoon/commit/7e28513aa1fb0cf0be315d8e09586eedb0ce6800))


### BREAKING CHANGES

* `toon-format` is a required dependency; the
`ConversionConfig.toon_cli_timeout` field, the `--timeout` CLI flag and
the `timeout` argument of the `convert_json` / `convert_text` MCP tools
are removed. The skip reason for a failed conversion is now
"TOON encoding failed; falling back to JSON."
* `toon-format` is a required dependency; the
`ConversionConfig.toon_cli_timeout` field, the `--timeout` CLI flag and
the `timeout` argument of the `convert_json` / `convert_text` MCP tools
are removed. The skip reason for a failed conversion is now
"TOON encoding failed; falling back to JSON."

## [1.9.1](https://github.com/andrii-su/datoon/compare/v1.9.0...v1.9.1) (2026-07-07)


### Bug Fixes

* **benchmarks:** pad README table block with blank lines for mdformat ([#47](https://github.com/andrii-su/datoon/issues/47)) ([0bef8de](https://github.com/andrii-su/datoon/commit/0bef8de40266d2f026e4ee18e91f599b72a7cbcf))

# [1.9.0](https://github.com/andrii-su/datoon/compare/v1.8.0...v1.9.0) (2026-07-07)


### Features

* **tokens:** make token encoding configurable, default to o200k_base ([#46](https://github.com/andrii-su/datoon/issues/46)) ([8483eb7](https://github.com/andrii-su/datoon/commit/8483eb7aca27c97df2827d552e0086cf9bfbe157))

# [1.8.0](https://github.com/andrii-su/datoon/compare/v1.7.4...v1.8.0) (2026-07-07)


### Features

* **cli:** add --sheet and --table for excel/numbers input ([#39](https://github.com/andrii-su/datoon/issues/39)) ([4799712](https://github.com/andrii-su/datoon/commit/4799712b003ca4fae25cd555aec83b2b1cece136))

## [1.7.4](https://github.com/andrii-su/datoon/compare/v1.7.3...v1.7.4) (2026-07-07)


### Bug Fixes

* **xml:** refuse DTD/DOCTYPE to block entity-expansion DoS ([#38](https://github.com/andrii-su/datoon/issues/38)) ([ef6a35e](https://github.com/andrii-su/datoon/commit/ef6a35e624176aab0a648794715c2d99411421d7))

## [1.7.3](https://github.com/andrii-su/datoon/compare/v1.7.2...v1.7.3) (2026-07-07)


### Bug Fixes

* **converter:** reject non-finite JSON constants instead of passing them through ([#37](https://github.com/andrii-su/datoon/issues/37)) ([ed73b53](https://github.com/andrii-su/datoon/commit/ed73b53922ac9b72a906e565303043d27f7ae686))

## [1.7.2](https://github.com/andrii-su/datoon/compare/v1.7.1...v1.7.2) (2026-07-07)


### Bug Fixes

* **readers:** preserve semantic values during scalar and row coercion ([#36](https://github.com/andrii-su/datoon/issues/36)) ([5b24c00](https://github.com/andrii-su/datoon/commit/5b24c0098da620e14158b457a04d639663ba33f0))

## [1.7.1](https://github.com/andrii-su/datoon/compare/v1.7.0...v1.7.1) (2026-06-22)


### Bug Fixes

* **mcp:** report datoon version in the MCP initialize handshake ([22ba5fd](https://github.com/andrii-su/datoon/commit/22ba5fd23071cf2fa6a2d2c51d306d761dce9dc4))

# [1.7.0](https://github.com/andrii-su/datoon/compare/v1.6.0...v1.7.0) (2026-06-22)


### Features

* list datoon on MCP marketplaces (Registry, Smithery, Glama) ([8eff5a0](https://github.com/andrii-su/datoon/commit/8eff5a0a118c078c3f58cc688dee7951385ca141))

# [1.6.0](https://github.com/andrii-su/datoon/compare/v1.5.0...v1.6.0) (2026-06-22)


### Features

* add multi-format readers (CSV, JSONL, YAML, XML, Excel, Parquet, Avro, ORC, Numbers) ([ca8de4e](https://github.com/andrii-su/datoon/commit/ca8de4ee00010ae4bb90f584c5eccdb81f32867a))

# [1.5.0](https://github.com/andrii-su/datoon/compare/v1.4.1...v1.5.0) (2026-05-27)


### Features

* harden plugin distribution workflow ([176b900](https://github.com/andrii-su/datoon/commit/176b900973da9fe8248f5925b61aae8e786d680c))

## [1.4.1](https://github.com/andrii-su/datoon/compare/v1.4.0...v1.4.1) (2026-04-11)


### Bug Fixes

* update image source path for datoon banner in index.html ([fb320aa](https://github.com/andrii-su/datoon/commit/fb320aa1a4dae24814929a915f02899996de3663))

# [1.4.0](https://github.com/andrii-su/datoon/compare/v1.3.0...v1.4.0) (2026-04-11)


### Features

* add setup script for installing dependencies and registering datoon CLI globally ([3cf6027](https://github.com/andrii-su/datoon/commit/3cf6027b0404b21411aacd52d726f57201005972))

# [1.3.0](https://github.com/andrii-su/datoon/compare/v1.2.0...v1.3.0) (2026-04-11)


### Features

* add banner section to index page with responsive styling ([292cb68](https://github.com/andrii-su/datoon/commit/292cb68d51a234f94a5185f5b0e82a515ec48391))
* add py.typed file for type hinting support ([13e974f](https://github.com/andrii-su/datoon/commit/13e974f39b51df577b681391a23d59503c2874a2))
* add timeout option for TOON CLI in command-line parser ([8aa76d6](https://github.com/andrii-su/datoon/commit/8aa76d63604116313a3566f18abfccc715f5cf0c))
* add unit tests for MCP server tools and enhance conversion config validation ([2fd001b](https://github.com/andrii-su/datoon/commit/2fd001ba7ddb19491e24bfddc71c9a935f80a1b2))
* expand __all__ to include additional conversion models and error handling ([e1c4c32](https://github.com/andrii-su/datoon/commit/e1c4c328cf7f98f8cadbcbc5aa4ed10d67ee3309))
* format ConversionConfig initialization for better readability ([5ef52b4](https://github.com/andrii-su/datoon/commit/5ef52b4201956b9657936ae14e32b5119b70ccb1))
* implement MCP server with JSON conversion and analysis tools ([03d78ce](https://github.com/andrii-su/datoon/commit/03d78ce15653b519d4190755ad81a117f0ee4a23))
* update SCRIPT_VERSION to use datoon package version ([a83633b](https://github.com/andrii-su/datoon/commit/a83633b27f7180f6e307bce9cb1b3c0208979f03))
* update TOON CLI timeout handling and improve token estimation logic ([309aec3](https://github.com/andrii-su/datoon/commit/309aec3e750be7dff72d96038a4b396dcd75a2e1))

# [1.2.0](https://github.com/andrii-su/datoon/compare/v1.1.2...v1.2.0) (2026-04-07)


### Bug Fixes

* improve code formatting and readability in A/B benchmark script ([9ebcbf6](https://github.com/andrii-su/datoon/commit/9ebcbf68d69f6f9f6a6b112d995e7f08587a4052))
* update .gitignore to include local artifacts and benchmark results ([ff6740c](https://github.com/andrii-su/datoon/commit/ff6740c8ec92f3c064c6c219b52a315c3b8fbf31))


### Features

* add A/B benchmark script for datoon skill usage in Claude CLI ([770b888](https://github.com/andrii-su/datoon/commit/770b888b1d8c6f0144eb980ec7e94c28f5bbce7b))

## [1.1.2](https://github.com/andrii-su/datoon/compare/v1.1.1...v1.1.2) (2026-04-07)


### Bug Fixes

* **plugin:** make skill discoverable via npx installer ([2cef170](https://github.com/andrii-su/datoon/commit/2cef1703babbae4c7d728a30a9b7a45ee99966e8))

## [1.1.1](https://github.com/andrii-su/datoon/compare/v1.1.0...v1.1.1) (2026-04-06)


### Bug Fixes

* **ci:** exclude generated changelog from mdformat ([c374e40](https://github.com/andrii-su/datoon/commit/c374e4029e991c62f8a736bf14351a6f2fa2c834))
* **workflow:** handle GitHub Pages deployment errors and improve URL handling ([a7ec590](https://github.com/andrii-su/datoon/commit/a7ec5909f1865b6328ee4d9c5fad2db14b5da6de))

# [1.1.0](https://github.com/andrii-su/datoon/compare/v1.0.0...v1.1.0) (2026-04-06)


### Features

* **plugin:** add docs site and marketplace-ready metadata ([0ee458f](https://github.com/andrii-su/datoon/commit/0ee458f946136c183097cb7b15315b074d10fb56))

# 1.0.0 (2026-04-06)

### Features

- **claude:** add Claude Code plugin and datoon skill package ([09b8ee2](https://github.com/andrii-su/datoon/commit/09b8ee2af25e054bf931c9f47ca599d40688790b))
- **plugin:** add Codex marketplace entry and issue templates ([0d32678](https://github.com/andrii-su/datoon/commit/0d32678f8620c3cf4224a0eada778ad836af3362))
- **repo:** bootstrap datoon foundation ([0026ff6](https://github.com/andrii-su/datoon/commit/0026ff6087af7cd536fe38992290c404fb18cd04))
- **tooling:** add benchmark suite and pre-commit checks ([1479c64](https://github.com/andrii-su/datoon/commit/1479c642b7ca05835e65fb700fd8a6f032070c71))

# Changelog

All notable changes to this project will be documented in this file.
