"""Open TikTok pages in Playwright using a session exported by the extension.

Usage:
    python open_tiktok.py session.json
    python open_tiktok.py session.json --url https://www.tiktok.com/@tiktok --headed
"""

from __future__ import annotations

import argparse
import asyncio
import logging
from pathlib import Path

from playwright.async_api import Page

from tt_session import Session, tiktok_page

logger = logging.getLogger("open_tiktok")

DEFAULT_URL = "https://www.tiktok.com/foryou"


async def is_logged_in(page: Page) -> bool:
    """Check whether the seeded session is still authenticated."""
    return await page.locator('[data-e2e="profile-icon"]').count() > 0


async def open_page(session: Session, url: str, *, headless: bool) -> None:
    """Open one TikTok URL and report the session state."""
    async with tiktok_page(session, headless=headless) as page:
        logger.info("opening %s", url)
        await page.goto(url, wait_until="domcontentloaded")
        await page.wait_for_timeout(3_000)

        logger.info("title: %s", await page.title())
        logger.info("logged in: %s", await is_logged_in(page))

        if not headless:
            # Keep the window up long enough to look at it.
            await page.wait_for_timeout(15_000)


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("session", type=Path, help="exported session.json")
    parser.add_argument("--url", default=DEFAULT_URL, help="TikTok URL to open")
    parser.add_argument(
        "--headed",
        action="store_true",
        help="show the browser window instead of running headless",
    )
    return parser.parse_args()


def main() -> None:
    """Entry point."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    args = parse_args()
    session = Session.from_file(args.session)
    asyncio.run(open_page(session, args.url, headless=not args.headed))


if __name__ == "__main__":
    main()
