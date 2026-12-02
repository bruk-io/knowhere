"""Starts the real app as a process and queries it over HTTP. Only the courses service is a stand-in."""

import json
import os
import socket
import subprocess
import sys
import threading
import time
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import httpx
import pytest

SRC = Path(__file__).parent.parent.parent / "src"


class CoursesService(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        end_time = datetime.now(UTC) + timedelta(minutes=3)
        body = {"id": "1", "price": {"amount": 1999, "currency": "USD"}, "end_time": end_time.isoformat()}
        payload = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, format: str, *args: object) -> None:
        return


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port: int = probe.getsockname()[1]
        return port


@pytest.fixture
def app_url() -> Iterator[str]:
    courses = ThreadingHTTPServer(("127.0.0.1", 0), CoursesService)
    threading.Thread(target=courses.serve_forever, daemon=True).start()
    port = free_port()
    environment = {**os.environ, "HTTP_TARGETS_COURSES": f"http://127.0.0.1:{courses.server_port}"}
    command = [sys.executable, "-m", "uvicorn", "app:from_environment", "--factory", "--app-dir", str(SRC)]
    app = subprocess.Popen([*command, "--port", str(port), "--log-level", "warning"], env=environment)
    url = f"http://127.0.0.1:{port}/"
    try:
        for _ in range(100):
            try:
                httpx.get(url, timeout=0.2)
                break
            except httpx.HTTPError:
                time.sleep(0.1)
        yield url
    finally:
        app.terminate()
        app.wait(timeout=10)
        courses.shutdown()


def test_the_started_app_answers_a_query(app_url: str) -> None:
    query = '{ course(id: "1") { id courseCard { priceLabel badge } } }'

    response = httpx.post(app_url, json={"query": query}, timeout=5)

    assert response.json() == {
        "data": {"course": {"id": "1", "courseCard": {"priceLabel": "$19.99", "badge": "Ending soon"}}}
    }
