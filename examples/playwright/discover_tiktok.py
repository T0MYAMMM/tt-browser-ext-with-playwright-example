"""Discover TikTok places (POIs) by searching, and write them to JSON.

Usage:
    python discover_tiktok.py session.json "kuliner jakarta"
    python discover_tiktok.py session.json "cafe bandung" "resto bali" \
        --limit 40 --out places.json
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
from pathlib import Path

from tt_session import Session, is_logged_in, tiktok_page
from tt_session.places import Place, discover_places

logger = logging.getLogger("discover_tiktok")


async def discover(
    session: Session,
    queries: list[str],
    *,
    limit: int,
    headless: bool,
) -> list[Place]:
    """Run every query in one browser session and merge the results."""
    found: dict[str, Place] = {}
    async with tiktok_page(session, headless=headless) as page:
        await page.goto("https://www.tiktok.com/foryou", wait_until="domcontentloaded")
        if not await is_logged_in(page):
            raise SystemExit("session looks expired — re-export from the extension")

        for query in queries:
            for place in await discover_places(page, query, limit=limit):
                found.setdefault(place.id, place)
    return list(found.values())


def write_results(places: list[Place], out: Path) -> None:
    """Write places to a JSON file."""
    out.write_text(
        json.dumps([p.as_dict() for p in places], indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    logger.info("wrote %d places to %s", len(places), out)


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("session", type=Path, help="exported session.json")
    parser.add_argument("queries", nargs="+", help="search terms to discover from")
    parser.add_argument(
        "--limit", type=int, default=50, help="max places per query (default 50)"
    )
    parser.add_argument(
        "--out", type=Path, default=Path("places.json"), help="output JSON file"
    )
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

    # Handle session
    try:
        session = Session.from_file(args.session)
    except (OSError, ValueError) as exc:
        raise SystemExit(f"cannot load session: {exc}") from exc

    # Execute the discovery
    places = asyncio.run(
        discover(session, args.queries, limit=args.limit, headless=not args.headed)
    )
    if not places:
        raise SystemExit("no places found — try a more location-specific query")
    write_results(places, args.out)


if __name__ == "__main__":
    main()
