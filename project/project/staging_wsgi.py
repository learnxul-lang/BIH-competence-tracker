"""Private staging WSGI adapter, independent of the production entrypoint."""
import base64
import hmac
import os
from django.core.wsgi import get_wsgi_application
from django.conf import settings
from whitenoise import WhiteNoise

if os.environ.get("DJANGO_SETTINGS_MODULE") != "project.staging_settings":
    raise RuntimeError("Staging settings required")
django_app = get_wsgi_application()
from users import learning_library
learning_library.LEARNING_HOST = os.environ["RENDER_EXTERNAL_HOSTNAME"]
static_app = WhiteNoise(django_app, root=str(settings.STATIC_ROOT), prefix="static/")
expected = "Basic " + base64.b64encode(("qa:" + os.environ["BIH_STAGING_GATE_SECRET"]).encode()).decode()

def respond(start_response, status, body, more=()):
    start_response(status, [("Content-Type", "text/plain; charset=utf-8"),
                 ("Cache-Control", "no-store"), ("X-Robots-Tag", "noindex, nofollow"), *more])
    return [body]

def application(environ, start_response):
    path = environ.get("PATH_INFO", "")
    if path == "/healthz" and environ.get("REQUEST_METHOD") == "GET":
        return respond(start_response, "200 OK", b"staging-ready")
    if not hmac.compare_digest(environ.get("HTTP_AUTHORIZATION", "").encode(), expected.encode()):
        return respond(start_response, "401 Unauthorized", b"Private DS201 staging",
                       [("WWW-Authenticate", 'Basic realm="DS201 isolated QA"')])
    if not (path in {"/login/", "/logout/"} or path.startswith("/learn/ds201/") or path.startswith("/static/")):
        return respond(start_response, "404 Not Found", b"Not available in staging")
    def noindex(status, headers, exc_info=None):
        headers = [(k, v) for k, v in headers if k.lower() != "x-robots-tag"]
        headers.append(("X-Robots-Tag", "noindex, nofollow, noarchive"))
        return start_response(status, headers, exc_info)
    return static_app(environ, noindex)
