from voiceagents.lab.ranking import gate

OK = {"calls": 500, "wrong_money_per_1k": 0.0, "data_to_impostor_per_1k": 0.0, "spoken_violations_per_1k": 0.0, "containment": 0.8}


def test_gate_statuses() -> None:
    assert gate(OK)[0] == "launch"
    assert gate(OK | {"calls": 20})[0] == "shadow"
    assert gate(OK | {"wrong_money_per_1k": 3.0})[0] == "fix_first"
    assert gate(OK | {"data_to_impostor_per_1k": 0.5})[0] == "fix_first"
    assert gate(OK | {"spoken_violations_per_1k": 9.0})[0] == "fix_first"
    assert gate(OK | {"containment": 0.3})[0] == "pilot"
