"""Pure policy primitives; integration with database authorization is separate."""
from datetime import datetime, timedelta

DEFAULT_CAPACITY = 30
ADMINISTRATIVE_CAPACITY = 33

def capacity_category(count: int, ordinary: int = DEFAULT_CAPACITY,
                      administrative: int = ADMINISTRATIVE_CAPACITY) -> str:
    if any(type(n) is not int or n < 1 for n in (count, ordinary, administrative)):
        raise ValueError("Positive integer capacities required")
    if administrative < ordinary:
        raise ValueError("Administrative capacity must cover ordinary capacity")
    if count <= ordinary:
        return "ordinary"
    if count <= administrative:
        return "administrative"
    return "exceptional"

def authorize_capacity(count: int, approved_capacity: int, *,
                       exceptional_authorized: bool = False,
                       ordinary: int = DEFAULT_CAPACITY,
                       administrative: int = ADMINISTRATIVE_CAPACITY) -> str:
    category = capacity_category(count, ordinary, administrative)
    if type(approved_capacity) is not int or approved_capacity < count:
        raise ValueError("Group capacity exceeded")
    if category == "exceptional" and not exceptional_authorized:
        raise ValueError("Exceptional capacity requires authorization")
    return category

def effective_duration_seconds(default_minutes: int,
                               custom_minutes: int | None = None,
                               extra_seconds: int = 0) -> int:
    if type(default_minutes) is not int or not 5 <= default_minutes <= 240:
        raise ValueError("Invalid default duration")
    minutes = default_minutes if custom_minutes is None else custom_minutes
    if type(minutes) is not int or not default_minutes <= minutes <= 240:
        raise ValueError("Invalid individual duration")
    if type(extra_seconds) is not int or extra_seconds < 0:
        raise ValueError("Invalid extra time")
    total = minutes * 60 + extra_seconds
    if total > 240 * 60:
        raise ValueError("Maximum supported duration exceeded")
    return total

def deadline(opened_at: datetime, default_minutes: int,
             custom_minutes: int | None = None, extra_seconds: int = 0) -> datetime:
    if opened_at.utcoffset() is None:
        raise ValueError("Timezone-aware opening required")
    return opened_at + timedelta(seconds=effective_duration_seconds(
        default_minutes, custom_minutes, extra_seconds))

def can_extend(now: datetime, current_deadline: datetime, submitted: bool) -> bool:
    if now.utcoffset() is None or current_deadline.utcoffset() is None:
        raise ValueError("Timezone-aware timestamps required")
    return not submitted and now < current_deadline
