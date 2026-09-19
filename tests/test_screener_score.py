from types import SimpleNamespace

from app.service.screener_service import _calculate_score


def test_screener_score_uses_a_real_hundred_point_scale():
    indicators = [SimpleNamespace(roic=16, grossprofit_margin=40)] * 5

    score = _calculate_score(
        avg_roe=21,
        debt_values=[20],
        cashflow_ratio=1.3,
        roe_values=[21] * 5,
        ocf_values=[10] * 5,
        net_profit_values=[10, 8, 7, 6, 5],
        indicators=indicators,
    )

    assert score == 100


def test_screener_score_stays_bounded_for_partial_data():
    indicators = [SimpleNamespace(roic=None, grossprofit_margin=None)] * 3

    score = _calculate_score(10, [], None, [10] * 3, [], [], indicators)

    assert 0 <= score <= 100
