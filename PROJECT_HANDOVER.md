# MinuteWay Project Handover

This document is the working handoff for the next maintainer/AI agent. It describes the complete
MinuteWay project snapshot transferred to this repository; it does not claim that all seven product
phases or production integrations are complete.

## Product overview

MinuteWay is a B2B/B2C local-business discovery, product catalogue and structured-enquiry platform.
MinuteWay owns user identities and canonical businesses, products, seller storefronts, campaigns,
collaborations, enquiries and orders. Buyers discover suppliers and contact them. Sellers retain
responsibility for quotations, payments and fulfilment. Marketplace discovery does not itself
promise transaction protection or process payments.

The product has distinct experiences:

- **Buyer / public marketplace:** discover products and businesses, compare catalogues, submit
  multi-seller enquiries, and manage buyer enquiries and account information.
- **Seller Commerce:** manage a business profile, products, catalogues, stock, enquiries,
  quotations, seller website, website orders, fulfilment and analytics.
- **Brand Platform:** separate Brand registration/login and campaign workspace, supporting external
  verified brands and authorized Seller-linked canonical business/product records.
- **Creator Platform:** separate Creator registration/login, profile, feed/content, privacy and
  moderation, creator discovery and collaboration features.
- **Admin / Developer:** platform moderation, verification, audit and app-development workspaces.

Seller, Brand and Creator are separate workspace experiences, not separate duplicate user,
business, product or campaign systems.

## Implemented features in this repository

### Existing marketplace and seller commerce

- FastAPI APIs for customer discovery, seller/business profiles, catalogue/products, enquiry
  lifecycle, requirements and quotations, seller web stores, checkout on seller-operated stores,
  order management, stock, integrations, apps, trust and admin.
- React routes and responsive interface for public discovery, buyer accounts, Seller Commerce,
  seller websites, Admin and Developer experiences.
- Enquiries are per-seller; buyer basket submission creates separate seller-scoped enquiries.
- Seller website orders are seller-operated. MinuteWay does not provide platform escrow or general
  marketplace payment capture.
- Role checks, seller ownership filtering, CSRF protection for cookie-authenticated mutations,
  upload validation, audit records, integration API keys and webhook signing are present. Review
  their current code and tests before relying on any particular deployment security guarantee.

### Brand and Creator work completed

- External Brand registration, verification/login and Seller-linked Brand access use MinuteWay
  identities and canonical business/product references.
- Shared campaign/collaboration records are used across Brand and Seller views; they are not
  intentionally duplicated.
- Creator registration/profile and discovery preferences; private media upload/storage and
  authorization; posts, Reels and Stories; approval-gated feed/portfolio visibility; story expiry;
  audience controls; likes, comments/moderation, follow/unfollow, reporting, blocking and appeals.
- Collaboration lifecycle includes invitations/applications and deliverable review. A Brand can
  request a revision; a Creator resubmits as a linked new deliverable version while the old version
  remains preserved/superseded.
- Instagram OAuth/token storage is a server-side, configuration-gated foundation only. No real
  Meta account connection, permission approval, callback flow or provider metrics have been
  verified. Do not scrape Instagram or invent metrics.

### Public website and AdSense preparation

- Public About, How it works, Contact, Privacy, Terms, Advertising and Resources pages, plus three
  original guides for buyers, sellers and creator campaigns.
- Route metadata, canonical URLs, Organization structured data, static sitemap, robots rules,
  favicon and responsive styles.
- AdSense slots are disabled by default and restricted to editorial guide paths. Real publisher/slot
  IDs, approval, a certified consent-management platform and publisher-provided `ads.txt` are not
  available. Do not enable ads until these are supplied and tested.
- GoDaddy DNS and Render were not configured or verified. Current checked-in deployment is Docker
  Compose with PostgreSQL, FastAPI, Nginx and Caddy TLS, not a Render Blueprint.

## Architecture and repository map

