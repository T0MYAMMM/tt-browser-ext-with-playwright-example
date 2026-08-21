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
from playwright.async_api import TimeoutError as PlaywrightTimeoutError

from tt_session import Session, tiktok_page

logger = logging.getLogger("open_tiktok")

DEFAULT_URL = "https://www.tiktok.com/foryou"

# Nav avatar, rendered only once the SPA hydrates with an authenticated session.
LOGGED_IN_SELECTOR = '[data-e2e="profile-icon"]'


async def is_logged_in(page: Page, *, timeout_ms: int = 20_000) -> bool:
    """Wait for evidence the seeded session is authenticated.

    TikTok renders the nav client-side, so this has to wait rather than
    sample the DOM — a plain count races the hydration and reads 0.
    The avatar is a 0x0 wrapper, so wait for "attached", not "visible".
    """
    try:
        await page.wait_for_selector(
            LOGGED_IN_SELECTOR, state="attached", timeout=timeout_ms
        )
        return True
    except PlaywrightTimeoutError:
        return False


async def page_title(page: Page, *, timeout_ms: int = 10_000) -> str:
    """Read the title once the SPA has set it, or "" if it never does."""
    try:
        await page.wait_for_function(
            "() => document.title.length > 0", timeout=timeout_ms
        )
    except PlaywrightTimeoutError:
        pass
    return await page.title()


async def open_page(session: Session, url: str, *, headless: bool) -> None:
    """Open one TikTok URL and report the session state."""
    async with tiktok_page(session, headless=headless) as page:
        logger.info("opening %s", url)
        await page.goto(url, wait_until="domcontentloaded")

        # Waits for hydration, so read it before anything else.
        logged_in = await is_logged_in(page)
        logger.info("title: %s", await page_title(page))
        logger.info("logged in: %s", logged_in)
        if not logged_in:
            logger.warning("session looks expired — re-export from the extension")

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
    try:
        session = Session.from_file(args.session)
    except (OSError, ValueError) as exc:
        raise SystemExit(f"cannot load session: {exc}") from exc
    asyncio.run(open_page(session, args.url, headless=not args.headed))


if __name__ == "__main__":
    main()
