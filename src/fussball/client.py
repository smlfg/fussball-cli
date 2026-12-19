"""HTTP-Client für FUSSBALL.DE (nur lesende GET-Aufrufe)."""

from __future__ import annotations

import json
import os
from typing import Final

import requests

from .errors import AppError

DEFAULT_BASE_URL: Final = "https://www.fussball.de"
USER_AGENT: Final = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/122.0 Safari/537.36 fussball-cli/0.1"
)
TIMEOUT: Final = 15

NEXT_STEP_NOT_FOUND: Final = (
    "Vereins- oder Mannschaftsnamen prüfen oder `fussball suche <NAME>` verwenden."
)
NEXT_STEP_NETWORK: Final = (
    "Internetverbindung prüfen und den Befehl erneut ausführen."
)


def base_url() -> str:
    value = os.environ.get("FUSSBALL_BASE_URL", DEFAULT_BASE_URL).strip()
    if not value.startswith(("http://", "https://")):
        raise AppError(
            2,
            "FUSSBALL_BASE_URL muss mit http:// oder https:// beginnen.",
            "Zum Beispiel FUSSBALL_BASE_URL=https://www.fussball.de setzen.",
        )
    return value.rstrip("/")


class Client:
    def __init__(self, url: str | None = None) -> None:
        self.base_url = (url or base_url()).rstrip("/")
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": USER_AGENT,
                "Accept-Language": "de-DE,de;q=0.9,en;q=0.5",
            }
        )

    def get(self, path: str, expect: str = "html") -> bytes:
        url = path if path.startswith(("http://", "https://")) else self.base_url + path
        try:
            response = self.session.get(
                url,
                timeout=TIMEOUT,
                allow_redirects=False,
            )
        except requests.RequestException as exc:
            raise AppError(
                3,
                f"Netzwerkfehler beim Abruf von {url}: {exc.__class__.__name__}",
                NEXT_STEP_NETWORK,
            ) from exc

        status = response.status_code
        if status in (404, 410):
            raise AppError(
                1,
                f"nicht gefunden: {path} (HTTP {status})",
                NEXT_STEP_NOT_FOUND,
            )
        if 300 <= status < 400:
            raise AppError(
                1,
                f"nicht gefunden: unerwartete Weiterleitung (HTTP {status})",
                NEXT_STEP_NOT_FOUND,
            )
        if status == 429 or status >= 500:
            raise AppError(
                3,
                f"Quelle nicht erreichbar (HTTP {status})",
                NEXT_STEP_NETWORK,
            )
        if status != 200:
            raise AppError(
                1,
                f"nicht gefunden: HTTP {status}",
                NEXT_STEP_NOT_FOUND,
            )

        content_type = response.headers.get("Content-Type", "").lower()
        if not self._content_type_ok(expect, content_type, response.content):
            raise AppError(
                1,
                "nicht gefunden: unerwarteter Inhaltstyp "
                f"{content_type or 'unbekannt'} statt {self._expected_label(expect)}",
                NEXT_STEP_NOT_FOUND,
            )
        return response.content

    @staticmethod
    def _expected_label(expect: str) -> str:
        return {"html": "HTML", "json": "JSON", "font": "TTF"}.get(expect, expect)

    @staticmethod
    def _content_type_ok(expect: str, content_type: str, body: bytes = b"") -> bool:
        if expect == "html":
            return "text/html" in content_type or "application/xhtml" in content_type
        if expect == "json":
            if "application/json" in content_type or content_type.endswith("+json"):
                return True
            return _looks_like_json(body)
        if expect == "font":
            if not content_type:
                return True
            return (
                "font" in content_type
                or "ttf" in content_type
                or "octet-stream" in content_type
            )
        return True


def _looks_like_json(body: bytes) -> bool:
    try:
        json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return False
    return True
