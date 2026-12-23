# MinuteWay Next Phase Roadmap

Audit date: 2026-12-23

This is a proposed sequence from the implementation audit, not a declaration that these items have been implemented. Do not start provider integrations until credentials, approvals, ownership, and production requirements are established.

## Phase 0 — Verification baseline (completed for this audit)

- Inspected current application source, API routes, models, migrations, tests and available architecture docs.
- Ran complete backend tests and frontend tests/build.
- Applied migrations to a temporary SQLite database and checked ORM drift.
- Retrieved official documentation for Meta Graph/Marketing/WhatsApp, Shopify Admin/Storefront/webhooks, Zoho, WATI, Zoko and Shiprocket.
- Recorded Interakt and Unicommerce documentation fetch failures as unverified.
- No business logic changed.

## Phase 1 — Reconcile schema before feature work

**Exit criteria**

- Reconcile the 20 migration columns missing from current ORM declarations with the current UI/API/desired retention policy.
- Resolve the `enquiries.status` type and index uniqueness/existence differences.
- Prove `alembic upgrade head` and model/schema check on every supported production dialect.
- Exercise downgrade on a disposable database where supported; document irreversible/data-transforming steps.
- Add regression tests for whichever columns and indexes are retained.

**Guardrail:** Do not create a migration that drops the drifted Brand/Creator fields solely to make `alembic check` pass.

## Phase 2 — Business identity and authorization design

**Deliverable:** one person may belong to multiple businesses; each business may carry multiple roles including buyer and seller; seller, buyer and Brand workspaces remain role-specific.

**Implementation sequence**

1. Define canonical Business and business-role semantics without replacing `User` authentication.
2. Design business memberships, role permissions, invitation lifecycle, audit trail and workspace selection.
3. Map existing Seller and BrandAccount rows to business identities while preserving stable IDs and existing memberships.
4. Add authorization tests for one business with buyer+seller roles, multiple businesses per user, multiple members, least privilege and tenant boundary failures.
5. Introduce the business selector/role switcher only after API authorization works.

## Phase 3 — Buyer business profile and workspace

Reuse customer-owned `Requirement`, `Enquiry`, `Quotation`/`RequirementQuote`, `SavedProduct`, `SavedSeller`, and `Order`; do not create duplicate history tables.

1. Add buyer business-profile data, visibility/consent controls and validation.
2. Add authenticated profile/read/update APIs and buyer workspace navigation.
3. Expose requirements, enquiries, received quotations and purchase history through business ownership only where intended; preserve owner/admin rules.
4. Add buying analytics only when a calculation is defined and backed by records.
5. Add privacy tests for public/private fields and access between businesses.

## Phase 4 — Seller business profile and permissioned workspace

Reuse the current Seller profile, product/catalogue, inventory, enquiry, CRM, order and verification records.

1. Resolve public profile contact/GST/PAN visibility and consent.
2. Add the missing profile capabilities/documents/certification representation with private storage and explicit public fields.
3. Migrate seller workspace authorization from “seller attached to current user” to selected-business membership with granular permission checks.
4. Keep product and order APIs on canonical existing models.
5. Add team-role and tenant-isolation API tests before exposing shared workspaces.

## Phase 5 — Relationship 360 and reminders

1. Define a relationship key and trustworthy identity matching policy; avoid name-only matches and unreviewed cross-business merges.
2. Add explicit relationships linking existing enquiry, quote, order and channel conversation records.
3. Build timeline queries from existing events rather than duplicating order/enquiry history.
4. Add separate private notes/tags/support cases only when scope and access policy are specified.
5. Add reminders with delivery/notification, assignment and audit behavior; current follow-ups are stored tasks, not scheduled notifications.
6. Add cross-tenant tests proving Seller A's notes/reminders are unavailable to Seller B and the buyer.

## Phase 6 — Commerce source normalization and fulfilment

1. Constrain `Order.source` and attribution values to producers that actually exist; keep marketplace as enquiry-only until product policy changes.
2. Make handoff/external event handling idempotent and preserve the canonical Order projection.
3. Separate payment status notation from actual payment collection/refund records.
4. Implement carrier adapters only with a real Shiprocket/Unicommerce account, contract tests, signed events, replay protection and reconciliation.
5. Add carrier-confirmed custody/delivery events and return/refund states; preserve manual status as seller-reported.

## Phase 7 — Provider adapters, each independently gated

For each provider, define credentials storage, OAuth/token lifecycle, permissions, webhook signature/idempotency, rate limits, retries, revocation, mapping and tests before launch.

- Meta Instagram/WhatsApp: prove app review, scopes, webhook subscriptions and live send/receive.
- Meta Marketing: separate internal campaigns from external ad objects and delivery metrics.
- Shopify: choose Admin sync and/or Storefront handoff; add OAuth scopes and webhook HMAC/deduplication.
- Zoho CRM: define CRM module ownership, identity matching and conflict handling.
- WATI/Interakt/Zoko: define provider-specific messaging, channel identity, operator assignment and status sync.
- Shiprocket/Unicommerce: define shipment/AWB, inventory, cancellation and reverse logistics synchronization.

**Exit criteria:** provider sandbox/integration evidence in CI or controlled staging; no claim based solely on a connection form, config field or documentation.

## Phase 8 — Trust evidence

1. Specify package identity, evidence actors, timestamps, hashes, storage retention and visibility.
2. Add package photos/video/weight/seal evidence only after schema and upload security controls are agreed.
3. Add provider-backed courier custody and delivery evidence.
4. Keep product identity records distinct from authenticity verification.
5. Add evidence tamper, access-control and public-redaction tests.

## Phase 9 — Brand Studio and AI scope

1. Keep internal campaign planning, creator collaborations, promotions and Meta ad delivery separate.
2. Implement media library only with its storage and lifecycle APIs.
3. Define real audience/analytics sources before adding audience performance claims.
4. Keep the seller assistant read-only and source-attributed until permission-gated tools, previews, approval gates, audit and rollback are implemented.
5. Build customer support, order, marketing and campaign agents as separate scoped capabilities; do not stretch the current keyword query endpoint into unimplemented agents.

## Phase 10 — Release verification

- Backend unit/API tests including migration and cross-tenant security.
- Frontend tests plus browser-level responsive flows for customer, seller, Brand and creator.
- Production build and type checks.
- Provider sandbox tests with non-production credentials.
- Migrations on target database dialect with backup/rollback procedures.
- Operational checks for webhook retry, queue/Redis, storage, email and alerting.
- Publish an updated implementation report separating local tests, staging integrations and production provider status.
