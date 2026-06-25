# Acceptance Criteria — council-of-claude

## Core Deliberation Engine (scripts/council.py)

- [ ] Accepts a question string and context string as input arguments
- [ ] Queries N models in parallel via OpenRouter API (async httpx)
- [ ] Executes 3 stages: Stage 1 (independent), Stage 2 (cross-pollination), Stage 3 (chairman synthesis)
- [ ] Stage 1: Each model receives a persona-specific system prompt + the question + context
- [ ] Stage 1: Models execute in parallel with no visibility of each other's responses
- [ ] Stage 2: All Stage 1 outputs are anonymized (Response A, B, C — no model names revealed)
- [ ] Stage 2: Each model receives ALL anonymized Stage 1 outputs and produces convergence tags
- [ ] Stage 2: Convergence tags are one of: ADOPT, MERGE, DEFEND, CHALLENGE (per response)
- [ ] Stage 3: Chairman model receives all Stage 1 + Stage 2 outputs and produces synthesis
- [ ] Stage 3: Synthesis includes: recommendation, consensus, dissent, preserved gems, confidence (0-1)
- [ ] Outputs valid "Illuminated Minutes" Markdown format
- [ ] Appends deliberation to chronicle file (`~/.council-of-claude/chronicle.md`)
- [ ] Supports `--mode` flag with values: council, braintrust, researcher, general
- [ ] Supports `--seats` flag (integer, 2-5)
- [ ] Supports `--complexity` flag: full (frontier models), simple (cheaper models)
- [ ] Reads `OPENROUTER_API_KEY` from environment
- [ ] Reads `COUNCIL_MODELS` from environment (comma-separated, overrides defaults)
- [ ] Reads `COUNCIL_CHAIRMAN` from environment (overrides default chairman model)
- [ ] Handles model timeout (120s) gracefully — continue with remaining models if quorum met
- [ ] Reports total tokens and estimated cost in output footer
- [ ] Exits with code 0 on success, non-zero on failure
- [ ] Runs with `--check` flag to verify API key and model availability without running deliberation

## Persona System (personas/)

- [ ] Council mode uses: Reframer, Devil's Advocate, Dreamer, Operator
- [ ] Braintrust mode uses: Builder, Skeptic, Dreamer, Operator
- [ ] Researcher mode uses: Methodologist, Domain Expert, Critical Reviewer, Statistician
- [ ] General mode uses: Pragmatist, Skeptic, Strategist, Architect
- [ ] Each persona has a distinct system prompt that shapes its perspective
- [ ] Persona files are standalone Markdown readable by humans

## Output Format (Illuminated Minutes)

- [ ] Includes header with: topic, date, mode, model count, confidence score
- [ ] Stage 1 section shows each persona's response with persona name + model provider
- [ ] Stage 2 section includes convergence map table (response × tag)
- [ ] Stage 2 section includes "Key Moves" summary
- [ ] Synthesis section has: Recommendation, Consensus, Dissent, Preserved Gems
- [ ] Footer has: token count, estimated cost, duration

## Skill Interface (SKILL.md)

- [ ] Contains valid YAML frontmatter with `name` and `description` fields
- [ ] `name` field is lowercase kebab-case, 1-64 chars
- [ ] `description` field is 1-1024 chars, describes what/when
- [ ] Body contains instructions for the invoking agent
- [ ] Includes intelligent routing logic (classify query → select config)
- [ ] References scripts/council.py for execution

## Plugin Manifest (.claude-plugin/marketplace.json)

- [ ] Valid JSON with name, owner, metadata, plugins fields
- [ ] References the skill directory correctly

## Setup

- [ ] `scripts/setup.sh` creates venv, installs httpx + python-dotenv
- [ ] Setup prompts for OpenRouter API key (or reads from env)
- [ ] `--check` flag verifies setup works end-to-end

## Repository Files

- [ ] README.md exists with hero example and install instructions
- [ ] LICENSE file exists (MIT)
- [ ] CHANGELOG.md exists
- [ ] All persona .md files exist in personas/
- [ ] references/convergence-protocol.md explains the tag system
- [ ] references/configuration.md lists all env vars and options
