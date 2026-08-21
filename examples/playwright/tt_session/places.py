"""Harvest place (POI) records from TikTok search results.

TikTok has no public places directory. Places ride along on video items:
each result from the search API may carry a ``poi`` object describing the
venue the video was tagged at. This module drives a search and collects
those, deduplicated by place id.
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import asdict, dataclass
from typing import Any
from urllib.parse import quote

from playwright.async_api import Page, Response

logger = logging.getLogger(__name__)

SEARCH_API = "/api/search/general/full"
SEARCH_URL = "https://www.tiktok.com/search?q={query}"

# The search feed is lazy; each scroll triggers another paginated API call.
_SETTLE_MS = 3_000

# Results live in an inner scroll container — the window itself never scrolls,
# so window/wheel scrolling silently paginates nothing.
_SCROLL_JS = """() => {
    const el = document.querySelector('#grid-main')
        ?? [...document.querySelectorAll('*')]
            .filter(e => e.scrollHeight > e.clientHeight + 50 && e.clientHeight > 200)
            .sort((a, b) => b.scrollHeight - a.scrollHeight)[0];
    if (el) el.scrollTop = el.scrollHeight;
    return !!el;
}"""


@dataclass(frozen=True)
class Place:
    """A venue tagged on a TikTok video."""

    id: str
    name: str
    address: str
    city: str
    province: str
    country: str
    category: str
    subcategory: str
    query: str
    video_id: str
    author: str

    @classmethod
    def from_item(cls, item: dict[str, Any], query: str) -> Place | None:
        """Build a place from a search item, or None if it has no POI."""
        poi = item.get("poi")
        if not poi or not poi.get("id"):
            return None
        return cls(
            id=str(poi["id"]),
            name=poi.get("name", ""),
            address=poi.get("address", ""),
            city=poi.get("city") or poi.get("fatherPoiName", ""),
            province=poi.get("province", ""),
            country=poi.get("country", ""),
            category=poi.get("ttTypeNameSuper") or poi.get("category", ""),
            subcategory=poi.get("ttTypeNameTiny", ""),
            query=query,
            video_id=str(item.get("id", "")),
            author=(item.get("author") or {}).get("uniqueId", ""),
        )

    def as_dict(self) -> dict[str, str]:
        """Serialise for JSON output."""
        return asdict(self)


class _SearchCollector:
    """Buffers search API payloads as the page emits them."""

    def __init__(self, page: Page) -> None:
        self._payloads: list[dict[str, Any]] = []
        self._reads: list[asyncio.Task[None]] = []
        page.on("response", self._on_response)

    def _on_response(self, response: Response) -> None:
        if SEARCH_API in response.url:
            self._reads.append(asyncio.create_task(self._read(response)))

    async def _read(self, response: Response) -> None:
        try:
            self._payloads.append(await response.json())
        except Exception as exc:  # body already discarded, or not JSON
            logger.debug("skipped response %s: %s", response.url, exc)

    async def drain(self) -> list[dict[str, Any]]:
        """Await in-flight reads and return everything buffered so far."""
        if self._reads:
            await asyncio.gather(*self._reads)
            self._reads.clear()
        payloads, self._payloads = self._payloads, []
        return payloads


def _items(payloads: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Flatten search payloads into their video item structs."""
    return [
        entry["item"]
        for payload in payloads
        for entry in payload.get("data") or []
        if isinstance(entry.get("item"), dict)
    ]


async def discover_places(
    page: Page,
    query: str,
    *,
    limit: int = 50,
    max_scrolls: int = 10,
) -> list[Place]:
    """Search TikTok for ``query`` and collect the places found.

    Args:
        page: A logged-in TikTok page.
        query: Search terms, e.g. ``"kuliner jakarta"``.
        limit: Stop once this many distinct places are collected.
        max_scrolls: Cap on scroll-triggered pagination rounds.

    Returns:
        Distinct places, in discovery order.
    """
    collector = _SearchCollector(page)
    logger.info("searching %r", query)
    await page.goto(
        SEARCH_URL.format(query=quote(query)), wait_until="domcontentloaded"
    )
    await page.wait_for_timeout(_SETTLE_MS)

    found: dict[str, Place] = {}
    stagnant = 0
    for round_no in range(max_scrolls + 1):
        before = len(found)
        for item in _items(await collector.drain()):
            place = Place.from_item(item, query)
            if place and place.id not in found:
                found[place.id] = place

        new = len(found) - before
        logger.info("  round %d: +%d (%d total)", round_no, new, len(found))
        if len(found) >= limit:
            break

        stagnant = stagnant + 1 if new == 0 and round_no else 0
        if stagnant >= 2:
            logger.info("  no further results")
            break

        if not await page.evaluate(_SCROLL_JS):
            logger.warning("  no scroll container — cannot paginate")
            break
        await page.wait_for_timeout(_SETTLE_MS)

    return list(found.values())[:limit]
