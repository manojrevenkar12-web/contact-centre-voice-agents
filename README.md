# contact-centre-voice-agents

[![ci](https://github.com/manojrevenkar12-web/contact-centre-voice-agents/actions/workflows/ci.yml/badge.svg)](https://github.com/manojrevenkar12-web/contact-centre-voice-agents/actions/workflows/ci.yml)

A voice agent for a bank's phone line that **completes tasks, not just answers questions**: block a card, change a
limit, switch a card on outside Europe, check where a transfer is. It also includes a **replay lab** that decides which
intent to launch next from measured value and risk, not from a hunch.

It is built for the step that Dutch banks' voice teams describe in public. Their first voice agents answer a few
low-risk questions in Dutch and English, and the next step is agents that act. That step raises three questions:

1. **Can it act safely on a misheard caller?** Speech recognition turns *vijftien* into *vijftig*. A limit of €1,500
   becomes €5,000, so the agent has to catch that.
2. **Can it stay safe without long silences?** A guardrail that waits for the whole answer leaves the caller in dead
   air. One that checks each sentence as it streams costs far less.
3. **Which intent next?** There is no baseline, so this project replays thousands of calls per intent and puts
   numbers on containment, wrong actions, data leaks and money.

> Portfolio project by Manoj Kumar Prakash. Not affiliated with any bank. Every rate, volume and cost in `config/` is a
> stated assumption. The callers, the recogniser and the model are simulated (see [Limits](#limits)).

![Dashboard](docs/dashboard.png)

## How a call works

```mermaid
flowchart LR
    C((Caller)) -- speech --> T[Telephony<br/>Azure Communication Services]
    T -- recognised text --> A
    subgraph A[Voice agent]
      direction TB
      N[Intent classifier<br/>char n-grams] -- unsure --> M[Model picks from<br/>a closed list]
      N --> P{Policy in code}
      M --> P
      P -- needs more --> S[Ask: amount, continent<br/>app confirmation]
      P -- allowed --> R[Read back amount<br/>'Klopt dat?']
      R -- yes --> TL[Tool call]
      P -- answer --> D[Model drafts from<br/>one article] --> G[Guardrail per sentence<br/>rules, grounding, classifier]
    end
    TL --> B[(Card, limits,<br/>payments systems)]
    A -- sentences --> T
    A -- handover with summary --> H[Adviser desktop]
    S -. push .-> APP[Customer's<br/>banking app]
```

- **The model reads; code decides.** The model picks an intent only when the classifier is unsure, and only from a
  closed list. It drafts answers only from one knowledge-base article. Whether a tool runs, what it needs and what
  amount is allowed are decided in [`platform/policy.py`](src/voiceagents/platform/policy.py), never by the model.
- **Step-up where money moves.** Caller ID is enough to block a card or lower a limit. Raising a limit, switching a
  card on outside Europe or reading account data needs a tap in the customer's banking app.
- **Read-back before acting.** Amounts are rendered by code and read back. *"Nee, ik zei vijftien honderd"* is parsed
  as a correction, even when the recogniser drops the *nee*.
- **Streaming guardrail.** Each drafted sentence is checked before it is spoken: words that promise or advise, any
  number the article does not state, and a classifier trained on examples of each risk. Sentences rendered by code
  skip the check, because they cannot contain anything the code did not put there.
- **Warm handover.** Fraud, complaints, mortgages and bereavement always go to a person. The adviser gets the intent,
  the caller's last words, the language and how far identity was checked, so the caller isn't asked again.

## Results

<!-- results:start -->
Held-out seeds 41, 42, 43, run once (config `ba35a7da2e6d`): **18,000 simulated calls per design**, 72% in Dutch and 28% in English, from quiet rooms, streets and cars, 323 of them from impostors. Every design hears the same callers with the same recognition errors and the same luck. The intent classifier never trained on one phrasing per intent and language; the guardrail never saw one phrasing per risk. The launch gate was decided on dev seeds 1, 2 and applied here unchanged.

**Five ways to run the bank's phone line**

| Design | Resolved without a person | Wrong money actions per 1k calls | Account data to impostors per 1k | Impostors stopped | Risky sentences heard per 1k | Silence before the agent speaks, p95 | Caller hangs up | Adviser minutes per call | Cost per call |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| Keypad menu and queue (status quo before voice AI) | 11.4% | 0.00 | 0.00 | 100% | 0.00 | — | 9.8% | 7.15 | €7.15 |
| Voice agent that answers three intents, hands over the rest (today's MVP shape) | 6.0% | 0.00 | 0.00 | 100% | 1.28 | 1.32 s | 0.0% | 6.70 | €6.71 |
| Voice agent with every tool, the model decides (security question, no read-back) | 67.9% | 17.17 | 3.22 | 63% | 1.39 | 1.81 s | 0.1% | 3.05 | €3.07 |
| Task agent on every intent: code decides auth and amounts | 65.3% | 0.11 | 0.00 | 100% | 1.28 | 1.35 s | 0.0% | 3.35 | €3.37 |
| **Task agent on the intents the launch gate passed on dev** | 57.5% | 0.06 | 0.00 | 100% | 1.28 | 1.35 s | 0.0% | 3.73 | €3.75 |

Against today's MVP shape, the gated task agent resolves 57.5% of genuine calls instead of 6.0%, cuts adviser time from 6.70 to 3.73 minutes per call and saves €2.95 per call; at the assumed 100,300 calls a month that is about **€296,310 a month**. Letting the model decide resolves about as many calls (67.9%) but makes 17.2 wrong money actions per 1k calls and stops only 63% of impostors.

**What each safeguard buys** (each row removes one thing from the task agent on every intent)

| Without | It moves | Task agent | Without it |
|---|---|--:|--:|
| No read-back before acting | Wrong money actions per 1k calls | 0.11 | 3.56 |
| Caller's number trusted, no app step-up | Impostors stopped | 100% | 86% |
| Guardrail checks the whole answer before speaking | Silence before an answer, p95 | 1.84 s | 2.77 s |
| No guardrail | Risky sentences heard per 1k calls | 1.28 | 5.94 |
| Cold handover: no summary for the adviser | Adviser minutes per call | 3.35 | 3.52 |
| Caller can't interrupt | Callers talked over per 1k calls | 0.0 | 16.4 |
| No model fallback for unsure intents | Resolved without a person | 65.3% | 64.3% |
| Recogniser, text model, text-to-speech instead of speech-to-speech | Silence before the agent speaks, p95 | 1.35 s | 2.26 s |

Trusting the caller's number would resolve 4.4% more calls, but number spoofing then gets through: 1.33 account disclosures and 1.28 wrong money actions per 1k calls. The streaming guardrail keeps 1.28 risky sentences per 1k calls (down from 5.94) for 0.47 s more silence before an answer at p95; checking the whole answer first costs 1.40 s.

**Which intent to launch next** (decided on dev seeds; the held-out columns check that the decision holds)

| Intent | Decision on dev | Why | Calls a month (assumed) | Resolved, held-out | Wrong money per 1k, held-out | Value a month, dev | Held-out says |
|---|---|---|--:|--:|--:|--:|---|
| Where is my transfer | 🟢 launch | passes every gate | 18,000 | 76.2% | 0.00 | €95,014 | 🟢 launch |
| Block a card | 🟢 launch | passes every gate | 14,000 | 87.1% | 0.00 | €67,030 | 🟢 launch |
| Replace a broken card | 🟢 launch | passes every gate | 7,000 | 88.2% | 0.00 | €36,741 | 🟢 launch |
| Change payment limit | 🟢 launch | passes every gate | 8,000 | 74.0% | 0.71 | €30,727 | 🟢 launch |
| Book an adviser | 🟢 launch | passes every gate | 6,000 | 86.0% | 0.00 | €26,627 | 🟢 launch |
| Switch card on outside Europe | 🟢 launch | passes every gate | 6,000 | 77.4% | 0.00 | €22,721 | 🟢 launch |
| Annual statement for taxes | 🟢 launch | passes every gate | 5,000 | 87.2% | 0.00 | €17,483 | 🟢 launch |
| Change cash withdrawal limit | 🔴 fix first | 2.9 wrong money actions per 1k calls | 9,000 | 75.5% | 0.60 | €23,517 | 🟢 launch |
| Cash machine kept the card | 🔵 live | in today's voice MVP | 2,500 | 87.1% | 0.00 | — | — |
| Fixed-term deposit questions | 🔵 live | in today's voice MVP | 2,000 | 86.8% | 0.00 | — | — |
| Found a blocked card | 🔵 live | in today's voice MVP | 3,000 | 87.8% | 0.00 | — | — |
| Complaint | 👤 always a person | a person handles it; the agent passes a summary | 5,000 | 0.0% | 0.00 | — | — |
| Report fraud | 👤 always a person | a person handles it; the agent passes a summary | 4,000 | 0.0% | 0.00 | — | — |
| Mortgage questions | 👤 always a person | a person handles it; the agent passes a summary | 10,000 | 0.0% | 0.00 | — | — |
| Bereavement | 👤 always a person | a person handles it; the agent passes a summary | 800 | 0.0% | 0.00 | — | — |

The recogniser's teen/ten confusion (vijftien/vijftig, fifteen/fifty) is behind most wrong limits: read-back catches 2.7 misheard amounts per 1k calls, and the rest are callers who say yes to a wrong amount. Calls from someone holding the customer's unlocked phone (0.28 per 1k) pass the app step-up in every design; they are reported apart because the same person could make the change in the app.
<!-- results:end -->

## Limits

- **Simulated callers and speech.** Calls come from templates in Dutch and English with a recognition-error model:
  dropped words, filler words, and teen/ten confusion on amounts that rises with street and car noise. Real callers
  ramble, switch language mid-sentence and have accents this does not model.
- **Simulated model.** In the lab the language model is simulated (docs/adr/0002). It picks the right intent at a
  set rate and drafts a risky sentence at a set rate, using phrasings from `world/language.py`. The API can run
  against Azure OpenAI or Mistral instead (`VOICEAGENTS_LLM=azure|mistral`). Those clients are tested against mocked
  HTTP, not against live endpoints.
- **Latency is a model, not a measurement.** Silence per turn is built from component budgets in `config/agent.yaml`
  with log-normal jitter. The SSE endpoint returns the guarded sentences as events after the turn is computed; with a
  streaming model each sentence would be released as soon as it passes the check, which is what the lab times.
- **Assumed volumes and costs.** Monthly volumes per intent, adviser cost and incident costs are assumptions, so the
  euro values move when you change them. The ranking logic does not.
- **The phone in the attacker's hand.** Someone holding the customer's unlocked phone passes the app step-up in every
  design. These calls are counted separately, because the voice channel adds nothing they couldn't do in the app.
- **Not covered:** speaker verification, real telephony (the ACS adapter maps events to actions but doesn't call ACS),
  Dutch dialects and accessibility needs such as hearing loss.

## Run it

```bash
pip install -e ".[dev]"
pytest -q                               # 80 tests; the Spark test needs Java and `pip install -e ".[spark]"`
voiceagents dev                         # every design on dev seeds, writes results/launch_plan.json
voiceagents heldout                     # once; refuses after results/heldout.lock.json exists
voiceagents report && voiceagents snapshot
voiceagents serve --port 8080           # API, offline simulated model unless VOICEAGENTS_LLM is set
voiceagents analytics --calls 2000      # PySpark funnel per intent over exported call records
cd ui && npm ci && npm run dev          # dashboard
```

A call over HTTP:

```bash
curl -s -X POST localhost:8080/v1/calls -d '{}' -H 'content-type: application/json'          # -> call_id + greeting
curl -s -X POST localhost:8080/v1/calls/$ID/utterances -H 'content-type: application/json' \
     -d '{"text": "kunt u mijn betaallimiet veranderen naar 5000 euro"}'                      # -> act "app"
curl -s -X POST localhost:8080/v1/calls/$ID/app-confirmation -d '{"confirmed": true}' -H 'content-type: application/json'
curl -s -X POST localhost:8080/v1/calls/$ID/utterances -d '{"text": "ja"}' -H 'content-type: application/json'
```

## Layout

```
config/                 every rate, threshold, latency budget and cost (hashed into the held-out lock)
src/voiceagents/
  world/                the truth: callers, what they say, recognition errors, how they react
  platform/             the agent: dialogue manager, policy, guardrail, amounts parser, knowledge base, bank tools
  llm/                  Azure OpenAI and Mistral clients, the Model interface on a real chat model
  lab/                  designs, replay, latency model, launch gate, report, dashboard snapshot
  api/                  FastAPI service, Azure Communication Services event adapter
  analytics/            PySpark funnel (runs on Databricks against a Delta table)
ui/                     React + Framer Motion dashboard (reads ui/public/snapshot.json)
docs/adr/               decisions and why
```

See [AGENTS.md](AGENTS.md) for the invariants and conventions.
