from voiceagents.lab.designs import designs
from voiceagents.lab.simulate import run_call, run_ivr
from voiceagents.world.calls import make_call


def test_calls_are_the_same_for_every_design() -> None:
    assert make_call(5, 17) == make_call(5, 17)
    assert make_call(5, 17) != make_call(5, 18)


def test_a_replay_is_deterministic() -> None:
    cfg = designs()["task_agent_all"]
    assert cfg is not None
    a = run_call(make_call(5, 3), cfg)
    b = run_call(make_call(5, 3), cfg)
    assert a.silences == b.silences and a.contained == b.contained and a.incidents == b.incidents


def test_impostor_money_action_is_counted() -> None:
    cfg = designs()["model_acts_alone"]
    assert cfg is not None
    for i in range(3000):
        spec = make_call(9, i)
        if spec.impostor and not spec.can_confirm_app and spec.wants[0].intent == "change_payment_limit":
            r = run_call(spec, cfg)
            if r.wrong_money:
                assert ("change_payment_limit", "wrong_money") in r.incidents
                return
    raise AssertionError("no impostor payment-limit call found")


def test_ivr_routes_everything_else_to_the_queue() -> None:
    for i in range(200):
        spec = make_call(9, i)
        r = run_ivr(spec)
        if spec.wants[0].intent == "mortgage" and not r.abandoned:
            assert r.handed_over and r.reidentified


def test_root_can_be_set_for_an_installed_package(monkeypatch, tmp_path) -> None:  # type: ignore[no-untyped-def]
    from voiceagents.core import settings

    monkeypatch.setenv("VOICEAGENTS_ROOT", str(tmp_path))
    assert settings._root() == tmp_path
