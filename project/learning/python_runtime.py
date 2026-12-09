"""RISA-derived opaque-origin Pyodide bridge; never execute learner code in Django."""
import base64
import hashlib
from pathlib import Path
from django.http import HttpResponse
from django.views.decorators.clickjacking import xframe_options_sameorigin
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET
from users.access import guarded, is_participant, is_administrator, is_assessor

runtime_required = guarded(lambda user: is_participant(user) or is_administrator(user))
PRIMARY = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/"
COMPAT = "https://cdn.jsdelivr.net/pyodide/v0.29.4/full/"


@runtime_required
@never_cache
@require_GET
@xframe_options_sameorigin
def python_frame(request):
    bridge = Path(__file__).with_name("python_bridge.js").read_text(encoding="utf-8")
    digest = base64.b64encode(hashlib.sha256(bridge.encode("utf-8")).digest()).decode("ascii")
    response = HttpResponse('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Isolated BIH Python runtime</title></head><body><script>' + bridge + '</script></body></html>')
    response["Content-Security-Policy"] = ("default-src 'none'; base-uri 'none'; object-src 'none'; form-action 'none'; frame-ancestors 'self'; sandbox allow-scripts; "
        f"script-src 'sha256-{digest}' 'wasm-unsafe-eval' blob: {PRIMARY} {COMPAT}; worker-src blob:; connect-src {PRIMARY} {COMPAT}")
    response["Referrer-Policy"] = "no-referrer"
    response["X-Robots-Tag"] = "noindex, nofollow"
    return response
