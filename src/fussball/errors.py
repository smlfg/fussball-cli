"""Fehlervertrag für fussball-cli."""

from __future__ import annotations


class AppError(Exception):
    """Fehler mit Exit-Code und einem konkreten nächsten Schritt."""

    def __init__(self, code: int, message: str, next_step: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.next_step = next_step
