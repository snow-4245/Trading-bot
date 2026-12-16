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


def test_execution_disabled_fails_closed():
    with pytest.raises(RuntimeError, match="disabled"):
        submit_paper_bracket(
            trading=None,
            settings=settings(execute_paper=False),
            plan=None,
            signal_bar_time="2026-01-01T10:00:00Z",
        )


def test_non_paper_endpoint_fails_closed():
    with pytest.raises(RuntimeError, match="exact Alpaca paper endpoint"):
        submit_paper_bracket(
            trading=None,
            settings=settings(base_url="https://paper-api.alpaca.markets.attacker.test"),
            plan=None,
            signal_bar_time="2026-01-01T10:00:00Z",
        )


def test_live_mode_fails_closed():
    with pytest.raises(RuntimeError, match="disabled"):
        submit_paper_bracket(
            trading=None,
            settings=settings(paper_only=False),
            plan=None,
            signal_bar_time="2026-01-01T10:00:00Z",
        )


def test_unverified_client_fails_closed():
    with pytest.raises(RuntimeError, match="paper-only client factory"):
        submit_paper_bracket(
            trading=SimpleNamespace(),
            settings=settings(),
            plan=None,
            signal_bar_time="2026-01-01T10:00:00Z",
        )
