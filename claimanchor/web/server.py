"""A small standard-library HTTP server for the web interface and JSON API."""

import json
import os
import sys
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict

from .. import __version__
from ..checker import check
from ..examples import EXAMPLES, POLICY
from ..text import split_sentences

STATIC_DIR = Path(__file__).resolve().parent / "static"

# Only these paths are served, so a request can never reach other files.
STATIC_FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/favicon.svg": ("favicon.svg", "image/svg+xml"),
}

# Limits keep one request from tying up the server.
MAX_BODY_BYTES = 100_000
MAX_SENTENCES = 200

SECURITY_HEADERS = {
    "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-store",
}


class RequestError(Exception):
    """A problem with the client's request, reported back as JSON."""

    def __init__(self, status: HTTPStatus, message: str) -> None:
        super().__init__(message)
        self.status = status


def run_check(payload: Any) -> Dict[str, Any]:
    """Validate a decoded request body and run the checker."""
    if not isinstance(payload, dict):
        raise RequestError(HTTPStatus.BAD_REQUEST, "Send a JSON object.")
    reference, answer = payload.get("reference"), payload.get("answer")
    extended = payload.get("extended", False)
    if not isinstance(reference, str) or not isinstance(answer, str):
        raise RequestError(
            HTTPStatus.BAD_REQUEST, "'reference' and 'answer' must be text."
        )
    if not isinstance(extended, bool):
        raise RequestError(HTTPStatus.BAD_REQUEST, "'extended' must be true or false.")
    for name, text in (("reference", reference), ("answer", answer)):
        count = len(split_sentences(text))
        if count == 0:
            raise RequestError(HTTPStatus.BAD_REQUEST, f"The {name} is empty.")
        if count > MAX_SENTENCES:
            raise RequestError(
                HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
                f"The {name} has {count} sentences; the limit is {MAX_SENTENCES}.",
            )
    return check(reference, answer, extended)


def example_payload() -> Dict[str, str]:
    answer = "\n".join(e["answer"] for e in EXAMPLES if e["name"] != "supported")
    return {"reference": POLICY, "answer": f"{EXAMPLES[0]['answer']}\n{answer}"}


class Handler(BaseHTTPRequestHandler):
    server_version = f"ClaimAnchor/{__version__}"
    sys_version = ""
    timeout = 15  # seconds; drops clients that stall

    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0]
        if path in STATIC_FILES:
            name, content_type = STATIC_FILES[path]
            self._send(HTTPStatus.OK, (STATIC_DIR / name).read_bytes(), content_type)
        elif path == "/api/example":
            self._send_json(HTTPStatus.OK, example_payload())
        elif path == "/health":
            self._send_json(HTTPStatus.OK, {"status": "ok", "version": __version__})
        else:
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found."})

    def do_POST(self) -> None:
        try:
            if self.path != "/api/check":
                raise RequestError(HTTPStatus.NOT_FOUND, "Not found.")
            self._send_json(HTTPStatus.OK, run_check(self._read_json()))
        except RequestError as error:
            self._send_json(error.status, {"error": str(error)})
        except Exception as error:  # keep the server alive and hide internals
            self.log_error("check failed: %r", error)
            self._send_json(
                HTTPStatus.INTERNAL_SERVER_ERROR, {"error": "The check failed."}
            )

    def _read_json(self) -> Any:
        # Requiring this type stops other websites posting here with a plain form.
        if self.headers.get_content_type() != "application/json":
            raise RequestError(
                HTTPStatus.UNSUPPORTED_MEDIA_TYPE, "Use application/json."
            )
        try:
            length = int(self.headers.get("Content-Length", ""))
        except ValueError:
            length = -1
        if length < 0:
            raise RequestError(HTTPStatus.LENGTH_REQUIRED, "Content-Length required.")
        if length > MAX_BODY_BYTES:
            raise RequestError(
                HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
                f"The request is larger than {MAX_BODY_BYTES // 1000} KB.",
            )
        try:
            return json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, RecursionError):
            raise RequestError(HTTPStatus.BAD_REQUEST, "The body is not valid JSON.")

    def _send_json(self, status: HTTPStatus, data: Dict[str, Any]) -> None:
        body = json.dumps(data).encode("utf-8")
        self._send(status, body, "application/json; charset=utf-8")

    def _send(self, status: HTTPStatus, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        for name, value in SECURITY_HEADERS.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def log_request(self, code="-", size="-") -> None:
        if not self.path.startswith("/health"):  # health checks would flood logs
            super().log_request(code, size)


class Server(ThreadingHTTPServer):
    # On Windows, address reuse would let two servers silently share one port.
    allow_reuse_address = os.name != "nt"


def create_server(host: str, port: int) -> Server:
    return Server((host, port), Handler)


def serve(host: str, port: int) -> None:
    """Run until interrupted."""
    with create_server(host, port) as server:
        shown = "localhost" if host in ("0.0.0.0", "127.0.0.1") else host
        print(
            f"ClaimAnchor is running at http://{shown}:{server.server_port} "
            "(Ctrl+C to stop)",
            file=sys.stderr,
            flush=True,
        )
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("Stopped.", file=sys.stderr)
