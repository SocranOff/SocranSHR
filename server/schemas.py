from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, HttpUrl

TITLE_LIMIT = 120


def valid_url(value: str) -> bool:
    if not value.lower().startswith(("http://", "https://")):
        return False
    if "\\" in value or not value.isprintable():
        return False
    if any(char.isspace() for char in value):
        return False
    try:
        parts = urlsplit(value)
        if not parts.hostname or parts.port == 0:
            return False
        host = HttpUrl(value).host
    except ValueError:
        return False
    return host is not None and ".." not in host and not host.startswith(".")


class NewLink(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    user_id: int
    original_url: str
    title: str | None = Field(default=None, min_length=1, max_length=TITLE_LIMIT)


class Rename(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=TITLE_LIMIT)
