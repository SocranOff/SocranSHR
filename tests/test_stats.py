import requests

from bot.charts import make_chart
from server import utils


def test_stats(api, monkeypatch):
    def set_time(value):
        monkeypatch.setattr(utils, "utc_now", lambda: value + "+00:00")

    set_time("2026-12-01T18:59:59")
    url = api().json()["short_url"]
    initial = api("GET", "/1/stats").json()
    assert initial == {"total": 0, "daily": {"2026-12-01": 0}}
    assert make_chart(initial["daily"]).startswith(b"\x89PNG")
    for moment in ["01T18:59:59", "01T19:00:00", "02T07:00:00", "04T01:00:00"]:
        set_time("2026-12-" + moment)
        requests.get(url, allow_redirects=False, timeout=5)
    stats = api("GET", "/1/stats").json()
    assert stats["total"] == 4
    assert stats["daily"] == {
        "2026-12-01": 1, "2026-12-02": 2, "2026-12-03": 0, "2026-12-04": 1,
    }
    assert make_chart(stats["daily"]).startswith(b"\x89PNG")
