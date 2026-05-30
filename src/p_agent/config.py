from __future__ import annotations

import json
import os
from pathlib import Path


CONFIG_DIR = Path.home() / ".p-agent-mistral"
CREDENTIALS_FILE = CONFIG_DIR / "credentials.json"


def resolve_api_key(explicit: str | None) -> str:
    if explicit:
        return explicit.strip()
    env_key = os.environ.get("MISTRAL_API_KEY", "").strip()
    if env_key:
        return env_key
    saved = load_saved_api_key()
    if saved:
        return saved
    raise ValueError("Mistral API key is required.")


def load_saved_api_key() -> str | None:
    if not CREDENTIALS_FILE.is_file():
        return None
    try:
        data = json.loads(CREDENTIALS_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None
    key = str(data.get("api_key", "")).strip()
    return key or None


def save_api_key(key: str) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CREDENTIALS_FILE.write_text(
        json.dumps({"api_key": key.strip()}, indent=2),
        encoding="utf-8",
    )


def clear_saved_api_key() -> None:
    if CREDENTIALS_FILE.is_file():
        CREDENTIALS_FILE.unlink(missing_ok=True)


def resolve_workspace(path: str | None) -> Path:
    workspace = Path(path or os.getcwd()).resolve()
    if not workspace.is_dir():
        raise ValueError(f"Workspace is not a directory: {workspace}")
    return workspace


DEFAULT_MODEL = os.environ.get("P_AGENT_MODEL", "ministral-8b-latest")
