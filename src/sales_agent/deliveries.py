from collections.abc import Collection
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from psycopg import Connection

from sales_agent.users import User

PARAGUAY = ZoneInfo("America/Asuncion")
CUTOFF = time(16, 0)
MAX_DAYS_AHEAD = 30


class DeliveryTooFar(Exception):
    """The requested date is more than MAX_DAYS_AHEAD days away."""


def current_time() -> datetime:
    return datetime.now(PARAGUAY)


def can_deliver(day: date, weekdays: Collection[int], now: datetime) -> bool:
    """Say if an order confirmed now can be delivered that day.

    Weekdays go from 1 (Monday) to 7 (Sunday). The order must be confirmed before 16:00 on the previous day.
    """
    cutoff = datetime.combine(day - timedelta(days=1), CUTOFF, tzinfo=PARAGUAY)
    return day.isoweekday() in weekdays and now < cutoff


def next_delivery(weekdays: Collection[int], now: datetime, requested: date | None = None) -> date:
    """Return the requested day if there is delivery, or the first delivery day after it.

    Without a requested day, or if it is in the past, return the first possible delivery day.
    """
    if not weekdays:
        raise ValueError("weekdays must not be empty")

    today = now.astimezone(PARAGUAY).date()
    if requested is not None and requested > today + timedelta(days=MAX_DAYS_AHEAD):
        raise DeliveryTooFar(requested)

    day = today if requested is None else max(today, requested)
    while not can_deliver(day, weekdays, now):
        day += timedelta(days=1)
    return day


def delivery_weekdays(conn: Connection, user: User) -> list[int]:
    """Return the weekdays with delivery in the zone of the user's shop."""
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
    weekdays: list[int] = row[0]
    return weekdays


def list_deliveries(conn: Connection, user: User, count: int = 3) -> list[date]:
    """Return the next delivery days for the user's shop."""
    weekdays = delivery_weekdays(conn, user)
    now = current_time()
    days = [next_delivery(weekdays, now)]
    while len(days) < count:
        days.append(next_delivery(weekdays, now, requested=days[-1] + timedelta(days=1)))
    return days
