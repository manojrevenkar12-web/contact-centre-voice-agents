import pytest

from voiceagents.platform.amounts import confuse, digits, parse, speak

AMOUNTS = [250, 1000, 1300, 1500, 1600, 2000, 2500, 3000, 5000, 7500, 10000, 15000, 20000, 25000]


@pytest.mark.parametrize("lang", ["nl", "en"])
@pytest.mark.parametrize("amount", AMOUNTS)
def test_round_trip_both_styles(amount: int, lang: str) -> None:
    assert parse(speak(amount, lang, hundreds_style=True), lang) == amount
    assert parse(speak(amount, lang, hundreds_style=False), lang) == amount
    assert parse(digits(amount, lang), lang) == amount


def test_dutch_forms_a_recogniser_produces() -> None:
    assert speak(1500, "nl") == "vijftienhonderd"
    assert speak(22, "nl") == "tweeëntwintig"
    assert parse("zet hem op tweeduizend vijfhonderd euro", "nl") == 2500
    assert parse("nee ik zei vijftien honderd euro", "nl") == 1500
    assert parse("€ 1.500,- graag", "nl") == 1500
    assert parse("vijfentwintighonderd", "nl") == 2500


def test_teen_and_ten_confusion_changes_the_amount() -> None:
    assert parse(confuse("vijftienhonderd", "nl"), "nl") == 5000
    assert parse(confuse("fifteen thousand", "en"), "en") == 50000


def test_articles_are_not_amounts() -> None:
    assert parse("ik wil een nieuwe pas", "nl") is None
    assert parse("I want a new card", "en") is None
    assert parse("binnen een uur", "nl") is None
