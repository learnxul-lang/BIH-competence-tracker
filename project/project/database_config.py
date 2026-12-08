"""Parse provider-injected PostgreSQL URLs without exposing credentials."""
from urllib.parse import parse_qs, unquote, urlsplit
from django.core.exceptions import ImproperlyConfigured


def postgres_url_config(value, *, production=False, serverless=False):
    try:
        url = urlsplit(value)
        query = parse_qs(url.query, keep_blank_values=True, strict_parsing=True)
        if (url.scheme not in {"postgres", "postgresql"} or not url.hostname
                or not url.username or not url.password or not url.path.strip("/") or url.fragment
                or any(key not in {"sslmode", "channel_binding", "connect_timeout"} for key in query)
                or any(len(values) != 1 for values in query.values())):
            raise ValueError
        options = {key: values[0] for key, values in query.items()}
        options.setdefault("sslmode", "require" if production else "prefer")
        options.setdefault("connect_timeout", "10")
        if production and options["sslmode"] not in {"require", "verify-ca", "verify-full"}:
            raise ValueError
        if "channel_binding" in options and options["channel_binding"] not in {"disable", "prefer", "require"}:
            raise ValueError
        if not 1 <= int(options["connect_timeout"]) <= 60:
            raise ValueError
        port = url.port or 5432
        return {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": unquote(url.path.lstrip("/")),
            "USER": unquote(url.username),
            "PASSWORD": unquote(url.password),
            "HOST": url.hostname,
            "PORT": str(port),
            "CONN_MAX_AGE": 0 if serverless or not production else 60,
            "CONN_HEALTH_CHECKS": True,
            "DISABLE_SERVER_SIDE_CURSORS": serverless,
            "OPTIONS": options,
        }
    except (ValueError, TypeError, AttributeError):
        raise ImproperlyConfigured("Invalid PostgreSQL connection URL; check server-side database settings.") from None
