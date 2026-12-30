"""A free model going down must not cost the summaries while other free models answer.

From 2026-12-24 the digest shipped six times without summaries. The configured model,
`nvidia/nemotron-3-ultra-550b-a55b:free`, was still in the catalogue, but its only endpoint
was down and every call came back 404. These tests replay that day against a real local
server: nothing is stubbed but the provider.
"""

from __future__ import annotations

import json
import threading
import time
import urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

import llm
from distill import synthesize

USUAL = "nvidia/nemotron-3-ultra-550b-a55b:free"
FIRST, SECOND = llm.SYNTHESIS_STANDINS
FREE, PAID = {"prompt": "0", "completion": "0"}, {"prompt": "0.000001", "completion": "0"}

URL = "https://arxiv.org/abs/1"
USER = "TODAY=2026-12-30\n\n" + json.dumps(
    [{"title": "A Paper", "category": "research", "url": URL, "source": "arXiv", "score": 4}]
)
DIGEST = f"# AI Radar — 2026-12-30\n\nOne story.\n\n## Main list\n\n### [A Paper]({URL}) · 4/5\n\nBody.\n"


@pytest.fixture
def provider(monkeypatch):
    """An OpenAI-compatible server. `replies[model]` is a status code, a digest or "hang"."""
    state = {"replies": {USUAL: 404}, "catalogue": {USUAL: FREE, FIRST: FREE, SECOND: FREE}, "calls": []}

    class Handler(BaseHTTPRequestHandler):
        def _json(self, status, payload):
            body = json.dumps(payload).encode()
            self.send_response(status)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            rows = [{"id": m, "pricing": p, "context_length": 1} for m, p in state["catalogue"].items()]
            self._json(200, {"data": rows})

        def do_POST(self):
            model = json.loads(self.rfile.read(int(self.headers["Content-Length"])))["model"]
            state["calls"].append(model)
            reply = state["replies"].get(model, DIGEST)
            if isinstance(reply, int):
                return self._json(reply, {"error": {"message": f"No endpoints found for {model}."}})
            if reply == "hang":  # keep-alive bytes forever, as on 2026-12-23
                self.send_response(200)
                self.end_headers()
                try:
                    for _ in range(100):
                        self.wfile.write(b" \n")
                        self.wfile.flush()
                        time.sleep(0.05)
                except OSError:
                    pass
                return None
            return self._json(200, {"choices": [{"message": {"content": reply}, "finish_reason": "stop"}]})

        def log_message(self, *a):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setattr(synthesize, "BACKEND", "openai")
    monkeypatch.setenv("RADAR_LLM_BASE_URL", f"http://127.0.0.1:{server.server_port}")
    monkeypatch.setenv("RADAR_LLM_API_KEY", "k")
    monkeypatch.setenv("RADAR_SYNTHESIS_MODEL", USUAL)
    for name in ("RADAR_AUTO_MODEL", "RADAR_SYNTHESIS_STANDINS"):
        monkeypatch.delenv(name, raising=False)
    yield state
    server.shutdown()
    server.server_close()


def run() -> str:
    return synthesize.synthesize_with_fallback([], "sys", USER, 1)


def test_a_dead_model_is_replaced_and_the_digest_says_so(provider, capsys):
    out = run()
    assert provider["calls"] == [USUAL, FIRST]
    assert "Degraded run" not in out
    assert f"Written by `{FIRST}`" in out
    assert "Body." in out
    synthesize.validate_report(out, USER, 1)
    assert "No endpoints found" in capsys.readouterr().err  # the provider's reason is logged


def test_a_working_model_is_never_replaced(provider):
    provider["replies"][USUAL] = DIGEST
    assert "Written by" not in run()
    assert provider["calls"] == [USUAL]


@pytest.mark.parametrize("code", [400, 404, 429, 500, 503])
def test_every_outage_status_reaches_the_second_stand_in(provider, code):
    provider["replies"] = {USUAL: code, FIRST: code}
    assert f"Written by `{SECOND}`" in run()


@pytest.mark.parametrize("code", [401, 403])
def test_a_rejected_key_is_not_retried_on_other_models(provider, code):
    provider["replies"][USUAL] = code
    assert "Degraded run" in run()
    assert provider["calls"] == [USUAL]


def test_a_stand_in_that_would_fail_publication_is_passed_over(provider):
    """Its report is otherwise rejected after this step, and the day has no edition."""
    provider["replies"][FIRST] = DIGEST.replace("2026-12-30", "2025-01-01")
    assert f"Written by `{SECOND}`" in run()


def test_when_nothing_answers_the_old_behaviour_stands(provider):
    provider["replies"] = {USUAL: 404, FIRST: 404, SECOND: 404}
    out = run()
    assert "Degraded run" in out and "404" in out
    provider["replies"] = {USUAL: 500, FIRST: 404, SECOND: 404}
    with pytest.raises(urllib.error.HTTPError) as caught:
        run()
    assert caught.value.code == 500


def test_metered_or_unlisted_models_are_never_called(provider, monkeypatch):
    provider["catalogue"] = {USUAL: FREE, FIRST: PAID, "other/paid": PAID}
    monkeypatch.setenv("RADAR_SYNTHESIS_STANDINS", f"other/paid,{FIRST},{SECOND}")
    assert "Degraded run" in run()
    assert provider["calls"] == [USUAL]


def test_stand_ins_can_be_switched_off(provider, monkeypatch):
    monkeypatch.setenv("RADAR_AUTO_MODEL", "0")
    assert "Degraded run" in run()
    assert provider["calls"] == [USUAL]


def test_a_call_that_only_sends_keep_alives_is_cut_off(provider, monkeypatch):
    monkeypatch.setattr(llm, "DEADLINE", 0.3)
    provider["replies"][USUAL] = "hang"
    before = time.monotonic()
    assert f"Written by `{FIRST}`" in run()
    assert time.monotonic() - before < 3


def test_the_budget_stops_further_models(provider, monkeypatch):
    monkeypatch.setattr(synthesize, "SYNTHESIS_BUDGET", 30)
    assert "Degraded run" in run()
    assert provider["calls"] == [USUAL]


def test_stand_ins_cannot_defeat_the_graders_separation_fence():
    """The fence compares the grader with the *configured* model. A stand-in is safe only
    if it shares that model's family or can never be chosen as a grader at all."""
    assert {llm.family(m) for m in llm.SYNTHESIS_STANDINS} <= {llm.family(USUAL), None}
