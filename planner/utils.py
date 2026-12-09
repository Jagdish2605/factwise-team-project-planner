
import json
from datetime import datetime, timezone
from uuid import UUID

from .exceptions import NotFoundError
from .validators import validate_uuid


# ----------------------------------------
# Single database record lookup
# ----------------------------------------

def get_object(
    model,
    object_id,
    field_name="id",
    queryset=None,
):
    """Retrieve a database record using its UUID."""

    if isinstance(object_id, UUID):
        validated_id = object_id
    else:
        validated_id = validate_uuid(
            object_id,
            field_name,
        )

    if queryset is None:
        queryset = model.objects.all()

    try:
        return queryset.get(pk=validated_id)

    except model.DoesNotExist as exc:
        raise NotFoundError(
            f"{model.__name__} with ID "
            f"'{validated_id}' was not found."
        ) from exc


# ----------------------------------------
# Multiple database record lookup
# ----------------------------------------

def get_objects(model, object_ids):
    """Retrieve multiple records and verify they exist."""

    validated_ids = [
        item
        if isinstance(item, UUID)
        else validate_uuid(item)
        for item in object_ids
    ]

    records = model.objects.in_bulk(validated_ids)

    missing_ids = [
        str(item)
        for item in validated_ids
        if item not in records
    ]

    if missing_ids:
        raise NotFoundError(
            f"{model.__name__} records not found: "
            + ", ".join(missing_ids)
        )

    return [
        records[item]
        for item in validated_ids
    ]


# ----------------------------------------
# Date-time serialization
# ----------------------------------------

def format_datetime(value):
    """Convert a datetime into an ISO 8601 UTC string."""

    if value is None:
        return None

    if not isinstance(value, datetime):
        raise TypeError(
            "Expected a datetime object."
        )

    if value.tzinfo is None:
        value = value.replace(
            tzinfo=timezone.utc
        )

    value = value.astimezone(timezone.utc)

    return value.isoformat().replace(
        "+00:00",
        "Z",
    )


# ----------------------------------------
# Custom JSON serialization
# ----------------------------------------

def _json_default(value):
    """Serialize UUID and datetime objects."""

    if isinstance(value, UUID):
        return str(value)

    if isinstance(value, datetime):
        return format_datetime(value)

    raise TypeError(
        f"Object of type "
        f"{type(value).__name__} "
        "is not JSON serializable."
    )


# ----------------------------------------
# JSON response generation
# ----------------------------------------

def json_response(data):
    """Convert Python data into a JSON string."""

    return json.dumps(
        data,
        default=_json_default,
        ensure_ascii=False,
        allow_nan=False,
    )
