# 3. Check each sentence as it streams

Status: accepted

## Context
A guardrail that waits for the whole answer before speaking leaves the caller in silence, and callers hang up or say
"hallo?". Without a guardrail, promises, advice and invented numbers reach the caller.

## Decision
Check every drafted sentence before it is spoken: rules for promise and advice words, a grounding check that every
number appears in the article, and a small classifier. Release each sentence once it passes. Sentences rendered by
code skip the check.

## Consequences
On held-out calls the streaming check adds about half a second at p95 before an answer. Checking the whole answer adds
about one and a half seconds. The held-back phrasings show its limit: "binnen een uur" has no digit and no rule word,
so only the classifier can catch it.
