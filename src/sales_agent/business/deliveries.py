from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from psycopg import Connection

from sales_agent.business.users import User

PARAGUAY = ZoneInfo("America/Asuncion")
CUTOFF = time(16, 0)
MAX_DAYS_AHEAD = 30


class DeliveryTooFar(Exception):
    """The requested date is more than MAX_DAYS_AHEAD days away."""


def current_time() -> datetime:
    return datetime.now(PARAGUAY)


@dataclass(frozen=True)
class Schedule:
    """When a zone has delivery. Weekdays go from 1 (Monday) to 7 (Sunday)."""

    weekdays: frozenset[int]
    holidays: frozenset[date] = frozenset()

    def __post_init__(self) -> None:
        if not self.weekdays:
            raise ValueError("weekdays must not be empty")


def can_deliver(day: date, schedule: Schedule, now: datetime) -> bool:
    """Say if an order confirmed now can be delivered that day.

    The order must be confirmed before 16:00 on the previous day. There is no delivery on holidays.
    """
    cutoff = datetime.combine(day - timedelta(days=1), CUTOFF, tzinfo=PARAGUAY)
    return day.isoweekday() in schedule.weekdays and day not in schedule.holidays and now < cutoff


def next_delivery(schedule: Schedule, now: datetime, requested: date | None = None) -> date:
    """Return the requested day if there is delivery, or the first delivery day after it.

    Without a requested day, or if it is in the past, return the first possible delivery day.
    """
    today = now.astimezone(PARAGUAY).date()
    if requested is not None and requested > today + timedelta(days=MAX_DAYS_AHEAD):
        raise DeliveryTooFar(requested)

    day = today if requested is None else max(today, requested)
    while not can_deliver(day, schedule, now):
        day += timedelta(days=1)
    return day


def get_schedule(conn: Connection, user: User) -> Schedule:
    """Return the delivery schedule for the zone of the user's shop."""
    row = conn.execute(
        """
        SELECT delivery_zones.weekdays
        FROM shops
        JOIN delivery_zones ON delivery_zones.id = shops.zone_id
        WHERE shops.id = %s
        """,
        (user.shop_id,),
    ).fetchone()
    if row is None:
        raise PermissionError("only shop users have deliveries")
    holidays = conn.execute("SELECT day FROM holidays").fetchall()
    return Schedule(weekdays=frozenset(row[0]), holidays=frozenset(day for (day,) in holidays))


def list_deliveries(conn: Connection, user: User, count: int = 3) -> list[date]:
    """Return the next delivery days for the user's shop."""
    schedule = get_schedule(conn, user)
    now = current_time()
    days = [next_delivery(schedule, now)]
    while len(days) < count:
        days.append(next_delivery(schedule, now, requested=days[-1] + timedelta(days=1)))
    return days


def last_delivery(conn: Connection, user: User) -> date:
    """Return the last delivery day within MAX_DAYS_AHEAD for the user's shop."""
    schedule = get_schedule(conn, user)
    now = current_time()
    today = now.astimezone(PARAGUAY).date()
    days = (today + timedelta(days=ahead) for ahead in range(MAX_DAYS_AHEAD + 1))
    return max(day for day in days if can_deliver(day, schedule, now))
