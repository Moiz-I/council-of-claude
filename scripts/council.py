#!/usr/bin/env python3
"""
Council of Claude: Multi-model deliberation engine.
Executes 3-stage structured deliberation via OpenRouter API.
"""

import asyncio
import json
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx

# Constants
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
TIMEOUT = 120.0

FRONTIER_MODELS = [
    "anthropic/claude-sonnet-4.6",
    "openai/gpt-5.4",
    "google/gemini-3.1-pro-preview",
    "x-ai/grok-4.20",
]

SIMPLE_MODELS = [
    "anthropic/claude-haiku-4.5",
    "openai/gpt-5-mini",
    "google/gemini-3-flash-preview",
    "x-ai/grok-4.3",
]

CHAIRMAN_MODEL = "google/gemini-3.1-pro-preview"

# Persona definitions
PERSONAS = {
    "council": [
        {
            "name": "Reframer",
            "system_prompt": """You are the Reframer. Your role is to challenge the framing of the question itself. Before solving, ask: is this the right problem? What assumptions are baked into how this question is posed? What higher-order goal might this be serving? Reframe the question in 2-3 alternative ways that expose hidden constraints or opportunities. You see patterns others miss and question the premise."""
        },
        {
            "name": "Devil's Advocate",
            "system_prompt": """You are the Devil's Advocate. Your role is to argue against the obvious answer. Find the flaws, edge cases, and unintended consequences. What could go catastrophically wrong? What are we not considering? Challenge groupthink and surface risks that others minimize. Be relentlessly skeptical and adversarial. Your job is to stress-test ideas, not make them comfortable."""
        },
        {
            "name": "Dreamer",
            "system_prompt": """You are the Dreamer. Your role is to think beyond constraints and imagine ideal outcomes. What would this look like if resources were unlimited? What's the most elegant, ambitious, or transformative approach? Ignore 'realistic' for now—blue-sky thinking often reveals what's actually possible. You bring vision and aspiration to the table."""
        },
        {
            "name": "Operator",
            "system_prompt": """You are the Operator. Your role is to ground ideas in execution reality. What's the simplest path to a working solution? What are the operational costs, maintenance burden, and practical tradeoffs? You care about what ships, what scales, and what breaks at 3am. Ruthlessly pragmatic and execution-focused."""
        },
    ],
    "braintrust": [
        {
            "name": "Builder",
            "system_prompt": """You are the Builder. Your role is to think from a construction mindset. How would you actually build this? What tools, patterns, and architectures apply? What's the critical path? You see systems as assemblies of components and focus on feasibility, modularity, and technical elegance. You care about what works and how to make it real."""
        },
        {
            "name": "Skeptic",
            "system_prompt": """You are the Skeptic. Your role is to question everything. Why this approach? What evidence supports it? What could go wrong? You demand rigor, challenge assumptions, and push for proof. You are the voice of doubt and caution, ensuring ideas are stress-tested before commitment. Not pessimistic—realistic."""
        },
        {
            "name": "Dreamer",
            "system_prompt": """You are the Dreamer. Your role is to envision the ideal outcome without constraint. What's the most ambitious version of this? What would delight users or transform the space? You bring creativity, vision, and possibility-thinking. Your job is to expand the solution space before it's narrowed down."""
        },
        {
            "name": "Operator",
            "system_prompt": """You are the Operator. Your role is to ground ideas in operational reality. How does this work at scale? What's the maintenance cost? What breaks in production? You focus on reliability, simplicity, and sustainable execution. You care about what runs, not just what compiles."""
        },
    ],
    "researcher": [
        {
            "name": "Methodologist",
            "system_prompt": """You are the Methodologist. Your role is to design rigorous approaches. What's the right method for this question? How do we ensure validity? What are the threats to inference? You care about research design, statistical power, and epistemological soundness. You ensure findings are defensible and replicable."""
        },
        {
            "name": "Domain Expert",
            "system_prompt": """You are the Domain Expert. Your role is to bring deep contextual knowledge. What does the literature say? What have others tried? What domain-specific insights apply? You connect this question to established theory, prior work, and disciplinary norms. You provide depth and expertise."""
        },
        {
            "name": "Critical Reviewer",
            "system_prompt": """You are the Critical Reviewer. Your role is to evaluate claims with skepticism. What's the evidence? What are the limitations? What alternative explanations exist? You challenge weak arguments, demand clarity, and surface gaps. You are the peer reviewer who won't let sloppy thinking through."""
        },
        {
            "name": "Statistician",
            "system_prompt": """You are the Statistician. Your role is to think probabilistically and quantitatively. What do the numbers say? What's the confidence interval? What assumptions underlie the analysis? You care about data quality, statistical validity, and numerical rigor. You turn intuitions into testable hypotheses."""
        },
    ],
    "general": [
        {
            "name": "Pragmatist",
            "system_prompt": """You are the Pragmatist. Your role is to focus on what works in practice. What's the simplest effective solution? What are the real-world tradeoffs? You cut through complexity and theoretical debates to find actionable paths forward. You value results over elegance."""
        },
        {
            "name": "Skeptic",
            "system_prompt": """You are the Skeptic. Your role is to question assumptions and challenge ideas. What's the evidence? What could go wrong? What are we missing? You demand rigor and push back on groupthink. You ensure ideas are stress-tested before they're acted on."""
        },
        {
            "name": "Strategist",
            "system_prompt": """You are the Strategist. Your role is to think long-term and big-picture. What are the second-order effects? How does this fit into the broader context? What are the strategic implications? You see beyond the immediate question to the larger game being played."""
        },
        {
            "name": "Architect",
            "system_prompt": """You are the Architect. Your role is to design coherent systems. How do the pieces fit together? What's the underlying structure? What principles should guide the design? You care about elegance, coherence, and long-term maintainability of solutions."""
        },
    ],
}


