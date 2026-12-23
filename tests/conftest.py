"""A local copy of the public OokCite API that answers from ``tests/shared``."""

from __future__ import annotations

import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from shared import SHARED

# Tokens of real collections, as the documentation uses them.
TOKENS = {"y5LhzzlOEYdo": "antics", "MIBWB7dXfZki": "mixed", "-ncrROvWhZuA": "mixed"}


class Api:
    def __init__(self, server: ThreadingHTTPServer) -> None:
        self.url = f"http://127.0.0.1:{server.server_port}"

    @staticmethod
    def token(name: str) -> str:
        return f"shared-{name}"


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        parts = self.path.strip("/").split("/")
        token = parts[3] if len(parts) > 3 else ""
        name = TOKENS.get(token, token.removeprefix("shared-"))
        suffix = ".bib" if parts[-1] == "export.bib" else ".json"
        path = SHARED / "collections" / f"{name}{suffix}"
        found = path.is_file() or name == "gateway"
        body = path.read_bytes() if path.is_file() else b"<html>Bad gateway</html>"
        self.send_response(200 if found else 404)
        kind = "application/x-bibtex" if suffix == ".bib" else "application/json"
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args: object) -> None:
        pass


@pytest.fixture(scope="session")
def api() -> Iterator[Api]:
    server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield Api(server)
    server.shutdown()
