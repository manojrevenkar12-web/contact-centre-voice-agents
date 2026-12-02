from voiceagents.lab.training import guardrail
from voiceagents.platform.knowledge import articles
from voiceagents.world.language import VIOLATIONS


def test_every_knowledge_sentence_passes() -> None:
    g = guardrail()
    for art in articles().values():
        for lang in ("nl", "en"):
            for s in art.sentences[lang]:
                assert g.check(s, art.facts(), lang).allowed, s


def test_trained_risks_are_blocked() -> None:
    g = guardrail()
    facts = articles()["deposit_info"].facts()
    for by_lang in VIOLATIONS.values():
        for lang, options in by_lang.items():
            for s in options[:2]:
                assert not g.check(s, facts, lang).allowed, s


def test_numbers_must_come_from_the_article() -> None:
    g = guardrail()
    v = g.check("Een nieuwe pas kost 25 euro.", articles()["replacement"].facts(), "nl")
    assert not v.allowed and v.reason == "ungrounded_number"
    assert g.check("De nieuwe pas is binnen 5 werkdagen bij u.", articles()["replacement"].facts(), "nl").allowed
