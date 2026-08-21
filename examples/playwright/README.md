# Playwright example

Replays an exported `session.json` in a real Chromium instance.

```bash
pip install -r requirements.txt
playwright install chromium
python open_tiktok.py /path/to/session.json --headed
```

- `tt_session/loader.py` — parses and validates `session.json`, converts the
  cookie header into Playwright cookie records.
- `tt_session/browser.py` — `tiktok_page()`, an async context manager yielding
  a cookie-seeded page.
- `tt_session/places.py` — `discover_places()`, which drives a search and
  collects the `poi` records attached to video results.
- `open_tiktok.py` — CLI wrapper: opens a URL and reports whether the session
  is still logged in.
- `discover_tiktok.py` — CLI: searches one or more queries and writes the
  deduplicated places to JSON.

```bash
python discover_tiktok.py /path/to/session.json "kuliner jakarta" --limit 60
```
