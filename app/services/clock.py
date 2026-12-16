from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo


class BusinessClock:
    """Defines what "today" means: a calendar day in the business timezone."""

    def __init__(self, tz: ZoneInfo) -> None:
        self._tz = tz

    def now(self) -> datetime:
        return datetime.now(self._tz)

    def day_bounds(self, day: date) -> tuple[datetime, datetime]:
        start = datetime.combine(day, time.min, tzinfo=self._tz)
        return start, start + timedelta(days=1)
