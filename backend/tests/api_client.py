"""Hjälp för tester som skickar riktiga anrop med en kod."""

import asyncio
import json

import db
import main


def player_codes() -> list[str]:
    with db.open_db() as connection:
        rows = connection.execute("SELECT access_code FROM actors ORDER BY id").fetchall()
    return [row["access_code"] for row in rows]


def view_codes() -> list[str]:
    with db.open_db() as connection:
        rows = connection.execute("SELECT view_code FROM actors ORDER BY id").fetchall()
    return [row["view_code"] for row in rows]


def request(
    method: str,
    path: str,
    code: str | None = None,
    body: dict | str | bytes | None = None,
    device: str = "127.0.0.1",
) -> tuple[int, dict | list]:
    """Skickar ett riktigt anrop genom appen, så att även reglerna vid adresserna testas."""
    status, content = raw_request(method, path, code, body, device)
    return status, json.loads(content)


def raw_request(
    method: str,
    path: str,
    code: str | None = None,
    body: dict | str | bytes | None = None,
    device: str = "127.0.0.1",
) -> tuple[int, bytes]:
    """Som request, men svaret tolkas inte. För filer."""
    messages = send(method, path, code, body, device)
    return messages[0]["status"], b"".join(message.get("body", b"") for message in messages)


def send(
    method: str, path: str, code: str | None, body: dict | str | bytes | None, device: str
) -> list[dict]:
    """Hela svaret, med huvudena i det första meddelandet. device är adressen det kommer från."""
    path, _, query = path.partition("?")
    headers = [(b"content-type", b"application/json")]
    if code is not None:
        headers.append((b"x-access-code", code.encode()))
    scope = {
        "type": "http",
        "method": method,
        "path": path,
        "query_string": query.encode(),
        "headers": headers,
        "client": (device, 50000),
        "server": ("192.168.1.20", 8000),
    }
    sent: list[dict] = []
    if isinstance(body, bytes):
        raw = body
    else:
        raw = (body if isinstance(body, str) else json.dumps(body or {})).encode()

    unread = [{"type": "http.request", "body": raw}]

    async def receive() -> dict:
        if not unread:
            await asyncio.Event().wait()  # webbläsaren väntar på svaret och skickar inget mer
        return unread.pop()

    async def collect(message: dict) -> None:
        sent.append(message)

    asyncio.run(main.app(scope, receive, collect))
    return sent
