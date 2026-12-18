import threading
import time
from tempfile import NamedTemporaryFile

import pytest
import requests
import uvicorn

from server import database, main


@pytest.fixture
def temporary_db():
    with NamedTemporaryFile(dir=".", suffix=".db", delete_on_close=False) as file:
        file.close()
        yield file.name


@pytest.fixture
def server(monkeypatch, temporary_db):
    monkeypatch.setattr(database, "DATABASE_PATH", temporary_db)
    monkeypatch.setattr(main, "API_KEY", "test-key")

    config = uvicorn.Config(main.app, host="127.0.0.1", port=0, log_level="error")
    runner = uvicorn.Server(config)
    with config.bind_socket() as sock:
        host, port = sock.getsockname()
        url = f"http://{host}:{port}"
        monkeypatch.setattr(main, "PUBLIC_URL", url)
        thread = threading.Thread(target=runner.run, args=([sock],))
        thread.start()
        try:
            deadline = time.monotonic() + 5
            while not runner.started and time.monotonic() < deadline:
                time.sleep(0.01)
            assert runner.started, "Сервер не запустился за 5 секунд"
            yield url
        finally:
            runner.should_exit = True
            thread.join()


@pytest.fixture
def api(server):
    def call(method="POST", path="", user=1, **data):
        params = {}
        if method == "POST":
            data.setdefault("original_url", "https://example.com/product?q=1")
            data["user_id"] = user
        else:
            params["user_id"] = user
        return requests.request(
            method, server + "/api/links" + path, params=params,
            headers={"X-API-Key": "test-key"}, json=data or None, timeout=5,
        )
    return call

