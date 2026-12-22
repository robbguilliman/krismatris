"""Isolerad testserver för Playwright E2E-tester.

Startar FastAPI med en temporär SQLite-databas och en temporär .env så att
varken backend/wargame.db eller backend/.env någonsin rörs.
"""

import atexit
import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND))

TEMP_DIR = Path(tempfile.mkdtemp(prefix="krigsspelsledaren-e2e-"))
atexit.register(lambda: shutil.rmtree(TEMP_DIR, ignore_errors=True))

GM_CODE = os.environ.get("E2E_GM_CODE", "e2e-gm-code-1234")
PORT = int(os.environ.get("E2E_PORT", "8174"))

env_file = TEMP_DIR / ".env"
env_file.write_text(f"GM_CODE={GM_CODE}\n", encoding="utf-8")
os.environ["KRISMATRIS_AI"] = "av"

import db  # noqa: E402
import settings  # noqa: E402

db.DB_PATH = TEMP_DIR / "e2e.db"
settings.ENV_PATH = env_file

import main  # noqa: E402
import uvicorn  # noqa: E402

if __name__ == "__main__":
    uvicorn.run(main.app, host="127.0.0.1", port=PORT, log_level="warning")
