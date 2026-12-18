"""Dekodierung der Font-Obfuskierung von fussball.de."""

from __future__ import annotations

from io import BytesIO

from bs4 import BeautifulSoup
from fontTools.ttLib import TTFont

from .client import Client
from .errors import AppError

GLYPH_CHARS = {
    "zero": "0",
    "one": "1",
    "two": "2",
    "three": "3",
    "four": "4",
    "five": "5",
    "six": "6",
    "seven": "7",
    "eight": "8",
    "nine": "9",
    "hyphen": "-",
    "colon": ":",
    "period": ".",
    "slash": "/",
}
TTF_MAGIC = (b"\x00\x01\x00\x00", b"OTTO", b"true", b"typ1")


class FontDecoder:
    """Lädt jede Font-ID genau einmal und dekodiert PUA-Zeichen."""

    def __init__(self, client: Client) -> None:
        self.client = client
        self._cache: dict[str, dict[int, str]] = {}

    def _cmap(self, fid: str) -> dict[int, str]:
        if fid in self._cache:
            return self._cache[fid]
        data = self.client.get(
            f"/export.fontface/-/format/ttf/id/{fid}/type/font", expect="font"
        )
        if not data.startswith(TTF_MAGIC):
            raise AppError(
                1,
                "nicht gefunden: Antwort ist keine gültige TTF-Schrift",
                "Erneut versuchen; die Quelle hat eventuell ihr Format geändert.",
            )
        try:
            font = TTFont(BytesIO(data))
            cmap = dict(font.getBestCmap() or {})
        except Exception as exc:  # noqa: BLE001 - defekte Schrift sauber melden
            raise AppError(
                1,
                f"nicht gefunden: Schrift konnte nicht gelesen werden ({exc.__class__.__name__})",
                "Erneut versuchen; die Quelle hat eventuell ihr Format geändert.",
            ) from exc
        self._cache[fid] = cmap
        return cmap

    def decode(self, fid: str, text: str) -> str:
        cmap = self._cmap(fid)
        out: list[str] = []
        for char in text:
            codepoint = ord(char)
            glyph = cmap.get(codepoint)
            if glyph:
                name = str(glyph).split(".")[0]
                out.append(GLYPH_CHARS.get(name, ""))
            elif 0xE650 <= codepoint <= 0xE6FF:
                out.append("")
            else:
                out.append(char)
        return "".join(out)

    def decode_soup(self, soup: BeautifulSoup) -> BeautifulSoup:
        for span in soup.select("span[data-obfuscation]"):
            fid = span.get("data-obfuscation")
            if not fid:
                continue
            decoded = self.decode(str(fid), span.get_text())
            span.clear()
            span.append(decoded)
        return soup
