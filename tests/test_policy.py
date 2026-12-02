from voiceagents.platform import policy


def test_increase_needs_the_app_and_decrease_the_number() -> None:
    assert policy.check("change_atm_limit", 1, 1500).needs_level == 2
    assert not policy.check("change_atm_limit", 1, 1500).allowed
    assert policy.check("change_atm_limit", 2, 1500).allowed
    assert policy.check("change_atm_limit", 1, 250).allowed


def test_product_bounds() -> None:
    d = policy.check("change_atm_limit", 2, 3000)
    assert not d.allowed and d.reason == "over_max" and d.capped_to == 2500
    assert policy.check("change_payment_limit", 2, 25).reason == "under_min"


def test_data_and_continents_need_the_app() -> None:
    assert policy.check("payment_status", 1).reason == "needs_auth"
    assert policy.check("geo_block", 1).reason == "needs_auth"
    assert policy.check("block_card", 1).allowed


def test_without_step_up_the_number_is_trusted() -> None:
    assert policy.check("change_payment_limit", 1, 10000, step_up=False).allowed
