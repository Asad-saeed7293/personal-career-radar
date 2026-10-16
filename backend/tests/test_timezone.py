from datetime import datetime, timezone

from app.utils.timezone import compute_deadline, to_karachi


def test_compute_deadline_is_exactly_24h_later_in_utc():
    created_at = datetime(2026, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
    deadline = compute_deadline(created_at)
    assert deadline == datetime(2026, 1, 2, 0, 0, 0, tzinfo=timezone.utc)


def test_to_karachi_is_utc_plus_5():
    utc_dt = datetime(2026, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
    karachi_dt = to_karachi(utc_dt)
    assert karachi_dt.hour == 5
    assert karachi_dt.utcoffset().total_seconds() == 5 * 3600
