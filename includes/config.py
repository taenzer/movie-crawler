from __future__ import annotations

import json
import os
import sys
import tempfile
from datetime import datetime, timezone
from typing import Any, Optional


APP_NAME = "movie-crawler"
CONFIG_FILENAME = "config.json"
TMDB_KEY_FIELD = "tmdb_api_key"


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _try_load_dotenv() -> None:
    try:
        from dotenv import load_dotenv  # type: ignore

        load_dotenv()
    except Exception:
        return


def _user_config_dir() -> str:
    """Returns a per-user config directory that is writable.

    Prefer %APPDATA%/movie-crawler on Windows.
    """

    try:
        from platformdirs import user_config_dir  # type: ignore

        return user_config_dir(APP_NAME)
    except Exception:
        appdata = os.getenv("APPDATA")
        if appdata:
            return os.path.join(appdata, APP_NAME)
        return os.path.join(os.path.expanduser("~"), f".{APP_NAME}")


def _user_data_dir() -> str:
    """Returns a per-user data directory that is writable."""

    try:
        from platformdirs import user_data_dir  # type: ignore

        return user_data_dir(APP_NAME)
    except Exception:
        localappdata = os.getenv("LOCALAPPDATA")
        if localappdata:
            return os.path.join(localappdata, APP_NAME)
        return os.path.join(os.path.expanduser("~"), f".{APP_NAME}-data")


def _config_path() -> str:
    return os.path.join(_user_config_dir(), CONFIG_FILENAME)


def _read_json_file(path: str) -> dict[str, Any]:
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            return data
    except FileNotFoundError:
        return {}
    except Exception:
        return {}
    return {}


def _atomic_write_json(path: str, data: dict[str, Any]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(prefix="cfg-", suffix=".json", dir=os.path.dirname(path))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
        os.replace(tmp_path, path)
    finally:
        try:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
        except Exception:
            pass


def load_config() -> dict[str, Any]:
    return _read_json_file(_config_path())


def save_config(cfg: dict[str, Any]) -> None:
    _atomic_write_json(_config_path(), cfg)


def set_tmdb_api_key(api_key: str) -> None:
    api_key = (api_key or "").strip()
    cfg = load_config()
    cfg[TMDB_KEY_FIELD] = api_key
    cfg.setdefault("created_at", _utc_now_iso())
    cfg["updated_at"] = _utc_now_iso()
    save_config(cfg)


def _prompt_for_tmdb_api_key() -> str:
    message = (
        "TMDB API-Key fehlt. Bitte gib deinen TMDB Read Access Token (v4) ein.\n"
        "(Eingabe ist versteckt; wird lokal im Benutzerprofil gespeichert.)\n> "
    )

    try:
        from prompt_toolkit import prompt  # type: ignore

        return prompt(message, is_password=True).strip()
    except Exception:
        import getpass

        return getpass.getpass(message).strip()


def _test_tmdb_key(api_key: str) -> Optional[str]:
    """Returns None if key seems valid, else an error message string."""

    try:
        import requests

        r = requests.get(
            "https://api.themoviedb.org/3/configuration",
            headers={"accept": "application/json", "Authorization": f"Bearer {api_key}"},
            timeout=10,
        )
        if r.status_code == 200:
            return None
        if r.status_code in (401, 403):
            return "Ungültiger/abgelehnter Key (401/403)."
        return f"TMDB-Test fehlgeschlagen (HTTP {r.status_code})."
    except Exception:
        # Offline/Proxy/etc. — nicht blockieren, nur nicht verifizieren.
        return None


def get_tmdb_api_key(*, allow_prompt: bool = True) -> str:
    """Returns TMDB API key from env/config; prompts once on first run."""

    _try_load_dotenv()

    api_key = (os.getenv("TMDB_API_KEY") or os.getenv("API_KEY") or "").strip()
    if api_key:
        return api_key

    cfg = load_config()
    cfg_key = str(cfg.get(TMDB_KEY_FIELD, "") or "").strip()
    if cfg_key:
        return cfg_key

    if not allow_prompt:
        return ""

    for _ in range(3):
        entered = _prompt_for_tmdb_api_key()
        if not entered:
            continue
        err = _test_tmdb_key(entered)
        if err:
            print(err)
            continue
        set_tmdb_api_key(entered)
        return entered

    raise RuntimeError("Kein gültiger TMDB API-Key angegeben.")


def get_tmdb_headers() -> dict[str, str]:
    api_key = get_tmdb_api_key(allow_prompt=True)
    return {"accept": "application/json", "Authorization": f"Bearer {api_key}"}


def _is_writable_dir(path: str) -> bool:
    try:
        os.makedirs(path, exist_ok=True)
        test_path = os.path.join(path, ".write_test")
        with open(test_path, "w", encoding="utf-8") as f:
            f.write("ok")
        os.remove(test_path)
        return True
    except Exception:
        return False


def get_runtime_base_dir() -> str:
    """Directory next to entry script / exe."""

    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(sys.argv[0] or __file__))


def get_data_root_dir() -> str:
    """A writable directory for generated movie data."""

    # Keep current behavior when possible: ./data next to exe/script.
    candidate = os.path.join(get_runtime_base_dir(), "data")
    if _is_writable_dir(candidate):
        return candidate

    # Fallback: per-user data dir.
    fallback = os.path.join(_user_data_dir(), "data")
    os.makedirs(fallback, exist_ok=True)
    return fallback