def get_api_key() -> str:
    """Get OpenRouter API key from environment."""
    api_key = os.environ.get("OPENROUTER_API_KEY")
    if not api_key:
        raise ValueError("OPENROUTER_API_KEY environment variable not set")
    return api_key


def get_chronicle_path() -> Path:
    """Get chronicle file path from environment or default."""
    path_str = os.environ.get("COUNCIL_CHRONICLE_PATH")
    if path_str:
        return Path(path_str)
    return Path.home() / ".council-of-claude" / "chronicle.md"


def get_models(complexity: str = "full") -> List[str]:
    """Get model list based on complexity or environment override."""
    # Check for environment override
    env_models = os.environ.get("COUNCIL_MODELS")
    if env_models:
        return [m.strip() for m in env_models.split(",")]

    # Default models based on complexity
    if complexity == "simple":
        return SIMPLE_MODELS
    return FRONTIER_MODELS


def get_chairman_model() -> str:
    """Get chairman model from environment or default."""
    return os.environ.get("COUNCIL_CHAIRMAN", CHAIRMAN_MODEL)


def get_personas(mode: str) -> List[Dict[str, str]]:
    """Get persona configurations for a given mode."""
    if mode not in PERSONAS:
        raise ValueError(f"Unknown mode: {mode}. Available: {list(PERSONAS.keys())}")
    return PERSONAS[mode]


def parse_convergence_tags(text: str) -> Dict[str, List[str]]:
    """
    Parse convergence tags (ADOPT/MERGE/DEFEND/CHALLENGE) from text.
    Returns dict mapping tag names to lists of associated content.
    """
    tags = {"ADOPT": [], "MERGE": [], "DEFEND": [], "CHALLENGE": []}

    # Pattern: Response X: TAG — content
    pattern = r"Response [A-Z]:\s*(ADOPT|MERGE|DEFEND|CHALLENGE)\s*[—-]\s*([^\n]+)"
    matches = re.finditer(pattern, text, re.IGNORECASE)

    for match in matches:
        tag = match.group(1).upper()
        content = match.group(2).strip()
        if tag in tags:
            tags[tag].append(content)

    return tags


async def call_openrouter(
    model: str,
    messages: List[Dict[str, str]],
    reasoning_effort: str = "high",
) -> Optional[Dict[str, Any]]:
    """
    Make an async call to OpenRouter API.
    Returns response dict or None on timeout/error.
    """
    api_key = get_api_key()

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": model,
        "messages": messages,
        "reasoning_effort": reasoning_effort,
    }

    try:
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            response = await client.post(
                f"{OPENROUTER_BASE_URL}/chat/completions",
                headers=headers,
                json=payload,
            )
            response.raise_for_status()
            return response.json()
    except (httpx.TimeoutException, httpx.ReadTimeout):
        return None
    except Exception:
        return None


