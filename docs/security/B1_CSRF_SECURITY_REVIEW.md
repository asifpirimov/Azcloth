# Security review: B1 cookie-auth CSRF fix (`fix/week1-backend` @ `0f3287e`)

**Date:** 2026-12-04. **Reviewer:** orchestrator, with security-engineer scope. Local code review and probes against scratch SQLite only.
**Question:** B1 made seven endpoints skip authentication (and with it the cookie-auth CSRF check). Is any unintended state-changing operation now exposed to cross-site requests?

## Verdict
**No identity-bound write is exposed.** CSRF abuses the victim's ambient credentials. These seven endpoints never read `request.user`, so a forged cross-site request carries no more authority than the attacker sending the request directly. Every endpoint that acts *as the user* still enforces CSRF for cookie-only requests:
- profile, reviews, reports;
- seller store and products;
- all admin actions.

Independent QA probe: 403, with the database unchanged. Re-checked here: a cross-site profile `PATCH` carrying the victim's cookie returns **403**.

**One confirmed, low-impact finding (F1, login CSRF / session swap).** B1 widens an exposure that already existed; it did not create it. See below. It is not a blocker, but a small hardening is proposed.

## Endpoint by endpoint
| Endpoint | State it changes | What a forged cross-site request can do | Assessment |
| :--- | :--- | :--- | :--- |
| `POST products/<slug>/track_view/` | `views_count += 1` | Inflate counters from visitors' browsers (IP-distributed) | Already possible for anonymous visitors before B1. Throttled to 1 per IP+product per 10 s. Analytics noise only. **Accepted.** |
| `POST products/<slug>/track_whatsapp/` | `whatsapp_clicks += 1` | Same as above | Same. **Accepted.** |
| `POST auth/register/` | Creates an unverified buyer and sends an OTP email | Register addresses using victims' IPs | The attacker can do this directly. Per-email 60 s cooldown and per-IP 20 per 10 min. **Accepted.** |
| `POST auth/resend-otp/` | Sends an OTP email | Trigger OTP mails to an unverified address | Same limits. Only unverified addresses get mail. **Accepted.** |
| `POST auth/store-register/` | Claims an invitation and creates a seller | Needs the secret, single-use invite token | Whoever has the token can do this directly. No ambient authority is involved. **Accepted.** |
| `POST auth/verify-email/` | Marks email verified, activates an `INVITED` store, **sets auth cookies** | Log the victim's browser in as the attacker | **F1.** |
| `POST auth/google/` | Creates or logs in a user, **sets auth cookies** | Log the victim's browser in as the attacker | **F1.** |

## F1: login CSRF / session swap (confirmed locally, low impact)
**Probe:** `scratchpad\a1-followup\probe_login_csrf.py`, run on scratch SQLite. Each request was a form-encoded POST with `Origin: https://evil.example`, sent from a browser that already held the victim's cookie, using the attacker's own OTP or Google token:
- `verify-email` → 200, and the `access_token` cookie now belongs to the **attacker**;
- `auth/google` (Google verification mocked) → 200, cookie now the attacker's;
- `auth/login` (simplejwt; this was already auth-free before B1) → 200, cookie now the attacker's.

**Why it works:**
- DRF's default parsers accept `application/x-www-form-urlencoded`, so a plain cross-site HTML form needs no CORS preflight.
- The auth cookies are `SameSite=None; Secure` in production, so the browser accepts them from a cross-site top-level POST.

**What B1 changed:**
- Before B1, `verify-email` and `auth/google` were already open to this for visitors *without* a cookie, and `auth/login` was open for everyone.
- B1 extends `verify-email` and `auth/google` to visitors who *are* logged in: before, they got a 403; now their cookie is replaced.

**Real-world impact today is low.** The SPA keeps its identity in `localStorage` (`azcloth_user` and an `azcloth_token` Bearer token, `AuthContext.tsx`), and every identity-bound call sends `Authorization: Bearer`, which takes precedence over the cookie. A swapped cookie therefore affects only requests that send no Bearer header: the anonymous counters and public GETs. The UI still shows the victim's own account, and nothing is written as the victim.

**Status (2026-12-04): FIXED locally** on `fix/week1-backend` @ `98069c2`. `auth/login`, `auth/google` and `auth/verify-email` now use `parser_classes = [JSONParser]`.
- 7 new tests (`api/tests/test_login_csrf_hardening.py`): written first and seen to fail (4 failures before the fix).
- Full suite: 166 OK.
- The same probe now returns **415 with no cookie** on all three endpoints.
- Register, resend-otp and store-register were left unchanged: they set no cookies.

**Original proposal (kept for reference):**
- Restrict `verify-email`, `auth/google`, `auth/login` (and optionally register, resend-otp and store-register) to `parser_classes = [JSONParser]`. A cross-site form then gets 415, and a cross-site `fetch` with `Content-Type: application/json` needs a CORS preflight, which the allow-list rejects.
- The SPA already sends JSON to all of these. The two counters send no body and are unaffected.
- Optionally also reject a present `Origin` header that is not in `CSRF_TRUSTED_ORIGINS` on the cookie-setting endpoints.

## Other observations (existing before B1, out of B1 scope)
- `_get_client_ip` trusts the **leftmost** `X-Forwarded-For` value, which the client can spoof. The per-IP limits (OTP 20 per 10 min, counter throttle) can therefore be bypassed by sending varied headers. The per-email cooldown still holds. Fix: take the address Render appends (rightmost hop).
- Rate-limit state lives in per-process `LocMemCache`. With more than one worker or instance the limits multiply. Acceptable at current traffic.
- `request.user` is always anonymous on the seven endpoints. Any future user-aware logic there will silently see an anonymous user. Each view has a code comment saying so.
