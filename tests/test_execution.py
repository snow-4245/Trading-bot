from types import SimpleNamespace
import pytest

from goldbot.execution import submit_paper_bracket


def settings(**overrides):
    values = dict(
        paper_only=True,
        execute_paper=True,
        symbol="GLDM",
        base_url="https://paper-api.alpaca.markets",
    )
    values.update(overrides)
    return SimpleNamespace(**values)


def plan():
    return SimpleNamespace(quantity=1, notional_usd=75.00, risk_usd=2.00,
                           entry=75.0, stop=73.0, target=79.0)


def test_execution_disabled_fails_closed():
    with pytest.raises(RuntimeError, match="disabled"):
        submit_paper_bracket(
            trading=None, settings=settings(execute_paper=False), plan=plan(),
            signal_bar_time="2026-01-01T10:00:00Z", capital_usd=100, risk_budget_usd=1,
        )


def test_non_paper_endpoint_fails_closed():
    with pytest.raises(RuntimeError, match="exact Alpaca paper endpoint"):
        submit_paper_bracket(
            trading=None, settings=settings(base_url="https://paper-api.alpaca.markets.attacker.test"),
            plan=plan(), signal_bar_time="2026-01-01T10:00:00Z",
            capital_usd=100, risk_budget_usd=1,
        )


def test_live_mode_fails_closed():
    with pytest.raises(RuntimeError, match="disabled"):
        submit_paper_bracket(
            trading=None, settings=settings(paper_only=False), plan=plan(),
            signal_bar_time="2026-01-01T10:00:00Z", capital_usd=100, risk_budget_usd=1,
        )


def test_unverified_client_fails_closed():
    with pytest.raises(RuntimeError, match="paper-only client factory"):
        submit_paper_bracket(
            trading=SimpleNamespace(), settings=settings(), plan=plan(),
            signal_bar_time="2026-01-01T10:00:00Z", capital_usd=100, risk_budget_usd=1,
        )


def test_over_budget_plan_fails_before_broker_calls():
    with pytest.raises(RuntimeError, match="capital budget"):
        submit_paper_bracket(
            trading=SimpleNamespace(_goldbot_paper_verified=True),
            settings=settings(), plan=SimpleNamespace(quantity=2, notional_usd=200, risk_usd=0.5,
                entry=75, stop=73, target=79),
            signal_bar_time="2026-01-01T10:00:00Z", capital_usd=100, risk_budget_usd=1,
        )


def test_over_risk_plan_fails_before_broker_calls():
    with pytest.raises(RuntimeError, match="risk budget"):
        submit_paper_bracket(
            trading=SimpleNamespace(_goldbot_paper_verified=True),
            settings=settings(), plan=SimpleNamespace(quantity=1, notional_usd=75, risk_usd=3.0,
                entry=75, stop=72, target=81),
            signal_bar_time="2026-01-01T10:00:00Z", capital_usd=100, risk_budget_usd=1,
        )


def test_valid_plan_submits_bracket_to_verified_paper_client():
    class FakeTrading:
        _goldbot_paper_verified = True

        def get_account(self):
            return SimpleNamespace(trading_blocked=False, account_blocked=False,
                                   trade_suspended_by_user=False)

        def get_clock(self):
            return SimpleNamespace(is_open=True)

        def get_all_positions(self):
            return []

        def get_orders(self, filter):
            return []

        def submit_order(self, order_data):
            self.submitted = order_data
            return SimpleNamespace(id="paper-order-id", status="accepted")

    trading = FakeTrading()
    result = submit_paper_bracket(
        trading=trading, settings=settings(), plan=plan(),
        signal_bar_time="2026-01-01T10:00:00Z", capital_usd=100, risk_budget_usd=2,
    )
    assert result.id == "paper-order-id"
    assert trading.submitted.symbol == "GLDM"
    assert trading.submitted.qty == 1
    assert trading.submitted.limit_price == 75.0
    assert trading.submitted.order_class.value == "bracket"
    assert trading.submitted.take_profit.limit_price == 79.0
    assert trading.submitted.stop_loss.stop_price == 73.0


def test_fractional_quantity_rejected_before_broker_calls():
    with pytest.raises(RuntimeError, match="whole-share"):
        submit_paper_bracket(
            trading=SimpleNamespace(_goldbot_paper_verified=True), settings=settings(),
            plan=SimpleNamespace(quantity=0.25, notional_usd=18.75, risk_usd=0.50,
                                 entry=75.0, stop=73.0, target=79.0),
            signal_bar_time="2026-01-01T10:00:00Z",
            capital_usd=100, risk_budget_usd=1,
        )
