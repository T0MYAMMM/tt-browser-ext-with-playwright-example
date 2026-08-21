// Reads TikTok cookies out of the browser cookie store.

const DOMAIN = ".tiktok.com";

// Cookies surfaced in the popup as a session health check.
export const TRACKED = ["sessionid", "tt_webid", "tt_webid_v2", "msToken"];

/** Read all .tiktok.com cookies as a { name: value } map. */
export async function readCookies() {
  const all = await chrome.cookies.getAll({ domain: DOMAIN });
  return Object.fromEntries(all.map((c) => [c.name, c.value]));
}

/** The session cookie, under either of the names TikTok uses. */
export function sessionId(cookies) {
  return cookies.sessionid || cookies.sessionid_ss || "";
}

/** Serialise a cookie map into a `k=v; k2=v2` request header. */
export function toHeader(cookies) {
  return Object.entries(cookies)
    .map(([k, v]) => `${k}=${v}`)
    .join("; ");
}
