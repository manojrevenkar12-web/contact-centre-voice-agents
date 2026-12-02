# 1. The model reads; code decides

Status: accepted

## Context
A voice agent that acts (changes limits, switches cards on abroad, reads account data) hears speech through a
recogniser that confuses vijftien and vijftig, and talks to some callers who are not who they say they are. A model
with every tool and a prompt that says "verify identity" will act on what it heard.

## Decision
The model picks intents only from a closed list and drafts answers only from one article. Policy in code decides what
authentication each tool needs: caller ID for low-risk changes, a tap in the banking app for anything that raises
exposure or reveals account data. Amounts are rendered by code and read back before the tool runs.

## Consequences
On held-out calls the model-decides design resolves slightly more calls but makes more than a hundred times more wrong
money actions and lets a third of impostors through (README, Results). The app step-up costs containment: callers
without the app, or who miss the push, go to a person. That trade is visible in the `no_step_up` ablation.
