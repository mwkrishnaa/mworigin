# MinuteWay Implementation Gap Analysis

Audit date: 2026-12-23

This analysis is based on current working-tree source. It does not imply feature work was performed. See `MINUTEWAY_IMPLEMENTATION_VERIFICATION_REPORT.md` for feature evidence and actual test results, and `MINUTEWAY_COMPETITOR_COMPARISON_REPORT.md` for provider-specific findings.

## Confirmed implemented capabilities

These are real in-product flows with backend records/routes and relevant tests:

1. Marketplace discovery and seller/product/catalogue browsing.
2. Enquiry basket submission, including per-seller split and enquiry lifecycle; marketplace is intentionally enquiry-only.
3. Seller product, catalogue, inventory, enquiry, and profile management.
4. Seller website publishing and guest/customer checkout, using the existing `Order` model.
5. Central order lifecycle for website, enquiry handoff, and supplier-reported external events.
6. Order history, public token tracking, order events, manually entered courier/tracking details, stock deduction/restoration, and package photos.
7. Seller CRM customer aggregation and follow-ups; seller tenant filters protect current CRM routes.
8. Instagram webhook signature verification and ingestion logic, tested against local signed fixtures; real provider connectivity is not established.
9. Brand account/team membership, internal campaign review, creator applications/invitations, agreements, deliverables, promotions, and count-based analytics.
10. Product trust identity records, seller verification workflow, order trust events, optional handover verification and warranty registration.
11. A read-only seller data assistant that answers a bounded set of keyword-triggered questions and records an audit event.

These statuses describe implemented repository behavior, not parity with Meta Business Suite, Shopify, Zoho CRM, WATI, Shiprocket, or other vendors.

## Priority 0 — Resolve verification and data-contract risks before expanding

### P0.1 Migration/model drift

`alembic upgrade head` successfully applied to a temporary SQLite database, but `alembic check` did not pass. It reports 20 database columns created by migrations but absent from current ORM declarations (`brand_accounts`, `brand_campaigns`, `creator_profiles`), plus an `enquiries.status` type discrepancy and index differences. Compare `brandcreator006_workspace_profile_expansion.py` and the current `BrandAccount`, `BrandCampaign`, and `CreatorProfile` definitions in `backend/app/models/entities.py` before making further schema changes. The audit did not edit or generate a migration.

### P0.2 Keep marketplace/product boundary explicit

Continue to treat marketplace basket as enquiry submission. Do not describe it as a paid cart/checkout or create marketplace orders until the product owner changes the documented marketplace boundary. Customer order history currently reflects seller-site/handoff/external flows, not a marketplace purchase.

### P0.3 Validate public seller-field consent

The current public seller response schema serializes contact/address/GST/PAN/location fields without a field-by-field visibility preference. Before expanding profiles, decide explicit seller consent and response allowlisting. This is a concrete implementation/privacy gap, not evidence that private CRM notes are exposed.

### P0.4 Separate tested code from live-provider state

Do not claim Meta messaging, Instagram insights, Shopify, Zoho, WhatsApp Cloud API, carrier integrations, or payment gateway connectivity without account credentials, appropriate provider approval/scopes and an actual integration test. The tests in this repository are not live vendor-connectivity tests.

## Priority 1 — Core shared identity and CRM

1. Establish one canonical Business identity with role assignments rather than making `User.role` mutually determine buyer versus seller access. Keep person accounts distinct from business profiles.
2. Add generalized business memberships and permissions. Brand memberships already provide a limited precedent, but seller APIs currently resolve only the seller attached to the authenticated user; do not broaden them without testing tenant isolation.
3. Add buyer business profile/workspace APIs over existing requirements, enquiries, quotes, saved suppliers/products and orders. Avoid a second order/catalogue source.
4. Create an explicit relationship/timeline layer linking existing enquiries, messages, quotations, orders, follow-ups and channel conversations. Retain per-seller CRM isolation; no seller's private notes may be shared to another seller or buyer.
5. Add distinct internal-note/tag/support-case records only where required. `CrmFollowUp.note` is not a general customer-note system.
6. Add customer quote/history APIs only if they cannot be served cleanly by current enquiry/requirement detail routes. The existing quote records already have enquiry/requirement ownership.
7. Add migration, member-role, multi-business, tenant-crossing, profile-consent and private-note tests before enabling membership access to seller workspaces.

