
import json
from datetime import datetime, timezone
from uuid import UUID

from .exceptions import ValidationError


# ----------------------------------------
# JSON request validation
# ----------------------------------------

def _reject_json_constant(value):
    raise ValueError(f"Invalid JSON constant: {value}")


def parse_request(request):
    """Convert a JSON request string into a dictionary."""

    if not isinstance(request, str):
        raise ValidationError(
            "Request must be a JSON string."
        )

    try:
        data = json.loads(
            request,
            parse_constant=_reject_json_constant,
        )
    except (ValueError, RecursionError) as exc:
        raise ValidationError(
            "Invalid JSON request."
        ) from exc

    if not isinstance(data, dict):
        raise ValidationError(
            "Request must contain a JSON object."
        )

    return data


# ----------------------------------------
# Required field validation
# ----------------------------------------

def require_fields(data, *fields):
    """Ensure that all required fields are present."""

    if not isinstance(data, dict):
        raise ValidationError(
            "Expected an object."
        )

    missing = [
        field
        for field in fields
        if field not in data
    ]

    if missing:
        raise ValidationError(
            "Missing required fields: "
            + ", ".join(missing)
        )

    return data


# ----------------------------------------
# Nested object validation
# ----------------------------------------

def validate_object(value, field_name):
    """Validate a nested JSON object."""

    if not isinstance(value, dict):
        raise ValidationError(
            f"{field_name} must be an object."
        )

    return value


# ----------------------------------------
# String validation
# ----------------------------------------

def validate_string(
    value,
    field_name,
    max_length,
    allow_empty=False,
):
    """Validate string type, content and length."""

    if not isinstance(value, str):
        raise ValidationError(
            f"{field_name} must be a string."
        )

    if not allow_empty and not value.strip():
        raise ValidationError(
            f"{field_name} cannot be empty."
        )

    if len(value) > max_length:
        raise ValidationError(
            f"{field_name} cannot exceed "
            f"{max_length} characters."
        )

    return value


# ----------------------------------------
# UUID validation
# ----------------------------------------

def validate_uuid(value, field_name="id"):
    """Convert a valid UUID string into a UUID object."""

    if not isinstance(value, str):
        raise ValidationError(
            f"{field_name} must be a UUID string."
        )

    try:
        return UUID(value)
    except (ValueError, AttributeError) as exc:
        raise ValidationError(
            f"{field_name} must be a valid UUID."
        ) from exc


# ----------------------------------------
# Date-time validation
# ----------------------------------------

def validate_datetime(
    value,
    field_name="creation_time",
):
    """Parse an ISO 8601 timestamp and convert it to UTC."""

    if not isinstance(value, str):
        raise ValidationError(
            f"{field_name} must be a date-time string."
        )

    try:
        # Require both date and time.
        if "T" not in value and " " not in value:
            raise ValueError("Time component is missing.")

        parsed = datetime.fromisoformat(value)

        if parsed.tzinfo is None:
            parsed = parsed.replace(
                tzinfo=timezone.utc
            )

        return parsed.astimezone(timezone.utc)

    except (ValueError, OverflowError) as exc:
        raise ValidationError(
            f"{field_name} must be a valid "
            "ISO 8601 date-time."
        ) from exc


# ----------------------------------------
# List validation
# ----------------------------------------

def validate_list(
    value,
    field_name,
    max_items=None,
    allow_empty=False,
):
    """Validate a list and its size."""

    if not isinstance(value, list):
        raise ValidationError(
            f"{field_name} must be a list."
        )

    if not allow_empty and not value:
        raise ValidationError(
            f"{field_name} cannot be empty."
        )

    if max_items is not None:
        if len(value) > max_items:
            raise ValidationError(
                f"{field_name} cannot contain more "
                f"than {max_items} items."
            )

    return value


# ----------------------------------------
# UUID list validation
# ----------------------------------------

def validate_uuid_list(
    value,
    field_name="users",
    max_items=50,
    allow_empty=False,
):
    """Validate a list of unique UUID strings."""

    items = validate_list(
        value,
        field_name,
        max_items=max_items,
        allow_empty=allow_empty,
    )

    validated_ids = [
        validate_uuid(
            item,
            f"{field_name}[{index}]",
        )
        for index, item in enumerate(items)
    ]

    if len(validated_ids) != len(set(validated_ids)):
        raise ValidationError(
            f"{field_name} contains duplicate IDs."
        )

    return validated_ids


# ----------------------------------------
# Choice and status validation
# ----------------------------------------

def validate_choice(
    value,
    field_name,
    allowed_values,
):
    """Ensure a value belongs to the allowed choices."""

    allowed_values = tuple(allowed_values)

    if (
        not isinstance(value, str)
        or value not in allowed_values
    ):
        choices = ", ".join(
            str(item)
            for item in allowed_values
        )

        raise ValidationError(
            f"{field_name} must be one of: "
            f"{choices}."
        )

    return value
