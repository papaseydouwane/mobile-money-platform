import pytest

from mobile_money.lakehouse.quality import QualityError, ensure_success, summarize


def _check(name, outcome, value=0):
    return {"table": "t", "name": name, "outcome": outcome, "diagnostics": {"value": value}}


def test_warning_does_not_stop_the_job():
    rows = summarize({"checks": [_check("a", "pass"), _check("b", "warn", 2)]})
    assert rows == [("t", "a", "pass", 0.0), ("t", "b", "warn", 2.0)]
    ensure_success("bronze", rows, has_error_logs=False)


def test_failure_stops_the_job_and_names_the_check():
    rows = summarize({"checks": [_check("a", "pass"), _check("montants", "fail", 3)]})
    with pytest.raises(QualityError, match=r"montants \(fail\)"):
        ensure_success("bronze", rows, has_error_logs=False)


def test_check_without_result_is_an_error():
    rows = summarize({"checks": [{"table": "t", "name": "a", "outcome": None}]})
    with pytest.raises(QualityError, match=r"a \(error\)"):
        ensure_success("silver", rows, has_error_logs=False)


@pytest.mark.parametrize(("rows", "logs"), [([], False), ([("t", "a", "pass", 0.0)], True)])
def test_empty_scan_or_soda_error_is_a_failure(rows, logs):
    with pytest.raises(QualityError):
        ensure_success("gold", rows, has_error_logs=logs)
