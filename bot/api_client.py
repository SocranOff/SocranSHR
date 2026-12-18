import asyncio

import requests

from config import API_KEY, API_URL


class ApiError(Exception):
    pass


async def request(method, user_id, path="", page=None, code=None, **data):
    params = {}
    if method == "POST":
        data["user_id"] = user_id
    else:
        params["user_id"] = user_id
    if page is not None:
        params["page"] = page
    if code:
        params["code"] = code

    try:
        response = await asyncio.to_thread(
            requests.request,
            method,
            API_URL.rstrip("/") + "/api/links" + path,
            headers={"X-API-Key": API_KEY},
            params=params,
            json=data or None,
            timeout=8,
            allow_redirects=False,
        )
        if response.status_code == 404:
            raise ApiError("Ссылка не найдена или уже удалена.")
        if response.status_code == 422:
            raise ApiError("Проверьте адрес и название ссылки.")
        if response.status_code == 403:
            raise ApiError("Ошибка доступа. Проверьте настройку API_KEY.")
        response.raise_for_status()
        return response.json()
    except requests.RequestException as error:
        raise ApiError("Сервер недоступен. Попробуйте позже.") from error
