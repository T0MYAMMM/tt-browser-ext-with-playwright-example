"""Reading and validating a session.json exported by the extension."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

COOKIE_DOMAIN = ".tiktok.com"


class InvalidSessionError(ValueError):
    """Raised when a session file is missing required fields."""


@dataclass(frozen=True)
class Session:
    """A TikTok browser session exported by the extension.

    Attributes:
        cookie: Full cookie header, ``k=v; k2=v2``.
        user_agent: The User-Agent the cookies were issued to.
        referer: Referer to present alongside the session.
    """

    cookie: str
    user_agent: str
    referer: str = "https://www.tiktok.com/"

    @classmethod
    def from_file(cls, path: Path) -> Session:
        """Load a session from an exported JSON file.

        Args:
            path: Path to the exported ``session.json``.

        Raises:
            InvalidSessionError: If ``cookie`` or ``user_agent`` is missing.
        """
        data = json.loads(path.read_text(encoding="utf-8"))
        missing = [k for k in ("cookie", "user_agent") if not data.get(k)]
        if missing:
            raise InvalidSessionError(f"{path}: missing {', '.join(missing)}")
        return cls(
            cookie=data["cookie"],
            user_agent=data["user_agent"],
            referer=data.get("referer", cls.referer),
        )

    def cookie_jar(self) -> list[dict[str, str]]:
        """Parse the cookie header into Playwright ``add_cookies`` records."""
        jar: list[dict[str, str]] = []
        for part in self.cookie.split(";"):
            name, sep, value = part.strip().partition("=")
            if sep and name:
                jar.append(
                    {
                        "name": name,
                        "value": value,
                        "domain": COOKIE_DOMAIN,
                        "path": "/",
                    }
                )
        return jar
