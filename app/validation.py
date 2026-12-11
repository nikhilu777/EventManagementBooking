from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation


CATEGORIES = {"concert", "conference", "sports", "theatre"}
EVENT_FIELDS = {
    "event_code",
    "name",
    "venue",
    "category",
    "starts_at",
    "ticket_price",
    "seats_available",
}


class ValidationError(ValueError):
    pass


def parse_event_data(data, existing=None):
    if not isinstance(data, dict):
        raise ValidationError("A JSON object is required.")

    values = {}
    source = dict(existing or {})
    source.update(data)
    missing = EVENT_FIELDS.difference(source)
    if missing:
        raise ValidationError(
            "Missing required fields: " + ", ".join(sorted(missing)) + "."
        )

    for field in ("event_code", "name", "venue"):
        value = source[field]
        if not isinstance(value, str) or not value.strip():
            raise ValidationError(f"{field} must be a non-empty string.")
        values[field] = value.strip()
    if len(values["event_code"]) > 40:
        raise ValidationError("event_code must be 40 characters or fewer.")
    if len(values["name"]) > 160 or len(values["venue"]) > 160:
        raise ValidationError("name and venue must be 160 characters or fewer.")

    category = source["category"]
    if not isinstance(category, str) or category.lower() not in CATEGORIES:
        raise ValidationError(
            "category must be one of: " + ", ".join(sorted(CATEGORIES)) + "."
        )
    values["category"] = category.lower()

    starts_at = source["starts_at"]
    if isinstance(starts_at, datetime):
        parsed_date = starts_at
    elif isinstance(starts_at, str):
        try:
            parsed_date = datetime.fromisoformat(starts_at.replace("Z", "+00:00"))
        except ValueError as error:
            raise ValidationError("starts_at must be a valid ISO 8601 date-time.") from error
    else:
        raise ValidationError("starts_at must be a valid ISO 8601 date-time.")
    if parsed_date.tzinfo is None:
        parsed_date = parsed_date.replace(tzinfo=timezone.utc)
    values["starts_at"] = parsed_date.astimezone(timezone.utc).replace(tzinfo=None)

    try:
        price = Decimal(str(source["ticket_price"]))
    except (InvalidOperation, ValueError, TypeError) as error:
        raise ValidationError("ticket_price must be a valid positive amount.") from error
    if not price.is_finite() or price <= 0 or price.as_tuple().exponent < -2:
        raise ValidationError("ticket_price must be positive with at most 2 decimals.")
    values["ticket_price"] = price

    seats = source["seats_available"]
    if isinstance(seats, bool) or not isinstance(seats, int) or seats < 0:
        raise ValidationError("seats_available must be a whole number of 0 or more.")
    values["seats_available"] = seats
    return values


def parse_ticket_count(value):
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValidationError("tickets must be a whole number of at least 1.")
    return value


def parse_positive_integer(value, field_name):
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValidationError(f"{field_name} must be a whole number of at least 1.")
    return value


def parse_filter_datetime(value, field_name):
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (ValueError, AttributeError) as error:
        raise ValidationError(f"{field_name} must be a valid ISO 8601 date-time.") from error
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc).replace(tzinfo=None)
