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
    method: str, path: str, code: str | None = None, body: dict | None = None
) -> tuple[int, dict | list]:
    """Skickar ett riktigt anrop genom appen, så att även reglerna vid adresserna testas."""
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

    async def receive() -> dict:
        return {"type": "http.request", "body": json.dumps(body or {}).encode()}

    async def send(message: dict) -> None:
        sent.append(message)

    asyncio.run(main.app(scope, receive, send))
    answer = b"".join(message.get("body", b"") for message in sent)
    return sent[0]["status"], json.loads(answer)
