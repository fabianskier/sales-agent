from datetime import UTC, date, datetime

import pytest
from psycopg import Connection

from sales_agent.business import deliveries
from sales_agent.business.deliveries import (
    PARAGUAY,
    DeliveryTooFar,
    Schedule,
    last_delivery,
    list_deliveries,
    next_delivery,
)
from sales_agent.business.drafts import get_draft, set_delivery_date, set_draft_line
from sales_agent.business.orders import Confirmed, NotConfirmed, confirm_draft
from sales_agent.business.products import get_product
from sales_agent.business.users import User, get_user
from sales_agent.seed import seed_accounts, seed_products

LUQUE = Schedule(weekdays=frozenset({2, 5}))  # Tuesday and Friday

# January 2027: the 4th is a Monday.
MONDAY, TUESDAY, WEDNESDAY, FRIDAY = date(2027, 1, 4), date(2027, 1, 5), date(2027, 1, 6), date(2027, 1, 8)
NEXT_TUESDAY = date(2027, 1, 12)


def at(day: date, hour: int, minute: int = 0) -> datetime:
    return datetime(day.year, day.month, day.day, hour, minute, tzinfo=PARAGUAY)


@pytest.mark.parametrize(
    ("now", "requested", "expected"),
    [
        (at(MONDAY, 15, 59), None, TUESDAY),
        (at(MONDAY, 16, 0), None, FRIDAY),
        (at(TUESDAY, 9), None, FRIDAY),
        (at(MONDAY, 9), TUESDAY, TUESDAY),
        (at(MONDAY, 9), WEDNESDAY, FRIDAY),
        (at(MONDAY, 17), TUESDAY, FRIDAY),
        (at(MONDAY, 9), date(2026, 12, 1), TUESDAY),
    ],
    ids=[
        "just before the cutoff",
        "at the cutoff",
        "same day is too late",
        "requested day has delivery",
        "requested day has no delivery",
        "requested day is past its cutoff",
        "requested day is in the past",
    ],
)
def test_next_delivery(now: datetime, requested: date | None, expected: date) -> None:
    assert next_delivery(LUQUE, now, requested) == expected


def test_skips_holidays() -> None:
    schedule = Schedule(weekdays=LUQUE.weekdays, holidays=frozenset({TUESDAY, FRIDAY}))

    assert next_delivery(schedule, at(MONDAY, 9)) == NEXT_TUESDAY
    assert next_delivery(schedule, at(MONDAY, 9), requested=FRIDAY) == NEXT_TUESDAY


def test_cutoff_uses_paraguay_time() -> None:
    # 18:30 UTC is 15:30 in Paraguay, still before the cutoff.
    assert next_delivery(LUQUE, datetime(2027, 1, 4, 18, 30, tzinfo=UTC)) == TUESDAY
    assert next_delivery(LUQUE, datetime(2027, 1, 4, 19, 0, tzinfo=UTC)) == FRIDAY


def test_paraguay_has_the_same_time_all_year() -> None:
    # Paraguay stopped changing its clocks in 2024. Old time zone data would fail here.
    offsets = {datetime(2027, month, 1, tzinfo=PARAGUAY).utcoffset() for month in range(1, 13)}
    assert len(offsets) == 1


def test_rejects_dates_too_far_away() -> None:
    with pytest.raises(DeliveryTooFar):
        next_delivery(LUQUE, at(MONDAY, 9), date(2028, 1, 1))


@pytest.fixture
def lucia(conn: Connection, monkeypatch: pytest.MonkeyPatch) -> User:
    """Lucía buys for a shop in Luque. It is Monday at 9:00."""
    set_clock(monkeypatch, at(MONDAY, 9))
    seed_products(conn)
    seed_accounts(conn)
    user = get_user(conn, "lucia")
    assert user is not None
    return user


def set_clock(monkeypatch: pytest.MonkeyPatch, now: datetime) -> None:
    monkeypatch.setattr(deliveries, "current_time", lambda: now)


def test_lists_the_next_deliveries_of_the_zone(conn: Connection, lucia: User) -> None:
    sofia = get_user(conn, "sofia")
    assert sofia is not None

    assert list_deliveries(conn, lucia) == [TUESDAY, FRIDAY, NEXT_TUESDAY]
    assert list_deliveries(conn, sofia, count=1) == [date(2027, 1, 7)]  # San Lorenzo: Monday and Thursday


