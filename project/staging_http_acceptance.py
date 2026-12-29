"""Startup acceptance over actual WSGI HTTP with protected synthetic accounts only."""
import base64
import http.client
import os
import subprocess
import sys
import threading
from http.cookies import SimpleCookie
from urllib.parse import urlencode
from wsgiref.simple_server import make_server, WSGIRequestHandler

from project.staging_wsgi import application, expected
from staging_bootstrap import NAMES, password_for
from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import override_settings
from django.urls import reverse
from learning.ds201_lab_pilot import LAB_IDS, lab_snapshots, fixture_source
from learning.models import DS201LabAttempt, SubmissionGrade

HOST = os.environ["RENDER_EXTERNAL_HOSTNAME"]
NS = "public_learning:"
MARKERS = ("Are experienced", "Population size: 12", "deadline_met True bool",
           "Groups:", "Voluntary mentorship", "Record count: 12")

class Quiet(WSGIRequestHandler):
    def log_message(self, *_):
        pass

class Session:
    def __init__(self, port, gate=True):
        self.port, self.gate, self.cookies = port, gate, {}
    def request(self, path, data=None, *, csrf=True):
        headers = {"Host": HOST, "X-Forwarded-Proto": "https", "Origin": "https://" + HOST}
        if self.gate:
            headers["Authorization"] = expected
        if self.cookies:
            headers["Cookie"] = "; ".join(f"{k}={v}" for k, v in self.cookies.items())
        if data is not None:
            data = dict(data)
            if csrf and settings.CSRF_COOKIE_NAME in self.cookies:
                data["csrfmiddlewaretoken"] = self.cookies[settings.CSRF_COOKIE_NAME]
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=45)
        try:
            conn.request("POST" if data is not None else "GET", path,
                         urlencode(data) if data is not None else None, headers)
            res = conn.getresponse()
            status, h, body = res.status, dict(res.getheaders()), res.read().decode("utf-8", "replace")
            for k, v in res.getheaders():
                if k.lower() == "set-cookie":
                    cookie = SimpleCookie()
                    cookie.load(v)
                    self.cookies.update({key: val.value for key, val in cookie.items()})
            return status, h, body
        finally:
            conn.close()

    def login(self, name):
        assert self.request("/login/")[0] == 200, "Login page"
        assert self.request("/login/", {"email":name, "password":password_for(name)})[0] == 302, "Login redirect"
        assert self.cookies.get(settings.SESSION_COOKIE_NAME), "Authenticated session cookie"

def run():
    server = make_server("127.0.0.1", 0, application, handler_class=Quiet)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        port = server.server_port
        index = reverse(NS+"ds201_lab_index")
        public = Session(port, False)
        assert public.request("/healthz")[0] == 200
        assert public.request(index)[0] == 401
        assert public.request("/static/learning/python_studio.js")[0] == 401
        anon = Session(port)
        assert anon.request(index)[0] == 403
        assert anon.request("/register/")[0] == 404
        assert anon.request("/admin/")[0] == 404
        learner, second, outsider, ineligible = [Session(port) for _ in NAMES]
        for session, name in zip((learner, second, outsider, ineligible), NAMES):
            session.login(name)
        assert learner.request(index)[0] == 200
        assert second.request(index)[0] == 200
        assert outsider.request(index)[0] == 403
        assert ineligible.request(index)[0] == 403
        assert learner.request("/static/learning/python_studio.js")[0] == 200
        snapshots = lab_snapshots()
        user = get_user_model().objects.get(username=NAMES[0])
        initial_grades = SubmissionGrade.objects.count()
        paths = []
        for key, marker in zip(LAB_IDS, MARKERS):
            start = reverse(NS+"ds201_lab_start", args=[key])
            assert learner.request(start)[0] == 405
            assert learner.request(start, {"action":"start"}, csrf=False)[0] == 403
            status, headers, _ = learner.request(start, {"action":"start"})
            assert status == 302
            path = headers["Location"]
            assert path.startswith("/learn/ds201/labs/attempt/")
            paths.append(path)
            assert second.request(path)[0] == 404
            assert outsider.request(path)[0] == 403
            spec = snapshots[key]
            command = fixture_source(spec) + "\n" + spec["starter"]
            result = subprocess.run([sys.executable, "-I", "-c", command],
                                    capture_output=True, text=True, timeout=15, check=True)
            assert marker in result.stdout, key
            row = DS201LabAttempt.objects.get(user=user, lab_id=key)
            if row.status == "draft":
                status, hdr, body = learner.request(path)
                assert status == 200 and "data-python-studio" in body
                assert "no-store" in hdr["Cache-Control"]
                assert "Content-Security-Policy" in hdr and "noindex" in hdr["X-Robots-Tag"]
                evidence = {"code": spec["starter"], "explanation":"Isolated hosted HTTP acceptance",
                            "evidence":result.stdout.strip()}
                assert learner.request(path, {**evidence, "action":"save", "revision":str(row.revision)})[0] == 302
                row.refresh_from_db()
                assert row.evidence == evidence["evidence"]
                assert evidence["evidence"].splitlines()[0] in learner.request(path)[2]
                assert learner.request(path, {**evidence, "action":"submit", "revision":str(row.revision)})[0] == 302
                row.refresh_from_db()
            assert row.status == "submitted" and marker in row.evidence
            status, _, body = learner.request(path)
            assert status == 200 and "Submitted evidence" in body and "data-python-studio" not in body
            assert learner.request(path, {"action":"save", "revision":str(row.revision)})[0] == 409
            print("DS201 HOSTED HTTP PASS:", key, "starter, CSRF, draft, lock, ownership", flush=True)
        old = list(DS201LabAttempt.objects.filter(user=user).order_by("pk").values_list("pk","status","revision","evidence"))
        assert len(old) == 6 and all(x[1] == "submitted" for x in old)
        with override_settings(BIH_DS201_MODULE00_LABS_ENABLED=False):
            assert learner.request(index)[0] == 404 and learner.request(paths[0])[0] == 404
        assert learner.request(paths[0])[0] == 200
        assert old == list(DS201LabAttempt.objects.filter(user=user).order_by("pk").values_list("pk","status","revision","evidence"))
        assert SubmissionGrade.objects.count() == initial_grades
        print("DS201 HOSTED HTTP ACCEPTANCE PASS: six locked records, no new grades; cohort and kill switch verified", flush=True)
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

if __name__ == "__main__":
    run()
