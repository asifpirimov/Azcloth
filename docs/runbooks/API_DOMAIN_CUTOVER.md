# Runbook — `api.azcloth.store` and Google Search Console DNS

**Founder approval (2026-12-04): in principle.** Allowed DNS changes:
- the `api` CNAME;
- one Google Search Console TXT record (not needed after all: the existing record verified the property).

Exact values must come from the providers: never guess them, and make no unrelated DNS changes. The environment and deploy steps below each still need a Founder go-ahead when executed.

## Current state (verified 2026-12-04)
- `api.azcloth.store`: **live since 2026-12-04** (CNAME → `azcloth.onrender.com`, certificate issued; see the progress log). DNS is hosted at Namecheap (registrar-servers.com).
- Render service `Azcloth` (`srv-datuma093c1s73c36e2g`):
  - free plan; Founder decided to upgrade to a paid instance.
  - no health check path.
  - build command runs `migrate`.
  - start command: plain `gunicorn config.wsgi:application --bind 0.0.0.0:$PORT`.
- Render env var **names** present: `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS`, `SECURE_SSL_REDIRECT`, `AUTH_COOKIE_SECURE`, … (values not inspected).
- Render dashboard → Settings → **Custom Domains** section does not render (checked twice on 2026-12-04, at mobile and desktop widths; a request on the page returns 404). The exact `api` DNS value is therefore **not yet obtained**. Retry after the plan upgrade, or in another browser; if it still fails, ask Render support.
- Namecheap DNS for `azcloth.store` (read via the Namecheap connector, 2026-12-04): `A @ 76.76.21.21` (Vercel), `CNAME www → …vercel-dns-017.com`, Resend mail records (`send`, `rsend`, `resend._domainkey`), `TXT _dmarc`, and `TXT @ google-site-verification=…`. **No `api` record exists.**
- **Google Search Console: DONE (2026-12-04).** The Domain property `azcloth.store` was added in the Founder's Google account and **auto-verified** through the existing `TXT @ google-site-verification` record. **No new TXT record is needed.** Do not remove that record.
- Backend: `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS` are read from env lists (`config/settings.py:23,249,253`). The JWT cookie uses `SameSite=None` whenever `DEBUG=False` (`settings.py:267`).
- Frontend: every API call uses `import.meta.env.VITE_API_URL`, a **build-time** variable, so changing it needs a new Vercel build. `frontend/api/sitemap.js:3` falls back to `https://api.azcloth.store`, which doesn't resolve yet.

### Render DNS value: status 2026-12-04 (after Founder sign-in)
- The dashboard still does not render Settings → Custom Domains for `Azcloth`. The table of contents links `#custom-domains`, but the section never appears and a 404 is logged. This happens signed in, at both widths, after a reload. The domain could therefore **not be added in Render**, and the value could **not be confirmed in the dashboard**.
- **Render's documented value** for a subdomain on a web service is `CNAME api → <service>.onrender.com`, which for this service is `azcloth.onrender.com`. This comes from Render's docs, not from the dashboard. Treat it as **expected, pending confirmation**: Render shows the exact record after *Add Custom Domain*, and that record wins.
- Hobby workspaces allow 2 custom domains; this would be the first.
- Namecheap has no `AAAA` or `CAA` records for `azcloth.store`, so neither blocks Render's certificate issuance.
- Next: open the Render dashboard in a regular browser such as Chrome and add `api.azcloth.store` under Settings → Custom Domains. If the section is still missing, contact Render support (dashboard → Help) and quote service `srv-datuma093c1s73c36e2g`.

### Progress log
- 2026-12-04 14:40: in Chrome, the Founder added `api.azcloth.store` under Render → Custom Domains. Render showed **CNAME `api` → `azcloth.onrender.com`**, which matches Render's documentation. Status: Waiting for Verification.
- 2026-12-04: Founder approved. The orchestrator added `CNAME api → azcloth.onrender.com` (TTL 1800) at Namecheap through the connector. The zone was re-read afterwards: 8 records, the other 7 unchanged. The record was not visible on public DNS yet; propagation pending.
- 2026-12-04: The CNAME was visible on Google DNS (8.8.8.8) within about 1 minute.
- 2026-12-04 14:45: The Founder clicked Verify in Render. Result: **Verified**, then Certificate Pending.
- 2026-12-04: **Certificate issued.**
  - `CN=api.azcloth.store`, SAN `api.azcloth.store`.
  - Issuer: Google Trust Services WE1.
  - Valid 2026-12-04 → 2027-03-04; Render renews it automatically.
- 2026-12-04: Smoke test (read-only GETs). `https://api.azcloth.store/api/products/` and `/api/stores/` both return **200**, the same as `azcloth.onrender.com`.
  - So Django already accepts `api.azcloth.store`: the live `ALLOWED_HOSTS` covers it (value not inspected). **No `ALLOWED_HOSTS` change or redeploy is needed;** Part 2 is done as far as hosts go.
  - A request with an unknown `Host` header is rejected (403) at Render's edge.
  - `/api/health/` returns 404 on both hostnames because the live code (`e7b4edf`) has no such route. Use `/api/products/` for smoke tests until that changes.