| Path | Purpose |
|---|---|
| `backend/app/main.py` | FastAPI application/bootstrap and health endpoint |
| `backend/app/api/v1/` | Versioned API routers: auth, public discovery, seller, commerce, collaboration, creator social, integrations, admin and more |
| `backend/app/core/` | Settings, database/session, auth/security, CSRF, errors and rate limiting |
| `backend/app/models/` | SQLAlchemy entities and model exports |
| `backend/app/schemas/` | Request/response validation schemas |
| `backend/app/services/` | Business logic, serialization, storage, media/OAuth, moderation, trust, commerce and integrations |
| `backend/alembic/` | Alembic config, migration environment and schema migration history |
| `backend/tests/` | API/business regression tests; tests use temporary SQLite databases |
| `frontend/src/App.tsx` | React Router route tree |
| `frontend/src/pages/` | Customer, Seller, Brand, Creator, Admin and Developer pages |
| `frontend/src/components/` | Shared layouts, UI, product/storefront views, SEO and ad slots |
| `frontend/src/lib/` | API/auth/state/formatting and ad-slot policy |
| `frontend/src/content/` | Public editorial guide content |
| `frontend/src/styles.css` | Shared responsive design system and workspace/public page styles |
| `frontend/public/` | Public static assets, crawler rules and sitemap |
| `deploy/` | Production-oriented Compose, Caddy, env template and systemd service |
| `docker-compose.yml` | Development/runtime Compose setup; inspect before use and do not treat it as production-safe |
| `docs/` | Architecture, implementation progress, gap analysis and deployment/AdSense notes |

The primary path is React 18 + TypeScript + Vite in the browser calling FastAPI over `/api/v1`.
FastAPI uses SQLAlchemy and Alembic with SQLite for local development and PostgreSQL for
production. Upload storage can be local or S3-compatible; local user-media storage must be
persistent in production.

## Database setup and migrations

Database schema is preserved as Python/Alembic migration files; runtime database contents are
intentionally not included in Git. For a fresh local development database:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
alembic current
```

The repository includes the initial schema plus seller website, commerce, requirements, app/trust,
external-order, campaign/collaboration, creator-social and Brand/Creator workspace migrations. The
current repository head is `brandcreator005`. The complete migration chain was applied to a
disposable SQLite database
during the Brand/Creator workspace continuation; this does not verify or migrate any production
database. Do not assume any production database has these migrations. Back up the target DB,
inspect migration heads and schema state, and get explicit authorization before running production
migrations.

The backend Docker entrypoint runs `alembic upgrade head` at service startup. Review this behavior
and your rollout/backup policy before enabling automatic migration in production.

## Environment variables (names only)

Set actual environment-specific values in secret storage or ignored `.env` files; never commit
secrets. Templates are `backend/.env.example`, `frontend/.env.example` and `deploy/.env.example`.

- **Backend application/auth:** `APP_NAME`, `ENVIRONMENT`, `DEBUG`, `API_PREFIX`, `SECRET_KEY`,
  `ACCESS_TOKEN_MINUTES`, `COOKIE_NAME`, `CSRF_COOKIE_NAME`, `COOKIE_SECURE`,
  `COOKIE_SAMESITE`, `CORS_ORIGINS`.
- **Database/queues:** `DATABASE_URL`, `REDIS_URL`, `SEED_ON_STARTUP`, `SEED_DEMO`.
- **Uploads/media:** `UPLOAD_DIR`, `MAX_UPLOAD_BYTES`, `CREATOR_MEDIA_DIR`,
  `CREATOR_MEDIA_MAX_BYTES`, `CREATOR_MEDIA_BUCKET`, `PUBLIC_BASE_URL`,
  `CREATOR_FRONTEND_URL`.
- **S3-compatible storage:** `S3_BUCKET`, `S3_ENDPOINT`, `S3_REGION`, `S3_ACCESS_KEY`,
  `S3_SECRET_KEY`.
- **Meta/Instagram OAuth foundation:** `META_APP_ID`, `META_APP_SECRET`, `META_REDIRECT_URI`,
  `META_GRAPH_VERSION`, `META_OAUTH_SCOPES`, `META_TOKEN_KMS_KEY_ID`.
- **Email:** `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`.
- **Rate limits/integrations:** `RATE_LIMIT_ENABLED`, `RATE_LIMIT_AUTH_PER_MINUTE`,
  `RATE_LIMIT_ENQUIRY_PER_HOUR`, `REQUIRE_EXTERNAL_ORDER_SIGNATURE`.
- **Compose deployment:** `DOMAIN`, `PUBLIC_BASE_URL`, `POSTGRES_DB`, `POSTGRES_USER`,
  `POSTGRES_PASSWORD`, `SECRET_KEY`.
- **Frontend build:** `VITE_API_URL`, `VITE_SITE_URL`, `VITE_PUBLIC_CONTACT_EMAIL`,
  `VITE_ADSENSE_ENABLED`, `VITE_ADSENSE_CONSENT_READY`, `VITE_ADSENSE_CLIENT_ID`,
  `VITE_ADSENSE_SLOT_GUIDE_MIDDLE`, `VITE_ADSENSE_SLOT_GUIDE_END`.

The current default local files are templates only. Production values must be strong, unique,
environment-specific secrets. `VITE_*` values are shipped to browsers and must never contain
secrets.

## Local development

Use two terminals.

Backend:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Set a local SECRET_KEY and DATABASE_URL in the ignored .env as needed.
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

Frontend:

```bash
cd frontend
npm ci
cp .env.example .env.local
npm run dev
```

The Vite dev server runs on port `5173` and proxies `/api` and `/uploads` to
`http://localhost:8000`. API docs are available at `http://localhost:8000/docs`. Never copy a
production database, credentials or uploads into a development environment.