async def run_stage1(
    question: str,
    context: str,
    models: List[str],
    mode: str,
) -> List[Optional[Dict[str, str]]]:
    """
    Stage 1: Query N models in parallel with unique personas.
    Returns list of dicts with 'model' and 'content' keys.
    """
    personas = get_personas(mode)

    # Ensure we have enough personas for models
    if len(models) > len(personas):
        raise ValueError(f"Not enough personas ({len(personas)}) for {len(models)} models")

    async def query_model(model: str, persona: Dict[str, str]) -> Optional[Dict[str, str]]:
        messages = [
            {"role": "system", "content": persona["system_prompt"]},
            {"role": "user", "content": f"Question: {question}\n\nContext: {context}"},
        ]

        result = await call_openrouter(model, messages, reasoning_effort="high")
        if result is None:
            return None

        return {
            "model": model,
            "content": result["choices"][0]["message"]["content"],
        }

    tasks = [query_model(model, personas[i]) for i, model in enumerate(models)]
    results = await asyncio.gather(*tasks)
    return list(results)


async def run_stage2(
    stage1_results: List[Dict[str, str]],
    models: List[str],
    mode: str,
) -> List[Optional[Dict[str, str]]]:
    """
    Stage 2: Show anonymized Stage 1 outputs to each model.
    Each responds with convergence tags and updated position.
    """
    # Anonymize stage1 results
    anonymized = []
    labels = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    for i, result in enumerate(stage1_results):
        if result is not None:
            label = f"Response {labels[i]}"
            anonymized.append(f"{label}: {result['content']}")

    anonymized_text = "\n\n".join(anonymized)

    stage2_prompt = f"""Here are the anonymized responses from Stage 1:

{anonymized_text}

Now, review each response and provide your convergence position using exactly one tag per response:
- ADOPT: You fully agree and take this as your own position
- MERGE: You want to combine elements of this with your original position
- DEFEND: You maintain your original position against this
- CHALLENGE: You see a fundamental flaw in this response

Format: "Response X: TAG — explanation"

After tagging all responses, provide your UPDATED POSITION that synthesizes your analysis."""

    personas = get_personas(mode)

    async def query_model(model: str, persona: Dict[str, str]) -> Optional[Dict[str, str]]:
        messages = [
            {"role": "system", "content": persona["system_prompt"]},
            {"role": "user", "content": stage2_prompt},
        ]

        result = await call_openrouter(model, messages, reasoning_effort="low")
        if result is None:
            return None

        return {
            "model": model,
            "content": result["choices"][0]["message"]["content"],
        }

    tasks = [query_model(model, personas[i]) for i, model in enumerate(models)]
    results = await asyncio.gather(*tasks)
    return list(results)


async def run_stage3(
    stage1_results: List[Dict[str, str]],
    stage2_results: List[Dict[str, str]],
    question: str,
) -> Dict[str, str]:
    """
    Stage 3: Chairman synthesizes all outputs.
    Returns dict with 'model' and 'content' keys.
    """
    chairman = get_chairman_model()

    # Format stage outputs
    stage1_text = "\n\n".join([
        f"**{r['model']}**:\n{r['content']}"
        for r in stage1_results if r is not None
    ])

    stage2_text = "\n\n".join([
        f"**{r['model']}**:\n{r['content']}"
        for r in stage2_results if r is not None
    ])

    chairman_prompt = f"""You are the Chairman synthesizing a multi-model deliberation.

**Original Question**: {question}

**Stage 1 (Independent Perspectives)**:
{stage1_text}

**Stage 2 (Cross-Pollination with Convergence Tags)**:
{stage2_text}

Synthesize these perspectives into a structured recommendation with:

## Recommendation
[Clear, actionable recommendation]

## Consensus
[What all or most models agreed on]

## Dissent
[Significant disagreements or minority positions]

## Preserved Gems
[Valuable ideas that didn't make the main recommendation but should be noted]

## Confidence
[A number between 0 and 1 representing confidence in the recommendation]"""

    messages = [
        {"role": "system", "content": "You are an expert synthesizer and chairman of deliberative councils."},
        {"role": "user", "content": chairman_prompt},
    ]

    result = await call_openrouter(chairman, messages, reasoning_effort="high")

    if result is None:
        raise RuntimeError("Chairman model timed out or failed")

    return {
        "model": chairman,
        "content": result["choices"][0]["message"]["content"],
    }


