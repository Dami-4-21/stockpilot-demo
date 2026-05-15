from functools import wraps

from flask import g, jsonify


def api_login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not g.get("current_user"):
            return jsonify({"message": "Authentication required."}), 401
        return view(*args, **kwargs)

    return wrapped


def api_roles_required(*roles):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            current_user = g.get("current_user")
            if not current_user:
                return jsonify({"message": "Authentication required."}), 401
            if current_user["role"] not in roles:
                return jsonify({"message": "You do not have permission for this action."}), 403
            return view(*args, **kwargs)

        return wrapped

    return decorator