## Production deployment instructions

There is a Docker Compose/Caddy deployment guide in `deploy/README.md` and the production service
definition in `deploy/docker-compose.prod.yml`. For that route, configure a secure
`deploy/.env` from the example using a real domain, unique strong secrets, PostgreSQL credentials,
correct public URL and matching CORS origins, then add the exact DNS records for the chosen host.
Use persistent database and upload/object-storage volumes, HTTPS, secure cookies, backups,
monitoring and a planned migration procedure. Verify API health, SPA deep-link fallback, uploads,
authentication/CSRF and DNS/TLS before launch.

The Compose files reflect VPS service networking and must not be copied unchanged into Render.
Render needs an intentional service design (managed PostgreSQL, backend web service, persistent
media storage, frontend/API origin and CORS settings). Configure custom domains in Render first,
then use the exact records it supplies in GoDaddy; preserve existing mail MX and verification TXT
records. The current repo has no Render blueprint and DNS/Render accounts were not inspected, so
these are setup steps rather than a statement of completed deployment. Details are in
`docs/WEBSITE_ADSENSE_RENDER.md`.

Do not use the development Compose credentials or public-base/CORS placeholders for production. Do
not run production migrations, alter DNS, or deploy without explicit operational approval.

## Verification baseline and known incomplete work

The implementation progress doc records the last reported checks: backend suite **58 passed**,
frontend suite **6 passed**, TypeScript/build passed (Vite reports the existing >500 KB JS chunk
advisory), and the public sitemap parses as XML. Mobile public content was checked at 390×844
without horizontal overflow. These checks are historical baseline results; rerun the smallest
relevant check after changes.

Known gaps and external prerequisites:

- Phase 1 is partially complete: Brand registration/verification, separate access, Seller-linked
  records and shared campaign/product identity were locally verified; broader team membership,
  campaign editing/controls and reporting remain open.
- Phase 2 Creator Social local acceptance is documented complete; production
  security/accessibility review and real Meta OAuth/KMS/callback validation remain.
