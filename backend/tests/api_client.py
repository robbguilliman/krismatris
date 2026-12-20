"""Hjälp för tester som skickar riktiga anrop med en kod."""

import asyncio
import json

import db
import main


def player_codes() -> list[str]:
    with db.open_db() as connection:
        rows = connection.execute("SELECT access_code FROM actors ORDER BY id").fetchall()
    return [row["access_code"] for row in rows]


def request(
    method: str, path: str, code: str | None = None, body: dict | str | None = None
) -> tuple[int, dict | list]:
    """Skickar ett riktigt anrop genom appen, så att även reglerna vid adresserna testas."""
    status, content = raw_request(method, path, code, body)
    return status, json.loads(content)


def raw_request(
    method: str, path: str, code: str | None = None, body: dict | str | None = None
) -> tuple[int, bytes]:
    """Som request, men svaret tolkas inte. För filer."""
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
    }
    sent: list[dict] = []
    content = body if isinstance(body, str) else json.dumps(body or {})  # text skickas som den är

    unread = [{"type": "http.request", "body": content.encode()}]

    async def receive() -> dict:
        if not unread:
            await asyncio.Event().wait()  # webbläsaren väntar på svaret och skickar inget mer
        return unread.pop()

    async def send(message: dict) -> None:
        sent.append(message)

    asyncio.run(main.app(scope, receive, send))
    answer = b"".join(message.get("body", b"") for message in sent)
    return sent[0]["status"], answer
