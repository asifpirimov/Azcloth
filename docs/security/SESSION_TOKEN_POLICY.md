# Session token policy for this release: security implications

**Decision:** Founder A-1, B2 (2026-12-04). Keep the session length production already uses. Implemented in `fix/week1-backend` @ `51fae97` (`config/settings.py` `SIMPLE_JWT`); QA verified it.

| Setting | Value |
| :--- | :--- |
| `ACCESS_TOKEN_LIFETIME` | **7 days** |
| `REFRESH_TOKEN_LIFETIME` | **14 days** |
| `ROTATE_REFRESH_TOKENS` | **False** (no rotation) |
| `BLACKLIST_AFTER_ROTATION` / `token_blacklist` app | not set / not installed |
| Cookies | `access_token`, `refresh_token`; `HttpOnly`, `Secure`, `SameSite=None` in production |
| SPA storage | access token also kept in `localStorage` (`azcloth_token`) and sent as `Authorization: Bearer` |

**Why it was kept:** the SPA has no token-refresh logic. A shorter access token would log every user out after 12 hours with no recovery path. Shortening it first needs frontend refresh handling (MVP A2.1).

## Implications
1. **Stolen token window = 7 days.** Whoever gets an access token can use it for up to 7 days. It is a stateless JWT, so the server cannot see or stop that use.
2. **No server-side revocation.**
   - Logout only deletes the cookies; the token in `localStorage` is removed by the SPA.
   - A copied token stays valid until it expires.
   - A password reset does not invalidate existing tokens.
   - Deactivating a user (`is_active=False`) does block them, because simplejwt's user lookup rejects inactive users. This is the only kill switch today.
   - Rotating `SECRET_KEY` logs **everyone** out.
3. **`localStorage` exposure.** Any XSS on `www.azcloth.store` (including a compromised third-party script) can read `azcloth_token` and use it for 7 days. The `HttpOnly` cookie does not help here. This is the largest practical risk. Mitigations: CSP (MVP C19), keeping third-party scripts to a minimum, and React's default escaping.
4. **Non-rotating refresh token (14 days).** Refresh reuse cannot be detected, and a leaked refresh token mints new 7-day access tokens until day 14. The SPA never calls refresh today, so its practical exposure is the `refresh_token` cookie, which is `HttpOnly` and not readable by scripts.
5. **Role changes lag.** A seller suspended or demoted keeps a valid token. Mitigations already in place:
   - permission checks read the database (store status `SUSPENDED` → 403 on writes);
   - the user's role is loaded from the database per request.
   Only claims embedded in the token would be stale.
6. **Cookie expiry quirk (existing, unchanged).** `set_auth_cookies` passes the lifetime as `expires=` instead of `max_age=`, so browsers likely treat these as session cookies. This shortens cookie lifetime in practice; the `localStorage` token is unaffected. Switching to `max_age` would make cookies persist for 7 to 14 days, which is an auth-policy change that needs Founder approval.
7. **Login CSRF.** See [B1_CSRF_SECURITY_REVIEW.md](B1_CSRF_SECURITY_REVIEW.md) F1. A long session lifetime makes a swapped session last longer.

## Operating guidance until this is changed
- **Compromised account:** set the user `is_active=False` (admin or `/django-admin/`), then reset the password, then reactivate.
- **Suspected mass compromise:** rotate `SECRET_KEY` on Render (Founder-gated). Everyone is logged out.
- Never log tokens. The Sentry setup, when approved, must scrub `Authorization` and cookies.

## Planned path (needs approval; not in this release)
1. MVP A2.1: SPA refresh handling, then a 15 to 60 minute access token.
2. Turn on `ROTATE_REFRESH_TOKENS` + `BLACKLIST_AFTER_ROTATION` with the `token_blacklist` app (adds a migration).
3. Move the access token out of `localStorage` (cookie-only or in memory) and add a CSP.
4. Revoke all tokens on password reset (blacklist the outstanding refresh tokens).
