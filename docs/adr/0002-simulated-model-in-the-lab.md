# 2. A simulated model in the lab, a real one behind the API

Status: accepted

## Context
Comparing twelve designs on 18,000 calls each with a hosted model would cost money, take hours and not repeat: two
runs would not hear the same answers. The comparison needs the same luck for every design.

## Decision
The lab uses `SimulatedModel`: it knows the call's true intent and gets it right at `model_fallback_accuracy`, and it
drafts a risky sentence at `sentence_violation`, using phrasings in `world/language.py`. It records what it drafted,
so the lab can score what the caller heard. The API uses the same `Model` interface against Azure OpenAI or Mistral
(`llm/`).

## Consequences
The results measure the agent's structure (policy, read-back, guardrail, handover), not a particular model's quality.
Before launch, the same replay should run with the production model in shadow mode on recorded, consented calls.
