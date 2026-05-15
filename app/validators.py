from app.exceptions import AppError


def parse_json_payload(request):
    payload = request.get_json(silent=True)
    if payload is None:
        raise AppError("Invalid request body.", 400)
    return payload


def require_text(payload, key, label, max_length=255):
    value = (payload.get(key) or "").strip()
    if not value:
        raise AppError(f"{label} is required.", 400)
    if len(value) > max_length:
        raise AppError(f"{label} is too long.", 400)
    return value


def optional_text(payload, key, max_length=500):
    value = (payload.get(key) or "").strip()
    if len(value) > max_length:
        raise AppError(f"{key.replace('_', ' ').title()} is too long.", 400)
    return value


def require_int(payload, key, label, minimum=None):
    raw_value = payload.get(key)
    try:
        value = int(raw_value)
    except (TypeError, ValueError):
        raise AppError(f"{label} must be a whole number.", 400) from None
    if minimum is not None and value < minimum:
        raise AppError(f"{label} must be at least {minimum}.", 400)
    return value


def require_decimal(payload, key, label, minimum=None):
    raw_value = payload.get(key)
    try:
        value = float(raw_value)
    except (TypeError, ValueError):
        raise AppError(f"{label} must be a number.", 400) from None
    if minimum is not None and value < minimum:
        raise AppError(f"{label} must be at least {minimum}.", 400)
    return round(value, 2)
