from app.api.v1.raw_data import _optional_activity_net


def test_optional_activity_net_keeps_missing_statement_unknown():
    assert _optional_activity_net(None, None, None) is None


def test_optional_activity_net_treats_blank_optional_lines_as_zero():
    assert _optional_activity_net(object(), None, None) == 0.0


def test_optional_activity_net_preserves_reported_cash_movements():
    cashflow = object()

    assert _optional_activity_net(cashflow, 12.0, None) == 12.0
    assert _optional_activity_net(cashflow, None, 5.0) == -5.0
    assert _optional_activity_net(cashflow, 12.0, 5.0) == 7.0
