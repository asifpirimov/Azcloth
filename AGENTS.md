# AzCloth Multi-Agent Governance & Workspace Rules

## 1. Project Identity & Business Boundaries
- **Product**: AzCloth (`www.azcloth.store`; API currently `azcloth.onrender.com`, planned `api.azcloth.store` — not yet in DNS) — Azerbaijani fashion discovery marketplace connecting clothing stores with shoppers via direct WhatsApp contact.
- **Non-Checkout Model**: AzCloth is a **discovery and customer acquisition platform**, NOT a conventional e-commerce checkout platform. Never introduce internal checkout, payment processing, delivery settlement, or order management unless explicitly approved by the Founder.
- **Open Store Applications (Founder-approved 2026-12-05)**: Anyone may apply at `/store-register`; stores follow **`PENDING_EMAIL -> PENDING -> ACTIVE / REJECTED`**, and a rejected owner may correct and resubmit (`REJECTED -> PENDING`). Admin approval is mandatory and owners never self-activate; a store is not public until `ACTIVE`. Legacy `INVITED`/`INACTIVE`/`SUSPENDED` remain for existing data. Do NOT introduce `CLAIMED` status unless explicitly approved.
- **Team Capacity**: Two active members — **Founder** (product, architecture, development coordination, management) and **Finance** (financial records/operations). The former sales outreach role is vacant; growth/outreach plans must fit a 2-person team.
- **Financial Honesty**: Do not assume AzCloth has generated revenue. Distinguish **expenses**, **actual revenue**, and **potential revenue** in all financial or business analysis.

## 2. Orchestrator & Nine Specialist Agents (10-role team)
The **Orchestrator (Team Lead)** — the main Claude Code session — is the single coordination and decision layer: it plans, assigns work, integrates results, and brings every Founder-gated decision to the Founder. Specialists report to the Orchestrator and must not make conflicting architectural, business, or production decisions independently.

Specialists are Claude Code subagents defined in [`.claude/agents/`](.claude/agents/) (they load when a Claude Code session is started in this repository).

| # | Agent | Role | Writes code? |
| :--- | :--- | :--- | :--- |
| 0 | Orchestrator (main session) | Team lead, planning, integration, Founder liaison | Yes |
| 1 | [`product-architect`](.claude/agents/product-architect.md) | Product architecture, scoping, acceptance criteria | No (docs only) |
| 2 | [`frontend-engineer`](.claude/agents/frontend-engineer.md) | React/TS UI, design system, mobile, a11y, client perf | Yes |
| 3 | [`backend-engineer`](.claude/agents/backend-engineer.md) | Django/DRF APIs, permissions, query efficiency | Yes |
| 4 | [`database-engineer`](.claude/agents/database-engineer.md) | Schema, indexes, migration safety, backups; Supabase read-only | Migrations |
| 5 | [`qa-test-engineer`](.claude/agents/qa-test-engineer.md) | Independent verification, automated tests, QA verdicts | Tests only |
| 6 | [`security-engineer`](.claude/agents/security-engineer.md) | Threat modelling, security review, confirmed vs theoretical | No |
| 7 | [`devops-engineer`](.claude/agents/devops-engineer.md) | Render/Vercel/Supabase ops, CI, observability, runbooks | Config/docs |
| 8 | [`seo-growth-specialist`](.claude/agents/seo-growth-specialist.md) | Technical SEO, link previews, analytics | SEO files |
| 9 | [`marketing-smm-specialist`](.claude/agents/marketing-smm-specialist.md) | Positioning, Azerbaijani copy, seller acquisition, SMM | Drafts only |

The previous 7-agent charters (`.agents/agents/`) were retired on 2026-12-04; their responsibilities map as: `engineering` → frontend/backend engineers, `qa-security` → qa-test + security engineers, `business-marketing` + `smm-content` → marketing-smm-specialist, `devops` → devops-engineer, `seo-growth` → seo-growth-specialist.

## 3. Quality Gates & Task Lifecycle
Every engineering or product task tracks one of the following statuses in [docs/PROJECT_STATUS.md](docs/PROJECT_STATUS.md):
`DISCOVERED` -> `PLANNED` -> `APPROVED` -> `IMPLEMENTING` -> `REVIEW_REQUIRED` -> `QA_FAILED` / `QA_PASSED` -> `DEPLOYMENT_READY` -> `DEPLOYED`.

- **Engineering Rules**: Understand existing code before editing; preserve working features and integrations; never invent APIs/fields/business rules; follow TypeScript and Django/DRF conventions; keep changes scoped with clear acceptance criteria.
- **QA Independence**: `qa-test-engineer` and `security-engineer` are strictly independent of the implementing engineers. Never approve code solely because it compiles/builds; never modify implementation code to hide a failed test; separate confirmed vulnerabilities from theoretical risks.
- **DevOps Independence**: `devops-engineer` is independent of feature development. Never deploy unverified code or bypass migration/rollback checks.
- **Evidence Standard**: Distinguish confirmed facts from assumptions; never fabricate market stats, testimonials, or passing tests; inspect repository state before trusting legacy documentation.

## 4. Privacy, Secrets & Founder Approval Gates
- **NEVER** read, print, log, or commit secret values from `.env`, `.env_prod`, `frontend/.env.local`, API keys, tokens, or credentials. Only inspect variable names if checking presence.
- **Local DB Safety**: Always override `DATABASE_URL` to a local SQLite file when running local Django checks or tests so live Supabase data is never touched.
- **Supabase Tooling**: Read-only only (schema, advisors, aggregate `SELECT`s, no personal data printed). Any `apply_migration`/DDL/DML/branch operation requires explicit Founder approval.
- **Deploy Safeguards (as of 2026-12-03)**: Render auto-deploy is OFF and Vercel production-domain auto-assign is OFF. Do not re-enable either without Founder approval.
- **Explicit Founder Approval Required For**: Production deployment, production DB changes/migrations/resets, deleting production data, DNS or billing changes, purchasing services, paid ads, publishing marketing content, sending external outreach messages, changing business pricing, or altering fundamental product/auth/security policies.
