# Convergence Protocol

The convergence protocol is Stage 2's mechanism for structured deliberation. After models produce independent perspectives in Stage 1, they review anonymized peer responses and tag each one.

## The Four Tags

### ADOPT

**Meaning**: "I fully agree with this response and adopt it as my own position."

**Use when**: Another perspective articulates your view better than you did, or reveals something you missed that fundamentally changes your position.

**Example**: "Response B: ADOPT — This framing of the ACID compliance requirement is exactly right and more precise than my initial take."

### MERGE

**Meaning**: "I want to combine elements of this response with my original position."

**Use when**: Another perspective has valid points that complement rather than replace your view. You're synthesizing.

**Example**: "Response C: MERGE — Their cost analysis is valuable; combining it with my scalability focus gives a more complete picture."

### DEFEND

**Meaning**: "I maintain my original position against this response."

**Use when**: You've considered their argument but still believe your original position is stronger. Not dismissive—you're holding ground after consideration.

**Example**: "Response A: DEFEND — While they raise valid operational concerns, the long-term architectural benefits I outlined still outweigh them."

### CHALLENGE

**Meaning**: "I see a fundamental flaw in this response."

**Use when**: Another perspective contains a critical error, faulty assumption, or dangerous recommendation. This is the strongest disagreement.

**Example**: "Response D: CHALLENGE — This assumes linear scaling, but the system has known bottlenecks at 5k QPS that make this approach unviable."

## Format Rules

Each model must tag EVERY peer response with exactly ONE tag:

```
Response A: [TAG] — [explanation]
Response B: [TAG] — [explanation]
Response C: [TAG] — [explanation]
```

After tagging all responses, provide an **UPDATED POSITION** that reflects your synthesis.

## Why Anonymization Matters

Stage 1 responses are anonymized (Response A, B, C...) so models:
- React to ideas, not model identities
- Can't defer to "Claude said X so it must be right"
- Must engage with the substance of arguments

The Chairman sees full attribution in Stage 3 for synthesis context.

## Stage 2 Reasoning Effort

Stage 2 uses **low reasoning effort** (vs high for Stage 1 and 3) because:
- The cognitive work is categorization, not generation
- We want fast convergence mapping
- The hard thinking already happened in Stage 1

This keeps costs down and latency reasonable while preserving deliberation quality.

## Reading Convergence Maps

The output shows tag counts:

```
**ADOPT**: 3 instances
**MERGE**: 5 instances
**DEFEND**: 2 instances
**CHALLENGE**: 1 instance
```

This reveals deliberation dynamics:
- High ADOPT → strong consensus forming
- High MERGE → complementary perspectives being synthesized
- High CHALLENGE → fundamental disagreements to resolve
- High DEFEND → stable positions, potential stalemate

The Chairman uses this map to understand where agreement and friction lie.
