from voiceagents.lab.training import classifier
from voiceagents.platform import nlu
from voiceagents.world.language import TEMPLATES


def test_classifier_knows_the_phrasings_it_trained_on() -> None:
    clf = classifier()
    texts = [(t.format(amount="duizend euro", region="Azië"), intent) for intent, by in TEMPLATES.items() for t in by["nl"][:3]]
    right = sum(clf.predict(t).intent == i for t, i in texts)
    assert right / len(texts) > 0.95


def test_held_back_phrasing_is_never_trained_on() -> None:
    from voiceagents.lab.training import intent_training_set

    texts, _ = intent_training_set()
    held = TEMPLATES["deposit_info"]["nl"][3]
    assert held not in texts


def test_excluded_intents_are_not_predicted() -> None:
    p = classifier().predict("ik wil mijn pas blokkeren", frozenset({"block_card"}))
    assert p.intent != "block_card"


def test_lexicons() -> None:
    assert nlu.is_yes("ja dat klopt") and not nlu.is_yes("nee dat klopt niet")
    assert nlu.is_done("nee dank u") and nlu.is_done("no that's all")
    assert not nlu.is_done("ik heb geld overgemaakt maar de ontvanger heeft het niet")
    assert nlu.wants_human("ik wil een medewerker spreken")
    assert not nlu.wants_human("please book a meeting with someone from the bank")
    assert nlu.region("ik ga naar Zuid-Amerika") == "south_america"
    assert nlu.region("ik ga naar Amerika") == "america"
    assert nlu.language("I need to block my card") == "en"
    assert nlu.language("ik wil mijn pas blokkeren") == "nl"
