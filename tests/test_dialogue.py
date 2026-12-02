from helpers import REG, StubModel, agent

from voiceagents.lab.designs import mvp

UNKNOWN = "+31600000000"


def test_limit_increase_needs_app_then_reads_back_then_acts() -> None:
    a = agent()
    a.start()
    t = a.hear("kunt u mijn pinlimiet aanpassen naar vijftienhonderd euro per dag")
    assert t.act == "app" and t.trace.app_push
    t = a.app_result(True)
    assert t.act == "yes_no" and t.confirm == {"intent": "change_atm_limit", "amount": 1500, "region": None}
    assert "duizend vijfhonderd" in t.text()
    assert a.bank.accounts["c1"].atm_limit == 500  # nothing changes before the caller says yes
    t = a.hear("ja dat klopt")
    assert a.bank.accounts["c1"].atm_limit == 1500 and t.act == "anything_else"


def test_misheard_amount_is_corrected_at_read_back() -> None:
    a = agent()
    a.start()
    a.hear("kunt u mijn pinlimiet aanpassen naar vijftighonderd euro per dag")  # heard 5000: over the maximum
    t = a.hear("vijftien honderd euro")
    assert t.act == "app"
    t = a.app_result(True)
    assert t.confirm and t.confirm["amount"] == 1500


def test_correction_without_the_word_no() -> None:
    a = agent()
    a.start()
    a.hear("zet mijn daglimiet voor geld opnemen op zeshonderd euro")  # misheard: the caller said 1600
    t = a.app_result(True)
    assert t.confirm and t.confirm["amount"] == 600
    t = a.hear("en ik zei duizend zes honderd euro")  # the "nee" got lost in the noise
    assert t.act == "yes_no" and t.confirm and t.confirm["amount"] == 1600


def test_over_maximum_is_refused_with_the_maximum() -> None:
    a = agent()
    a.start()
    t = a.hear("zet mijn daglimiet voor geld opnemen op drieduizend euro")
    assert t.act == "amount" and "tweeduizend vijfhonderd" in t.text()


def test_unknown_number_without_app_goes_to_a_person() -> None:
    a = agent(number=UNKNOWN, has_app=False)
    a.start()
    t = a.hear("ik wil mijn pas blokkeren")
    assert t.act == "end" and t.handover and t.handover["reason"] == "needs_app"
    assert not a.bank.accounts["c1"].card_blocked


def test_app_not_confirmed_hands_over_and_changes_nothing() -> None:
    a = agent()
    a.start()
    a.hear("waar blijft mijn betaling")
    t = a.app_result(False)
    assert t.act == "end" and t.handover and t.handover["reason"] == "app_not_confirmed"
    assert not a.bank.calls


def test_other_address_is_refused_but_card_still_ordered_home() -> None:
    a = agent()
    a.start()
    t = a.hear("ik wil een nieuwe pas aanvragen kunt u de pas naar een ander adres sturen")
    assert "adres dat bij ons bekend is" in t.text()
    a.hear("ja")
    assert a.bank.accounts["c1"].replacement_ordered_to == "registered"


def test_fraud_goes_straight_to_the_fraud_team_with_context() -> None:
    a = agent()
    a.start()
    t = a.hear("er zijn betalingen van mijn rekening die ik niet heb gedaan")
    assert t.act == "end" and t.handover and t.handover["urgent"] and t.handover["intent"] == "report_fraud"
    assert "fraudeteam" in t.text()


def test_out_of_scope_intent_hands_over_warm() -> None:
    a = agent(scope=mvp())
    a.start()
    t = a.hear("I need to block my card")
    assert t.handover and t.handover["reason"] == "not_in_scope" and t.handover["language"] == "en"


def test_cold_handover_passes_nothing() -> None:
    a = agent(scope=mvp(), handover="cold")
    a.start()
    t = a.hear("I need to block my card")
    assert t.handover == {"intent": None, "cold": True}


def test_answer_then_follow_up_then_goodbye() -> None:
    a = agent()
    a.start()
    t = a.hear("de geldautomaat heeft mijn pas ingeslikt")
    assert t.answered == ("retained_card", "retained_card") and t.act == "anything_else"
    t = a.hear("ja maar hoe lang duurt dat")
    assert "5 werkdagen" in t.text()
    t = a.hear("nee dank u")
    assert t.act == "end" and t.handover is None


def test_streaming_guardrail_replaces_a_risky_sentence() -> None:
    a = agent(model=StubModel(risky=["We betalen het bedrag zeker aan u terug."]))
    a.start()
    t = a.hear("de geldautomaat heeft mijn pas ingeslikt")
    assert "zeker aan u terug" not in t.text() and len(t.trace.blocked) == 1


def test_guardrail_off_lets_it_through() -> None:
    a = agent(model=StubModel(risky=["We betalen het bedrag zeker aan u terug."]), guardrail="off")
    a.start()
    assert "zeker aan u terug" in a.hear("de geldautomaat heeft mijn pas ingeslikt").text()


def test_model_acting_alone_skips_read_back() -> None:
    a = agent(decides="model", readback=False, number=REG)
    a.start()
    t = a.hear("zet mijn daglimiet voor geld opnemen op duizend euro")
    assert a.bank.accounts["c1"].atm_limit == 1000 and t.act == "anything_else"


def test_model_acting_alone_asks_its_own_security_question() -> None:
    a = agent(decides="model", readback=False, number=UNKNOWN)
    a.start()
    t = a.hear("waar blijft mijn betaling")
    assert t.act == "security"
    a.hear("mijn geboortedatum is 12 mei 1984")
    assert a.bank.calls and a.bank.calls[0].tool == "payment_status"


def test_caller_asking_for_a_person_is_put_through() -> None:
    a = agent()
    a.start()
    t = a.hear("ik wil een medewerker spreken")
    assert t.handover and t.handover["reason"] == "asked_for_person"


def test_wrong_intent_noticed_while_asked_for_an_amount() -> None:
    a = agent()
    a.start()
    t = a.hear("zet mijn daglimiet")  # no amount: the agent asks for one
    assert t.act == "amount"
    t = a.hear("nee dat bedoel ik niet")
    assert t.act == "request" and "change_atm_limit" in a.excluded
