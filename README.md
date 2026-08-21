# TikTok Session Extractor

A Chrome (MV3) extension that exports your logged-in TikTok browser session as
a `session.json` file, plus a Playwright example that replays it.

```
extension/            Chrome extension (JSON export only)
  lib/cookies.js      cookie store reads
  lib/session.js      session document assembly
  lib/download.js     JSON file download
examples/playwright/  replaying a session with Playwright
  tt_session/         reusable loader + browser context
  open_tiktok.py      CLI example
```

## Install the extension

1. Open `chrome://extensions` and enable **Developer mode**.
2. **Load unpacked** → select the `extension/` directory.
3. Log in to TikTok in the same browser profile, then open the popup.

The popup shows which session cookies are present. Once `sessionid` is found,
**Export session.json** downloads the file.

## Exported format

```json
{
    "cookie": "sessionid=...; tt_webid=...; msToken=...",
    "user_agent": "Mozilla/5.0 ...",
    "referer": "https://www.tiktok.com/",
    "exported_at": "2026-08-21T10:00:00.000Z"
}
```

`cookie` is a ready-to-send cookie header. `user_agent` must be replayed with
the cookies — TikTok invalidates sessions used from a mismatched client.

## Playwright example

```bash
cd examples/playwright
pip install -r requirements.txt
playwright install chromium

python open_tiktok.py ~/Downloads/session_tt_abc123.json
python open_tiktok.py ~/Downloads/session_tt_abc123.json \
    --url https://www.tiktok.com/@tiktok --headed
```

Using it as a library:

```python
from pathlib import Path
from tt_session import Session, tiktok_page

session = Session.from_file(Path("session.json"))

async with tiktok_page(session, headless=False) as page:
    await page.goto("https://www.tiktok.com/foryou", wait_until="domcontentloaded")
    # TikTok renders the nav client-side; wait for it before reading the DOM.
    await page.wait_for_selector('[data-e2e="profile-icon"]', state="attached")
    print(await page.title())
```

The logged-in nav avatar is a 0x0 wrapper element, so wait for `state="attached"` —
the default `"visible"` never matches it.

## Security

`session.json` grants full access to the TikTok account it came from. It is
gitignored here — keep it out of version control, logs, and shared storage,
and re-export whenever the session expires.
