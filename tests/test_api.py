import requests

from server import database, utils


def test_create_and_collision(api, monkeypatch):
    codes = iter(["Abc123", "Abc123", "Xyz789"])
    monkeypatch.setattr(utils, "generate_code", lambda: next(codes))
    first = api()
    assert first.status_code == 201
    assert first.json()["title"] == "example.com"
    second = api(title="Сайт").json()
    assert second["short_code"] == "Xyz789"
    assert second["original_url"] == first.json()["original_url"]
    requests.get(second["short_url"], allow_redirects=False, timeout=5)
    assert api("GET", "/1/stats").json()["total"] == 0
    assert api("GET", "/2/stats").json()["total"] == 1
    assert api(original_url="abc").status_code == 422


def test_redirect_and_delete(api):
    link = api().json()
    url = link["short_url"]
    assert requests.head(url, timeout=5).status_code == 302
    for _ in range(2):
        response = requests.get(url, allow_redirects=False, timeout=5)
        assert response.status_code == 302
        assert response.headers["Location"] == link["original_url"]
    assert api("GET", "/1/stats").json()["total"] == 2
    assert api("PATCH", "/1", title="Новое").status_code == 200
    assert api("GET", "/1").json()["title"] == "Новое"
    assert api("DELETE", "/1").status_code == 200
    with database.connect() as db:
        assert db.execute("SELECT COUNT(*) FROM clicks").fetchone()[0] == 0
    assert requests.get(url, timeout=5).status_code == 404
    assert api("GET", "/1").status_code == 404


def test_access(api, server):
    api()
    assert requests.get(server + "/api/links?user_id=1", timeout=5).status_code == 403
    assert api("GET", user=2).json()["items"] == []
    assert api("GET", "/1", user=2).status_code == 404
    assert api("GET", "/1/stats", user=2).status_code == 404
    assert api("PATCH", "/1", user=2, title="Чужая").status_code == 404
    assert api("DELETE", "/1", user=2).status_code == 404
    assert api("GET", "/1").json()["title"] == "example.com"


def test_pages(api):
    for i in range(6):
        api(title=str(i))
    page = api("GET").json()
    assert page["pages"] == 2
    assert [item["title"] for item in page["items"]] == list("54321")
    assert api("GET", "?page=2").json()["items"][0]["title"] == "0"
