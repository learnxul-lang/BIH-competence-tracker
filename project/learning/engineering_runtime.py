"""Opaque-origin execution frame for JS/TS, validation and static web previews."""
import base64
import hashlib
import json
from pathlib import Path
from django.http import HttpResponse
from django.views.decorators.clickjacking import xframe_options_sameorigin
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET
from .python_runtime import runtime_required

CDN_TS = "https://cdnjs.cloudflare.com/ajax/libs/typescript/5.9.3/typescript.min.js"
CDN_YAML = "https://cdnjs.cloudflare.com/ajax/libs/js-yaml/4.1.1/js-yaml.min.js"

@runtime_required
@never_cache
@require_GET
@xframe_options_sameorigin
def engineering_frame(request):
    root = Path(__file__).parent
    worker = (root / "engineering_worker.js").read_text(encoding="utf-8")
    bridge = (root / "engineering_bridge.js").read_text(encoding="utf-8")
    script = "const workerSource = " + json.dumps(worker).replace("<", "\\u003c") + ";\n" + bridge
    digest = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
    response = HttpResponse('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Isolated engineering runtime</title></head><body><main id="preview"></main><script>' + script + '</script></body></html>')
    response["Content-Security-Policy"] = ("default-src 'none'; base-uri 'none'; object-src 'none'; form-action 'none'; frame-ancestors 'self'; sandbox allow-scripts; "
        f"script-src 'sha256-{digest}' 'unsafe-eval' blob: {CDN_TS} {CDN_YAML}; worker-src blob:; connect-src 'none'; style-src 'unsafe-inline'; img-src 'none'; font-src 'none'; frame-src 'none'")
    response["Referrer-Policy"] = "no-referrer"
    response["X-Robots-Tag"] = "noindex, nofollow"
    return response
