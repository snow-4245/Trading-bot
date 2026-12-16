from goldbot.risk import size_long_position


def test_risk_is_capped_at_one_percent():
    plan = size_long_position(capital_usd=100, risk_fraction=0.01, entry=200, stop=198)
    assert plan is not None
    assert plan.risk_usd <= 1.0
    assert plan.notional_usd <= 100


def test_skip_invalid_stop():
    assert size_long_position(capital_usd=100, risk_fraction=0.01, entry=200, stop=201) is None


def test_skip_if_below_minimum_order():
    assert size_long_position(capital_usd=1, risk_fraction=0.01, entry=1000, stop=900) is None


def test_quantity_rounds_down_and_does_not_exceed_risk():
    plan = size_long_position(capital_usd=127.63, risk_fraction=0.01, entry=75.13, stop=73.47)
    assert plan is not None
    assert plan.risk_usd <= 127.63 * 0.01
    assert plan.quantity == round(plan.quantity, 6)


def test_whole_share_mode_rounds_down_and_respects_risk():
    plan = size_long_position(capital_usd=1276, risk_fraction=0.01,
                              entry=75.13, stop=73.47, whole_shares=True)
    assert plan is not None
    assert plan.quantity == int(plan.quantity)
    assert plan.risk_usd <= 12.76
    assert plan.notional_usd <= 1276
