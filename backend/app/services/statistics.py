from datetime import datetime, time, timezone
from zoneinfo import ZoneInfo


def current_day_utc_bounds(timezone_name: str, now: datetime | None = None) -> tuple[datetime, datetime]:
    zone = ZoneInfo(timezone_name)
    reference = (now or datetime.now(timezone.utc)).astimezone(zone)
    start_local = datetime.combine(reference.date(), time.min, tzinfo=zone)
    end_local = datetime.combine(reference.date(), time.max, tzinfo=zone)
    return start_local.astimezone(timezone.utc), end_local.astimezone(timezone.utc)
