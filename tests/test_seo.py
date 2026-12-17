import inspect

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.testclient import TestClient

from beaverhabits.frontend import layout
from beaverhabits.main import Digest


def test_api_docs_noindex_and_head_middleware():
    test_app = FastAPI()
    test_app.middleware("http")(Digest)

    @test_app.get("/demo")
    def _page():
        return HTMLResponse("<html><body>/demo</body></html>")

    client = TestClient(test_app)

    for path in ["/docs", "/redoc", "/openapi.json"]:
        resp = client.get(path)
        assert resp.status_code == 200
        assert resp.headers.get("x-robots-tag") == "noindex, nofollow"

    get_resp = client.get("/demo")
    assert get_resp.status_code == 200
    assert "/demo" in get_resp.text
    head_resp = client.head("/demo")
    assert head_resp.status_code == 200
    assert head_resp.content == b""


def test_layout_has_no_external_author_resources():
    layout_src = inspect.getsource(layout.custom_headers)
    # Personal fork: no links to the original author's resources should be emitted.
    assert "beaverhabits.com" not in layout_src
    assert "daya0576" not in layout_src

    help_src = inspect.getsource(layout.show_help_dialog)
    assert "https://github.com/daya0576/beaverhabits" in help_src
    assert "beaverhabits.com" not in help_src


def test_layout_declares_language_and_disables_translation():
    src = inspect.getsource(layout.custom_headers)
    assert '<meta name="google" content="notranslate">' in src
    assert 'document.documentElement.lang = "ru"' in src
    assert 'document.documentElement.setAttribute("translate", "no")' in src
