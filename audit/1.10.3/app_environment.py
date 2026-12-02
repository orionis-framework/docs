"""Isolate disposable Orionis applications from the developer's service settings."""

import os


def app_environment() -> dict[str, str]:
    """Keep the host toolchain and let each example supply its application settings."""
    prefixes = (
        "ALLOWED_",
        "APP_",
        "ARGON_",
        "AUTH_",
        "BCRYPT_",
        "CACHE_",
        "CORS_",
        "CSRF_",
        "DB_",
        "FILESYSTEM_",
        "GRANIAN_",
        "HASH_",
        "HTTP_CLIENT_",
        "LOG_",
        "MAIL_",
        "MCP_",
        "MEMCACHED_",
        "QUEUE_",
        "RATE_",
        "REALTIME_",
        "REDIS_",
        "SESSION_",
        "TASKS_",
        "TESTING_",
        "TRUSTED_",
        "VIEW_",
        "WEBSOCKET_",
    )
    return {
        key: value
        for key, value in os.environ.items()
        if not key.startswith(prefixes)
        and key not in {"LOCAL_PATH", "PUBLIC_PATH", "PYTHON_DOTENV_DISABLED"}
    } | {"PYTHONUTF8": "1"}
