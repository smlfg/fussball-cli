"""Lokale Konfiguration und Watch-Zustand (0600, keine Secrets)."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from .errors import AppError


def config_dir() -> Path:
    override = os.environ.get("FUSSBALL_CONFIG_DIR")
    if override:
        path = Path(override).expanduser()
    else:
        xdg = os.environ.get("XDG_CONFIG_HOME")
        if xdg:
            path = Path(xdg).expanduser() / "fussball"
        else:
            path = Path.home() / ".config" / "fussball"
    try:
        path.mkdir(parents=True, exist_ok=True, mode=0o700)
        os.chmod(path, 0o700)
    except OSError as exc:
        raise AppError(
            1,
            f"Config-Verzeichnis nicht nutzbar: {path} ({exc.__class__.__name__})",
            "Schreibrechte für das Config-Verzeichnis prüfen oder FUSSBALL_CONFIG_DIR setzen.",
        ) from exc
    return path


def config_path() -> Path:
    return config_dir() / "config.json"


def watch_path() -> Path:
    return config_dir() / "watch.json"


def read_json(path: Path, label: str) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise AppError(
            1,
            f"kaputte {label}: {path} ist kein gültiges JSON",
            "`fussball config reset` ausführen und neu setzen.",
        ) from exc
    if not isinstance(data, dict):
        raise AppError(
            1,
            f"kaputte {label}: {path} enthält kein JSON-Objekt",
            "`fussball config reset` ausführen und neu setzen.",
        )
    return data


def write_json(path: Path, data: dict[str, Any]) -> None:
    try:
        config_dir()
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        os.chmod(path, 0o600)
    except OSError as exc:
        raise AppError(
            1,
            f"Datei nicht schreibbar: {path} ({exc.__class__.__name__})",
            "Schreibrechte prüfen oder FUSSBALL_CONFIG_DIR auf ein beschreibbares Verzeichnis setzen.",
        ) from exc


def load_config() -> dict[str, Any]:
    data = read_json(config_path(), "Config")
    verein = data.get("verein")
    mannschaft = data.get("mannschaft")
    if verein is not None and not isinstance(verein, str):
        raise AppError(
            1,
            "kaputte Config: verein muss ein Text sein",
            "`fussball config reset` ausführen und neu setzen.",
        )
    if mannschaft is not None and not isinstance(mannschaft, str):
        raise AppError(
            1,
            "kaputte Config: mannschaft muss ein Text sein",
            "`fussball config reset` ausführen und neu setzen.",
        )
    return {"verein": verein, "mannschaft": mannschaft}


def save_config(verein: str | None, mannschaft: str | None) -> None:
    write_json(config_path(), {"verein": verein, "mannschaft": mannschaft})


def reset_config() -> None:
    path = config_path()
    try:
        path.unlink()
    except FileNotFoundError:
        return
    except OSError as exc:
        raise AppError(
            1,
            f"Config-Datei nicht löschbar: {path} ({exc.__class__.__name__})",
            "Schreibrechte für das Config-Verzeichnis prüfen.",
        ) from exc


def load_watches() -> list[dict[str, Any]]:
    data = read_json(watch_path(), "Watch-Datei")
    watches = data.get("watches", [])
    if not isinstance(watches, list):
        raise AppError(
            1,
            "kaputte Watch-Datei: watches muss eine Liste sein",
            "`fussball config reset` ausführen und Watch neu anlegen.",
        )
    result: list[dict[str, Any]] = []
    for item in watches:
        if not isinstance(item, dict) or not isinstance(item.get("verein"), str):
            raise AppError(
                1,
                "kaputte Watch-Datei: Eintrag ohne Verein",
                "`fussball config reset` ausführen und Watch neu anlegen.",
            )
        result.append(
            {
                "verein": item["verein"],
                "mannschaft": item.get("mannschaft"),
                "snapshot": item.get("snapshot"),
            }
        )
    return result


def save_watches(watches: list[dict[str, Any]]) -> None:
    write_json(watch_path(), {"watches": watches})