- 2026-12-04: **Pre-deploy test of the frontend switch (no Vercel or Render change).**
  - Why not a Vercel preview: CORS allows only `https://www.azcloth.store`, `https://azcloth.store` and `http://localhost:5173`. A `*.vercel.app` preview gets no CORS header, so its API calls would all be blocked.
  - Instead: exported the live frontend commit `e7b4edf` (the one Vercel production serves) to a scratch folder and built it with `VITE_API_URL=https://api.azcloth.store`. The bundle has no `onrender.com` references.
  - Served it on `http://localhost:5173` and browsed read-only.
  - Home: categories loaded; the product list is empty, and the API has 0 public products, the same as on onrender.
  - `/stores` lists the store. `/store/king_men_baku` loads the store and its products.
  - Every request went to `api.azcloth.store`; no console errors.
  - Not tested: login (email/Google) and seller/admin pages, which need a real session. Check them right after the production switch. Auth uses Bearer tokens, which don't depend on the API hostname.
- 2026-12-04 ~10:50 UTC: **Part 4 done (Founder approved: "Yes, switch production").**
  - Vercel production+preview `VITE_API_URL` (sensitive) set to `https://api.azcloth.store`. The rollback value is recorded in the variable's comment.
  - Redeployed the live commit `e7b4edf` as a production build: `dpl_7Q8MjHbLLPTDuaWm8BmNMiyRu6yg`. Its bundle `index-CphYMGbF.js` is identical to the locally tested build.
  - Promoted it. `www.azcloth.store` and `azcloth.store` now serve it.
  - Live smoke test: `/stores` and `/store/king_men_baku` call only `api.azcloth.store`, with no console errors. `/sitemap.xml` returns 200 (8 URLs). `/login` returns 200.
  - **Still to check by the Founder:** sign in (email and Google), the seller dashboard, and the admin panel.
  - **Rollback:** promote `dpl_AmECnUhaqi9PZhNNiEJkgAUoHfxP` (previous bundle `index-DyT11RmM.js`, which calls onrender), then set `VITE_API_URL` back to `https://azcloth.onrender.com`.
- Observed: Vercel has no `VITE_GOOGLE_CLIENT_ID` variable, though the frontend reads it. Check whether Google sign-in works in production; if not, that predates this change.

## Part 1 — Obtain the exact values (no changes to live traffic)
1. **Render:** Settings → Custom Domains → *Add Custom Domain* → `api.azcloth.store`. Render then shows the exact DNS record to create (type and target). Write it down exactly. Adding the domain does not affect the existing `azcloth.onrender.com` URL.
2. **Google Search Console:** done; verified automatically (see above).
3. **Namecheap (read only):** Domain List → `azcloth.store` → Advanced DNS. Screenshot the existing records, so we know nothing else is touched and whether an `api` host already exists.

## Part 2 — Prepare the backend (Render env; Founder go-ahead)
| Variable | Change |
| :--- | :--- |
| `ALLOWED_HOSTS` | **Add** `api.azcloth.store`. Keep `azcloth.onrender.com` during the transition, as the rollback path. |
| `CORS_ALLOWED_ORIGINS` | No change needed. It lists the *frontend* origins; confirm it is exactly `https://www.azcloth.store,https://azcloth.store`. |
| `CSRF_TRUSTED_ORIGINS` | No change needed (same frontend origins); confirm the same values. |

Saving env vars on Render offers *Save, rebuild and deploy*. This redeploys GitHub `main` (`e7b4edf`, the commit that is live now) and the current build command runs `migrate`. Production has every migration in `e7b4edf` applied, so that is a no-op today. Still, first change the build command to `pip install -r requirements.txt && python manage.py collectstatic --noinput` (MVP_PLAN A4.3). Migrations stay a manual, separately approved step.

## Part 3 — DNS (Namecheap, approved in principle)
| Type | Host | Value | TTL |
| :--- | :--- | :--- | :--- |
| As Render shows (expected CNAME) | `api` | *exact target shown by Render* | Automatic |

Add only this one record and change or delete nothing else. Then:
- In Render, click *Verify* and wait for the certificate.

Check from any machine:
```powershell
Resolve-DnsName api.azcloth.store -Server 8.8.8.8
```
```powershell
Invoke-WebRequest https://api.azcloth.store/api/health/ -UseBasicParsing | Select-Object StatusCode
```

## Part 4 — Point the frontend at the new API (a production deploy; Founder go-ahead)
1. Vercel → Project `azcloth` → Settings → Environment Variables → **Production** `VITE_API_URL` = `https://api.azcloth.store`.
2. Build a deployment. Production auto-assign is OFF, so it appears as a candidate: test it on its preview URL, then **Promote**.
3. Smoke test: home, a store page, a product page, WhatsApp button, login (email and Google), seller dashboard, admin.

## Part 5 — Later (code change, separate review)
- Make the cookie `SameSite` env-driven (`Lax` once the API is same-site) and finish the token model (MVP_PLAN C20).
- Add `connect-src https://api.azcloth.store` to the CSP when C19 lands.

## Rollback
- Vercel: promote the previous deployment, or set `VITE_API_URL` back to `https://azcloth.onrender.com` and rebuild.
- Render: `azcloth.onrender.com` stays valid throughout.
- The DNS records can stay in place; they are harmless if unused.
