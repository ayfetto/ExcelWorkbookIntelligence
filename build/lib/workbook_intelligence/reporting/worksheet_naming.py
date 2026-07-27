"""
worksheet_naming.py
----------------------------------------
Centralized worksheet naming helper for Excel exports.
"""

from __future__ import annotations

import re
from typing import Set

_MAX_WORKSHEET_NAME_LENGTH = 31
_INVALID_WORKSHEET_CHARS = re.compile(r"[:\\/?*\[\]]")


class WorksheetNameAllocator:
    """
    Generate valid, deterministic, and unique worksheet names.

    Rules enforced:
    - invalid Excel characters are replaced with "_"
    - names are limited to 31 characters
    - empty names fall back to "Sheet"
    - uniqueness is enforced case-insensitively (Excel behavior)
    - collisions after truncation are resolved with numeric suffixes
    """

    def __init__(self) -> None:
        self._used_names_ci: Set[str] = set()

    def next_name(self, desired_name: str) -> str:
        """Return a valid and unique worksheet name for ``desired_name``."""
        base_name = self._sanitize(desired_name)
        candidate = self._truncate(base_name)

        if not self._is_used(candidate):
            self._reserve(candidate)
            return candidate

        suffix_index = 2
        while True:
            suffix = f"_{suffix_index}"
            candidate = self._with_suffix(base_name, suffix)
            if not self._is_used(candidate):
                self._reserve(candidate)
                return candidate
            suffix_index += 1

    @staticmethod
    def _sanitize(name: str) -> str:
        text = str(name or "").strip()
        text = _INVALID_WORKSHEET_CHARS.sub("_", text)
        text = text.strip("'")
        return text or "Sheet"

    @staticmethod
    def _truncate(name: str) -> str:
        return name[:_MAX_WORKSHEET_NAME_LENGTH]

    @staticmethod
    def _with_suffix(base_name: str, suffix: str) -> str:
        max_base_length = _MAX_WORKSHEET_NAME_LENGTH - len(suffix)
        if max_base_length > 0:
            return f"{base_name[:max_base_length]}{suffix}"
        return suffix[-_MAX_WORKSHEET_NAME_LENGTH:]

    def _is_used(self, name: str) -> bool:
        return name.casefold() in self._used_names_ci

    def _reserve(self, name: str) -> None:
        self._used_names_ci.add(name.casefold())
