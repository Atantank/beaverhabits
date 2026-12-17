from datetime import datetime

from beaverhabits.utils import format_date_difference


def s2d(date_str):
    return datetime.strptime(date_str, "%Y-%m-%d").date()


def test_date_diff_format():
    start = "2025-05-28"

    # diff >= 1y
    assert format_date_difference(s2d(start), s2d("2026-05-28")) == "1 год 1 день"
    assert (
        format_date_difference(s2d(start), s2d("2026-07-13"))
        == "1 год 1 месяц 16 дней"
    )
    # diff >= 1m
    assert format_date_difference(s2d(start), s2d("2025-06-28")) == "1 месяц 1 день"
    assert format_date_difference(s2d(start), s2d("2025-06-29")) == "1 месяц 2 дня"
    # diff >= 1w
    assert format_date_difference(s2d(start), s2d("2025-06-03")) == "7 дней"
    assert format_date_difference(s2d(start), s2d("2025-06-05")) == "9 дней"
    # diff < 1w
    assert format_date_difference(s2d(start), s2d("2025-05-27")) == ""
    assert format_date_difference(s2d(start), s2d("2025-05-28")) == "1 день"
    assert format_date_difference(s2d(start), s2d("2025-05-29")) == "2 дня"