@pytest.mark.parametrize(
    ("today", "last"),
    [
        (date(2026, 12, 6), TUESDAY),  # exactly 30 days ahead
        (date(2026, 12, 7), TUESDAY),
        (date(2026, 12, 2), date(2026, 12, 29)),  # Friday, January 1 is a holiday
    ],
)
def test_last_delivery_is_within_the_limit(
    conn: Connection, lucia: User, monkeypatch: pytest.MonkeyPatch, today: date, last: date
) -> None:
    set_clock(monkeypatch, at(today, 9))

    assert last_delivery(conn, lucia) == last


def test_draft_starts_with_the_first_delivery(conn: Connection, lucia: User) -> None:
    assert get_draft(conn, lucia).delivery_date is None
    assert set_draft_line(conn, lucia, "LIM-001", 1).delivery_date == TUESDAY


def test_chosen_date_survives_other_changes(conn: Connection, lucia: User) -> None:
    set_delivery_date(conn, lucia, FRIDAY)

    assert set_draft_line(conn, lucia, "LIM-001", 1).delivery_date == FRIDAY


def test_day_without_delivery_takes_the_next_one(conn: Connection, lucia: User) -> None:
    assert set_delivery_date(conn, lucia, WEDNESDAY).delivery_date == FRIDAY


def test_changing_the_date_invalidates_the_old_button(conn: Connection, lucia: User) -> None:
    old = set_draft_line(conn, lucia, "LIM-001", 1)
    new = set_delivery_date(conn, lucia, FRIDAY)

    assert confirm_draft(conn, lucia, old.version) == NotConfirmed("draft_changed", new)


def test_order_keeps_the_delivery_date(conn: Connection, lucia: User) -> None:
    set_draft_line(conn, lucia, "LIM-001", 1)
    draft = set_delivery_date(conn, lucia, FRIDAY)

    result = confirm_draft(conn, lucia, draft.version)

    assert isinstance(result, Confirmed)
    assert result.order.delivery_date == FRIDAY
    assert get_draft(conn, lucia).delivery_date is None


def test_missing_the_cutoff_needs_a_new_confirmation(
    conn: Connection, lucia: User, monkeypatch: pytest.MonkeyPatch
) -> None:
    draft = set_draft_line(conn, lucia, "LIM-001", 1)
    set_clock(monkeypatch, at(MONDAY, 16, 1))

    result = confirm_draft(conn, lucia, draft.version)

    assert isinstance(result, NotConfirmed)
    assert result.reason == "delivery_changed"
    assert result.draft.delivery_date == FRIDAY
    product = get_product(conn, "LIM-001")
    assert product is not None and product.stock_units == 240
    assert isinstance(confirm_draft(conn, lucia, result.draft.version), Confirmed)


def test_expired_draft_forgets_its_date(conn: Connection, lucia: User) -> None:
    set_delivery_date(conn, lucia, NEXT_TUESDAY)
    conn.execute("UPDATE drafts SET updated_at = now() - interval '25 hours'")

    assert get_draft(conn, lucia).delivery_date is None
    assert set_draft_line(conn, lucia, "LIM-001", 1).delivery_date == TUESDAY


def test_pressing_twice_after_the_cutoff_returns_the_order(
    conn: Connection, lucia: User, monkeypatch: pytest.MonkeyPatch
) -> None:
    draft = set_draft_line(conn, lucia, "LIM-001", 1)
    first = confirm_draft(conn, lucia, draft.version)
    set_clock(monkeypatch, at(MONDAY, 16, 1))

    assert isinstance(first, Confirmed)
    assert confirm_draft(conn, lucia, draft.version) == first


def test_admin_has_no_deliveries(conn: Connection, lucia: User) -> None:
    admin = get_user(conn, "admin")
    assert admin is not None

    with pytest.raises(PermissionError):
        list_deliveries(conn, admin)


def test_no_delivery_on_christmas_or_new_year(conn: Connection, lucia: User, monkeypatch: pytest.MonkeyPatch) -> None:
    set_clock(monkeypatch, at(date(2026, 12, 24), 9))  # Both holidays are Fridays, a delivery day in Luque.

    assert list_deliveries(conn, lucia) == [date(2026, 12, 29), date(2027, 1, 5), date(2027, 1, 8)]


def test_new_holiday_needs_a_new_confirmation(conn: Connection, lucia: User) -> None:
    draft = set_draft_line(conn, lucia, "LIM-001", 1)
    conn.execute("INSERT INTO holidays (day, name) VALUES (%s, 'Feriado por decreto')", (TUESDAY,))

    result = confirm_draft(conn, lucia, draft.version)

    assert isinstance(result, NotConfirmed)
    assert result.reason == "delivery_changed"
    assert result.draft.delivery_date == FRIDAY
