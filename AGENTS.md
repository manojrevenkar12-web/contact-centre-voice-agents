# AGENTS.md

Instructions for anyone (person or coding agent) changing this repository.

## Invariants

1. **Designs see what the agent sees, never the truth.** `src/voiceagents/world/` holds the truth (what the caller
   meant, whether they are an impostor). The agent gets recognised text, the caller's number and tool results.
2. **The model reads; code decides.** The model picks an intent only from a closed list when the classifier is unsure,
   and drafts answers only from one article. Authentication, amounts and whether a tool runs are decided in
   `platform/policy.py` and `platform/dialogue.py`. The `decides="model"` design exists only for comparison.
3. **Amounts are rendered by code and read back** before any tool changes them. No model writes an amount the caller hears.
4. **Every drafted sentence passes the guardrail** before it is spoken (unless a design turns it off for comparison).
   Code-rendered sentences skip it.
5. **Fraud, complaints, mortgages and bereavement always go to a person.** `kind: handover` in `config/intents.yaml`.
6. **Every tunable lives in `config/`.** No magic numbers in code. `config/knowledge.yaml` is part of the config hash.
7. **Same luck for every design.** Randomness comes from `voiceagents.core.rng.rng(*keys)`, keyed by seed, call and turn.
8. **Dev decides, held-out confirms.** The launch plan is decided on dev seeds (`results/launch_plan.json`). `voiceagents
   heldout` runs once and refuses when `results/heldout.lock.json` exists; changing `config/` after the lock fails CI.
9. **Reports are generated.** Never edit the README between the results markers or `ui/public/snapshot.json` by hand.
10. **Held-back phrasings stay held back.** The intent classifier never trains on template index 3; the guardrail
    never trains on index 2 of each risk.

## Commands

```bash
pip install -e ".[dev]"            # add ".[spark]" and a Java runtime for the PySpark job and its test
ruff check src tests scripts && ruff format --check src tests scripts
mypy
pytest -q
voiceagents dev | voiceagents heldout | voiceagents report | voiceagents snapshot | voiceagents serve | voiceagents analytics
python scripts/lock.py --check
cd ui && npm ci && npm test && npm run build
```

## Conventions

- Python 3.12+, typed, `mypy` clean, `ruff` formatted (line length 140).
- New design or ablation: add it in `src/voiceagents/lab/designs.py`, label it in `src/voiceagents/lab/report.py`,
  and assert in `tests/test_designs.py` the metric it should move.
- Incidents are charged to the intent whose tool or answer caused them (`lab/simulate.py::_score_tools`).
- Clients take an `httpx` transport; tests use `httpx.MockTransport`; no test touches the network.
- API errors are JSON `{"error": ...}` with 404, 409 or 422.
- UI: feature folders under `ui/src/features`, tokens in `ui/src/theme/tokens.css`, loading, error and empty states on
  every view, Framer Motion for the one entrance and for changes the user causes; respect reduced motion.
