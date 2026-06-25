# Configuration Reference

All council behavior is controlled via environment variables.

## Required

### OPENROUTER_API_KEY

**Type**: String  
**Required**: Yes  
**Default**: None

Your OpenRouter API key. Get one at https://openrouter.ai/

```bash
export OPENROUTER_API_KEY="sk-or-v1-..."
```

## Optional Overrides

### COUNCIL_MODELS

**Type**: Comma-separated string  
**Required**: No  
**Default**: Based on complexity setting

Override the default model list. Useful for testing with specific models or using custom model combinations.

```bash
export COUNCIL_MODELS="anthropic/claude-sonnet-4.6,openai/gpt-5.4,google/gemini-3.1-pro-preview"
```

When set, this overrides both `full` and `simple` complexity settings.

### COUNCIL_CHAIRMAN

**Type**: String  
**Required**: No  
**Default**: `google/gemini-3.1-pro-preview`

Override the chairman model used for Stage 3 synthesis.

```bash
export COUNCIL_CHAIRMAN="anthropic/claude-opus-4.5"
```

The chairman should be a strong reasoning model since it synthesizes all perspectives.

### COUNCIL_CHRONICLE_PATH

**Type**: File path  
**Required**: No  
**Default**: `~/.council-of-claude/chronicle.md`

Override where deliberation outputs are logged.

```bash
export COUNCIL_CHRONICLE_PATH="$HOME/projects/my-project/council-log.md"
```

The directory will be created if it doesn't exist. Each deliberation appends to this file.

## Default Model Lists

### Full Complexity (FRONTIER_MODELS)

```python
[
    "anthropic/claude-sonnet-4.6",
    "openai/gpt-5.4",
    "google/gemini-3.1-pro-preview",
    "x-ai/grok-4.20",
]
```

Use for high-stakes decisions. Higher quality reasoning, higher cost.

### Simple Complexity (SIMPLE_MODELS)

```python
[
    "anthropic/claude-haiku-4.5",
    "openai/gpt-5-mini",
    "google/gemini-3-flash-preview",
    "x-ai/grok-4.3",
]
```

Use for quicker/cheaper deliberation or when testing.

## Timeouts

**Per-model timeout**: 120 seconds  
**Setup check timeout**: 10 seconds

Hardcoded in the script. Models that timeout return `None` and deliberation continues with remaining models.

## Reasoning Effort

- **Stage 1**: `high` — Independent analysis requires deep thinking
- **Stage 2**: `low` — Convergence tagging is categorization, not generation
- **Stage 3**: `high` — Synthesis requires careful integration

These are set per-stage and not configurable via environment variables.

## API Endpoint

**Base URL**: `https://openrouter.ai/api/v1`

Used for:
- `POST /chat/completions` — All three stages
- `GET /models` — Setup verification

Not configurable.

## Chronicle Behavior

- Creates directory and file if they don't exist
- Appends after every successful deliberation
- Each entry is separated by blank lines
- No rotation or size limits (grows indefinitely)

For production use, consider rotating the chronicle periodically or using a logging service.

## Verification

Test your configuration:

```bash
python3 -c "import asyncio; from council import check_setup; print(asyncio.run(check_setup()))"
```

Returns `True` if API key is valid, `False` otherwise.

## Cost Estimation

Approximate costs (varies by response length and model pricing):

| Complexity | Stage 1 | Stage 2 | Stage 3 | Total |
|------------|---------|---------|---------|-------|
| Full       | $1.50   | $0.30   | $0.20   | ~$2.00 |
| Simple     | $0.30   | $0.10   | $0.05   | ~$0.45 |

Stage 1 is most expensive (4 models with high reasoning). Use `simple` complexity for cost-sensitive use cases.
