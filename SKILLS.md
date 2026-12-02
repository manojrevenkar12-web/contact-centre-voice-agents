# SKILLS.md

Repeatable tasks in this repository. Each one follows the invariants in [AGENTS.md](AGENTS.md).

## Add an intent
1. Add it to `config/intents.yaml` (kind, tool, auth, volume, handle time, article).
2. Add four phrasings per language to `world/language.py`; the fourth is held back from training.
3. For an action: a tool in `platform/bank.py`, a branch in `Agent._execute`, a read-back and done phrase in `platform/phrases.py`.
4. For an answer: an article in `config/knowledge.yaml` with a `timing` sentence.
5. `pytest -q`, then `voiceagents dev` and read where it lands in the launch ranking.

## Try a safeguard
1. Add a flag to `AgentSettings` and honour it in `platform/dialogue.py`.
2. Add an ablation in `lab/designs.py`, label it in `lab/report.py`, and assert its metric in `tests/test_designs.py`.
3. Compare on dev seeds only.

## Point the agent at a real model
Set `VOICEAGENTS_LLM=azure` with `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_DEPLOYMENT` and `AZURE_OPENAI_API_KEY`, or
`VOICEAGENTS_LLM=mistral` with `MISTRAL_API_KEY`, then `voiceagents serve`. The model still only picks from a closed
list and drafts from one article.

## Refresh the published numbers
Held-out runs once. To change anything in `config/`: delete `results/heldout.json` and `results/heldout.lock.json` in
the same commit as the change, explain why in the commit message, then `voiceagents dev && voiceagents heldout &&
python scripts/lock.py && voiceagents report && voiceagents snapshot`.