## Priority 2 — Direct provider integrations

Implement adapters independently and only after credentials, provider policy/approval, scopes, webhook contract, retry policy and ownership boundaries are confirmed:

1. Meta Marketing API: separate OAuth/ad-account identity from current internal Brand campaigns; implement external campaign/adset/ad IDs, delivery states and metrics only when approved.
2. Meta Instagram/WhatsApp/Facebook: standardize token lifecycle, provider scopes, signed webhook verification, idempotency, inbound/outbound message persistence, provider status and support for human assignment. Present Instagram code is not a general multi-channel inbox.
3. Shopify: decide whether the first integration is Admin API sync, Storefront handoff, or both. Implement OAuth/scopes and webhook signature/deduplication/reconciliation. Existing push-sync is not a substitute.
4. CRM providers: Zoho and messaging providers (WATI, Interakt, Zoko) require explicit record mapping, identity matching, consent and conflict resolution. Do not sync CRM fields into an unbounded shared customer record.
5. Shipping: Shiprocket/Unicommerce provider adapters need credentials, shipment/AWB lifecycle mapping, webhook/polling, replay/idempotency and returns/cancellation handling.
6. Payment: gateway authorization, webhook signature checks, idempotency, reconciliation, refunds and seller-versus-platform responsibility must precede any payment UI claim.

## Priority 3 — Commerce completion

1. Normalize and validate `Order.source` and `Order.attribution` values; current active sources include `website`, `handoff`, and `external`. Marketplace order creation is intentionally absent.
2. Distinguish manual payment-state recording from actual collection, settlement, refund and accounting records.
3. Treat order returns and refunds as workflows with provider evidence where relevant; current return status restores stock and marks payment `refunded` but does not issue a payment-provider refund.
4. Add carrier-confirmed tracking/custody and delivery evidence only through a provider integration; seller-entered tracking values are not proof.
5. Add channel attribution only at verified entry points. A caller-supplied attribution string is not proof of WhatsApp/Instagram/Facebook origin.

## Priority 4 — Trust and evidence

1. Keep product identity records distinct from physical-product authenticity claims.
2. Define evidence schema/provenance, capture time, actor, hash/storage policy and public visibility before adding package IDs, photos/videos, weight/seal events or custody scans.
3. Add provider-backed shipment/delivery evidence and tamper/replay tests; manual seller status changes should remain labeled as seller-reported.
4. Review whether product identity records should mark any active product `verified` absent external authenticity evidence.

## Priority 5 — Brand Studio and AI

1. Keep campaign setup, creator collaboration, deliverables, promotions and externally delivered ads as separate explicit states. Current campaign status is an internal workflow, not an ad delivery status.
2. Implement media asset CRUD/storage and campaign ad delivery only as separate tested modules; current unavailable routes are placeholders.
3. Keep the existing seller assistant read-only and source-attributed. Add no AI write capability until permissions, action preview, human approval, audit, failure handling and regression tests exist.
4. Do not label keyword-based deterministic responses as a generative AI assistant. Separate customer support, order assistance, marketing and campaign analytics agents from the current small business query endpoint.

## Verification actions still required

- A browser-driven end-to-end suite for buyer, seller, Brand and creator user journeys.
- Actual credentials/approval and provider sandbox testing for any claimed external integration.
- Database migration review on the target production dialect (the audited fresh database was SQLite).
- Migration downgrade checks on an expendable database for the relevant migration heads.
- A provider-specific reconciliation and webhook replay test suite.
- Re-test migration drift after the owning changes are reconciled.
