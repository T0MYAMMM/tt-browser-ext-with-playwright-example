// Builds the exported session document.

import { sessionId, toHeader, TRACKED } from "./cookies.js";

/** Per-cookie presence flags for the popup badges. */
export function status(cookies) {
  return Object.fromEntries(
    TRACKED.map((name) => [
      name,
      name === "sessionid" ? !!sessionId(cookies) : !!cookies[name],
    ])
  );
}

/** A session is exportable once a session cookie exists. */
export function isExportable(cookies) {
  return !!sessionId(cookies);
}

/** Assemble the session.json payload consumed by the scrapers. */
export function build(cookies) {
  return {
    cookie: toHeader(cookies),
    user_agent: navigator.userAgent,
    referer: "https://www.tiktok.com/",
    exported_at: new Date().toISOString(),
  };
}

/** Filename tagged with the session suffix, so exports don't collide. */
export function filename(cookies) {
  return `session_tt_${sessionId(cookies).slice(-6)}.json`;
}
