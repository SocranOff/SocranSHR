import secrets
import string
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

LOCAL_ZONE = ZoneInfo("Asia/Yekaterinburg")


def generate_code():
    alphabet = string.ascii_letters + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(6))


def utc_now():
    return datetime.now(UTC).isoformat()


def local_date(timestamp):
    return datetime.fromisoformat(timestamp).astimezone(LOCAL_ZONE).date()


def daily_stats(created_at, clicks, today):
    first = local_date(created_at)
    days = (today - first).days + 1
    counts = {}
    for i in range(days):
        day = first + timedelta(days=i)
        counts[day.isoformat()] = 0

    for row in clicks:
        day = local_date(row["clicked_at"])
        counts[day.isoformat()] += 1
    return counts
