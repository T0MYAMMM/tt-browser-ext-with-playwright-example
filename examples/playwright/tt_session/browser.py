"""Playwright context factory seeded with an exported session."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator

from playwright.async_api import Page, async_playwright

from tt_session.loader import Session

logger = logging.getLogger(__name__)

DEFAULT_VIEWPORT = {"width": 1536, "height": 864}


@asynccontextmanager
async def tiktok_page(
    session: Session,
    *,
    headless: bool = True,
    locale: str = "en-US",
) -> AsyncIterator[Page]:
    """Yield a logged-in TikTok page, closing the browser on exit.

    Args:
        session: The session whose cookies seed the browser context.
        headless: Run Chromium without a visible window.
        locale: Browser locale to present.
    """
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(headless=headless)
        context = await browser.new_context(
            user_agent=session.user_agent,
            locale=locale,
            viewport=DEFAULT_VIEWPORT,
        )
        await context.add_cookies(session.cookie_jar())
        logger.debug("seeded context with %d cookies", len(session.cookie_jar()))
        try:
            yield await context.new_page()
        finally:
            await browser.close()
