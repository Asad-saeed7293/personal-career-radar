from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

KARACHI_TZ = ZoneInfo("Asia/Karachi")


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def to_karachi(dt_utc: datetime) -> datetime:
    return dt_utc.astimezone(KARACHI_TZ)


def compute_deadline(created_at_utc: datetime, hours: int = 24) -> datetime:
    return created_at_utc + timedelta(hours=hours)
