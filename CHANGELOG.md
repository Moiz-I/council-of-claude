# Changelog

All notable changes to Council of Claude will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-06-24

### Added
- Initial release of Council of Claude
- 3-stage deliberation engine: independent → cross-pollinate → synthesize
- 4 persona modes: council, braintrust, researcher, general
- ADOPT/MERGE/DEFEND/CHALLENGE convergence protocol for Stage 2
- OpenRouter multi-model support across 4 providers (Anthropic, OpenAI, Google, X.AI)
- Illuminated Minutes output format with structured synthesis
- Append-only chronicle at `~/.council-of-claude/chronicle.md`
- Graceful degradation for model timeouts
- Environment variable configuration (COUNCIL_MODELS, COUNCIL_CHAIRMAN, COUNCIL_CHRONICLE_PATH)
- Setup verification via `check_setup()` function
- Agent Skills standard support (SKILL.md)
- Claude Code plugin marketplace support (.claude-plugin/marketplace.json)
- Full test suite with 19 tests covering all stages and edge cases
- Comprehensive documentation (README, SKILL.md, persona docs, reference docs)
- MIT license

### Technical Details
- Single-file engine (~500 LOC) at `scripts/council.py`
- Async HTTP via httpx to OpenRouter API
- 120s timeout per model with graceful handling
- Reasoning effort: high (Stage 1), low (Stage 2), high (Stage 3)
- Response anonymization in Stage 2 to eliminate model bias
- Regex-based convergence tag parsing
- Chronicle auto-creation with directory setup

[1.0.0]: https://github.com/moiz/council-of-claude/releases/tag/v1.0.0
