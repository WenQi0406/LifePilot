from datetime import date

import pytest

from lifepilot.domain.date_window import DateWindow


def test_date_window_accepts_valid_range() -> None:
    date_window = DateWindow(
        start_date=date(2026, 10, 1),
        end_date_exclusive=date(2026, 11, 1),
    )

    assert date_window.start_date == date(2026, 10, 1)
    assert date_window.end_date_exclusive == date(2026, 11, 1)


def test_date_window_rejects_equal_dates() -> None:
    with pytest.raises(ValueError):
        DateWindow(
            start_date=date(2026, 10, 1),
            end_date_exclusive=date(2026, 10, 1),
        )


def test_date_window_rejects_reversed_range() -> None:
    with pytest.raises(ValueError):
        DateWindow(
            start_date=date(2026, 10, 2),
            end_date_exclusive=date(2026, 10, 1),
        )
