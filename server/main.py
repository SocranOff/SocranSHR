import math
import secrets
from contextlib import asynccontextmanager
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import RedirectResponse
from pydantic import HttpUrl

from config import API_KEY, PUBLIC_URL
from server import database, utils
from server.schemas import NewLink, Rename, valid_url

PAGE_SIZE = 5


@asynccontextmanager
async def lifespan(app):
    database.init_db()
    yield


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)


def check_key(x_api_key: str = Header(default="")):
    if not API_KEY or not secrets.compare_digest(x_api_key.encode(), API_KEY.encode()):
        raise HTTPException(403, "Неверный ключ API.")


api = APIRouter(prefix="/api/links", dependencies=[Depends(check_key)])


def owned_link(db, id, user_id, code=None):
    row = db.execute(
        "SELECT * FROM links WHERE id = ? AND user_id = ?", (id, user_id)
    ).fetchone()
    if row is None or (code is not None and row["short_code"] != code):
        raise HTTPException(404, "Ссылка не найдена или удалена.")
    link = dict(row)
    link["short_url"] = PUBLIC_URL.rstrip("/") + "/" + link["short_code"]
    return link


@api.post("", status_code=201)
def create_link(data: NewLink):
    if not valid_url(data.original_url):
        raise HTTPException(422, "Проверьте адрес и укажите http:// или https://.")
    title = data.title or urlsplit(data.original_url).hostname
    with database.connect() as db:
        for _ in range(10):
            code = utils.generate_code()
            cursor = db.execute(
                """INSERT INTO links
                   (user_id, original_url, short_code, title, created_at)
                   VALUES (?, ?, ?, ?, ?) ON CONFLICT(short_code) DO NOTHING""",
                (data.user_id, data.original_url, code, title, utils.utc_now()),
            )
            if cursor.rowcount:
                return owned_link(db, cursor.lastrowid, data.user_id)
    raise HTTPException(503, "Попробуйте создать ссылку ещё раз.")


@api.get("")
def list_links(user_id: int, page: int = Query(1, ge=1)):
    with database.connect() as db:
        db.execute("BEGIN")
        total = db.execute(
            "SELECT COUNT(*) FROM links WHERE user_id = ?", (user_id,)
        ).fetchone()[0]
        pages = max(1, math.ceil(total / PAGE_SIZE))
        page = min(page, pages)
        offset = (page - 1) * PAGE_SIZE
        rows = db.execute(
            """SELECT id, title, short_code FROM links WHERE user_id = ?
               ORDER BY id DESC LIMIT ? OFFSET ?""",
            (user_id, PAGE_SIZE, offset),
        )
        return {"items": [dict(row) for row in rows], "page": page, "pages": pages}


@api.get("/{id}")
def get_link(id: int, user_id: int, code: str | None = None):
    with database.connect() as db:
        return owned_link(db, id, user_id, code)


@api.patch("/{id}")
def rename_link(id: int, user_id: int, data: Rename, code: str | None = None):
    with database.connect() as db:
        db.execute("BEGIN IMMEDIATE")
        owned_link(db, id, user_id, code)
        db.execute("UPDATE links SET title = ? WHERE id = ?", (data.title, id))
        return owned_link(db, id, user_id)


@api.delete("/{id}")
def delete_link(id: int, user_id: int, code: str | None = None):
    with database.connect() as db:
        db.execute("BEGIN IMMEDIATE")
        owned_link(db, id, user_id, code)
        db.execute("DELETE FROM links WHERE id = ?", (id,))
        return {"deleted": True}


@api.get("/{id}/stats")
def stats(id: int, user_id: int, code: str | None = None):
    with database.connect() as db:
        db.execute("BEGIN")
        link = owned_link(db, id, user_id, code)
        total = db.execute(
            "SELECT COUNT(*) FROM clicks WHERE link_id = ?", (id,)
        ).fetchone()[0]
        rows = db.execute(
            "SELECT clicked_at FROM clicks WHERE link_id = ?", (id,)
        )
        today = utils.local_date(utils.utc_now())
        daily = utils.daily_stats(link["created_at"], rows, today)
        return {"total": total, "daily": daily}


app.include_router(api)


@app.api_route("/{short_code}", methods=["GET", "HEAD"])
def redirect(short_code: str, request: Request):
    with database.connect() as db:
        db.execute("BEGIN IMMEDIATE")
        link = db.execute(
            "SELECT id, original_url FROM links WHERE short_code = ?", (short_code,)
        ).fetchone()
        if link is None:
            raise HTTPException(404, "Ссылка не найдена или удалена.")
        if request.method == "GET":
            db.execute(
                "INSERT INTO clicks (link_id, clicked_at) VALUES (?, ?)",
                (link["id"], utils.utc_now()),
            )
        url = link["original_url"]
        if not url.isascii():
            url = str(HttpUrl(url))
        return RedirectResponse(url, status_code=302, headers={"Cache-Control": "no-store"})