- Phase 3 Creator Discovery & Collaboration is in progress. Deliverable revision lifecycle/API
  tests exist, but browser validation of revision/resubmission and broader rate-card, profile and
  collaboration lifecycle scope remain.
- Phases 4–7 (canonical offers/promotions, complete product/storefront creator content,
  attribution/analytics, and explainable AI matching/advanced advertising) remain roadmap work;
  see `docs/MINUTEWAY_IMPLEMENTATION_PROGRESS.md` and
  `docs/UNIFIED_COMMERCE_BRAND_CREATOR_GAP_ANALYSIS.md`.
- Instagram integrations are not verified as connected; no Meta approval or real provider metrics
  are claimed.
- AdSense approval, actual publisher and slot IDs, certified consent-management integration,
  publisher-provided `ads.txt`, verified contact mailbox and legal review are outstanding.
- GoDaddy DNS, Render hosting, production API, HTTPS, persistent production uploads and production
  DB migration state remain unverified.
- SEO route metadata is client-side in the Vite SPA. If crawler/social consumers require HTML
  metadata before JavaScript, evaluate and verify prerendering/SSR.
- Existing production Compose entrypoint applies Alembic migrations during startup; assess rollback
  and backup requirements before using it.

The integration plan and acceptance accounts/test media lived in a prior Copilot workspace or an
isolated development database. The source/database artifacts are not part of this transfer, and
only requirements/results preserved in checked-in documentation are available here. Do not infer
that undocumented conversation-only work was completed.

## Brand/Creator workspace continuation (2026-12-21)

The current branch adds persisted `account_type` values and Creator usernames, separate Brand and
Creator registration/login endpoints, account-aware redirects/navigation, single-use hashed
password-reset tokens (SMTP required), Brand-owned Creator shortlists, Creator search filters,
campaign editing/activity counts, persisted workspace notifications, and an explicit collaboration
completion transition once the latest deliverables are approved. Brand/Creator API ownership and
workspace checks were extended, and Brand/Creator accounts are denied customer-only buyer actions.
See `docs/MINUTEWAY_IMPLEMENTATION_PROGRESS.md` for current verification and the remaining work.

Added Alembic revisions are `brandcreator003` through `brandcreator006`. Registration, workspace
authorization, password recovery, buyer isolation, search filters, shortlists, notification
persistence, campaign editing/activity and completion have focused backend coverage. Brand team
membership/invitations now support persisted invite, accept, decline, role update and revoke flows
for existing MinuteWay accounts. The redesign foundation now includes dedicated Brand/Creator
dashboards, onboarding, canonical profile expansion, team roles, richer discovery filters and a
guided campaign builder. These changes do not complete all requested Brand/Creator
workspace pages or the remaining roadmap: fuller Creator account/reporting/settings,
end-to-end browser acceptance and real Meta integration are still open. No Instagram metrics or real Meta
connection are claimed.

## Next steps for the incoming agent

1. Read this handover, `AGENTS.md`, `docs/MINUTEWAY_IMPLEMENTATION_PROGRESS.md`,
   `docs/UNIFIED_COMMERCE_BRAND_CREATOR_GAP_ANALYSIS.md` and the architecture docs before changing
   code.
2. Verify branch, worktree and current remote SHA; keep `main` and the existing shared commerce
   behavior intact.
3. Resume Phase 3 from the documented pending browser acceptance and remaining discovery/rate-card
   requirements. Do not restart completed Phase 2 acceptance or claim real Meta connections.
4. Work through Phases 4–7 in order, updating the progress/gap documents with implemented,
   API-tested and browser-verified status separately.
5. Before any production migration, deployment, DNS change, AdSense enablement or external
   provider connection, obtain explicit authorization and verify the actual target credentials,
   domain records and service settings.
6. Preserve schema migrations and add focused tests with each behavior change. Never commit secrets,
   runtime DBs, generated media or temporary artifacts.