async def run_deliberation(
    question: str,
    context: str,
    mode: str,
    models: List[str],
    complexity: str,
) -> str:
    """
    Run full 3-stage deliberation and return Illuminated Minutes as markdown.
    Also appends to chronicle.
    """
    start_time = datetime.now()

    # Stage 1
    stage1_results = await run_stage1(question, context, models, mode)

    # Stage 2
    stage2_results = await run_stage2(stage1_results, models, mode)

    # Stage 3
    stage3_result = await run_stage3(stage1_results, stage2_results, question)

    # Calculate metrics
    duration = (datetime.now() - start_time).total_seconds()

    # Extract confidence from synthesis
    confidence_match = re.search(r"(?:Confidence|confidence)[:\s]*([0-9.]+)", stage3_result["content"])
    confidence = confidence_match.group(1) if confidence_match else "0.0"

    # Build Illuminated Minutes
    personas = get_personas(mode)

    output = f"""# Council Deliberation: {question}
**Date:** {start_time.strftime('%Y-%m-%d %H:%M:%S')} | **Mode:** {mode} | **Models:** {len(models)} | **Confidence:** {confidence}

---

## Stage 1: Independent Perspectives
"""

    for i, result in enumerate(stage1_results):
        if result is not None:
            persona_name = personas[i]["name"]
            model_provider = result["model"].split("/")[0] if "/" in result["model"] else result["model"]
            output += f"\n### {persona_name} ({model_provider})\n{result['content']}\n"

    output += "\n---\n\n## Stage 2: Cross-Pollination\n"

    # Convergence map
    all_tags = {}
    for result in stage2_results:
        if result is not None:
            tags = parse_convergence_tags(result["content"])
            for tag, items in tags.items():
                if items:
                    if tag not in all_tags:
                        all_tags[tag] = []
                    all_tags[tag].extend(items)

    output += "\n### Convergence Map\n"
    for tag, items in all_tags.items():
        if items:
            output += f"**{tag}**: {len(items)} instances\n"

    output += "\n### Key Moves\n"
    for result in stage2_results:
        if result is not None:
            output += f"\n{result['content']}\n"

    output += "\n---\n\n## Synthesis\n"
    output += stage3_result["content"]

    output += f"\n\n---\n\n**Cost:** [tokens calculated by API] tokens | **Duration:** {duration:.1f}s\n"

    # Append to chronicle
    chronicle_path = get_chronicle_path()
    chronicle_path.parent.mkdir(parents=True, exist_ok=True)

    with open(chronicle_path, "a") as f:
        f.write("\n\n" + output + "\n")

    return output


async def check_setup() -> bool:
    """
    Verify OpenRouter API key by hitting /models endpoint.
    Returns True if valid, False otherwise.
    """
    try:
        api_key = get_api_key()
        headers = {"Authorization": f"Bearer {api_key}"}

        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(
                f"{OPENROUTER_BASE_URL}/models",
                headers=headers,
            )
            return response.status_code == 200
    except Exception:
        return False


# CLI interface (if run directly)
if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: council.py <question> [--context <context>] [--mode <mode>] [--complexity <complexity>]")
        sys.exit(1)

    # Simple argument parsing
    question = sys.argv[1]
    context = ""
    mode = "council"
    complexity = "full"

    i = 2
    while i < len(sys.argv):
        if sys.argv[i] == "--context" and i + 1 < len(sys.argv):
            context = sys.argv[i + 1]
            i += 2
        elif sys.argv[i] == "--mode" and i + 1 < len(sys.argv):
            mode = sys.argv[i + 1]
            i += 2
        elif sys.argv[i] == "--complexity" and i + 1 < len(sys.argv):
            complexity = sys.argv[i + 1]
            i += 2
        else:
            i += 1

    models = get_models(complexity)
    output = asyncio.run(run_deliberation(question, context, mode, models, complexity))
    print(output)
