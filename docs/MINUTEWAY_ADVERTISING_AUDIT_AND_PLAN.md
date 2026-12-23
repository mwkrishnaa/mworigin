# MinuteWay Advertising Audit and Implementation Plan

Audit date: 2026-12-23

## Executive summary

MinuteWay has three advertising-adjacent mechanisms, none of which is a complete first-party ads engine:

1. `Seller.is_sponsored` and `Product.is_sponsored` are admin-controlled flags. Their labels render in public cards/profile pages, but they have no advertiser campaign, budget, delivery, event, attribution or billing lifecycle. `sponsored_until` is stored but is not consistently enforced when results are served or labels are rendered.
2. `BrandCampaign` and `ApprovedPromotion` support Brand/creator collaboration workflows. Approved promotions can appear on discovery, but those records are not a paid ad campaign or impression/click delivery system. Their creator and affiliate budgets are distinct from any future advertising spend.
3. A conditional AdSense `AdSlot` can inject the Google script on three editorial resource routes. It is disabled by default, depends on a consent event that no code currently dispatches, and has no evidence of publisher approval or site eligibility. Do not enable it until the application-vs-web-content eligibility and account approval are confirmed.

The correct first-party design is a separate, auditable advertising domain that references canonical `Seller`, `BrandAccount`, `Product`, `Catalogue`, `Enquiry`, `ExternalCheckoutReferral` and `Order` records. Do not reinterpret a flag or creator campaign as an ad purchase. Keep organic ranking untouched and return sponsored inventory in clearly labelled, separate placements.

This audit is read-only. No application logic or tests were changed/run in this audit pass.

## A. Route inventory and surface classification

Frontend routes were inspected in `frontend/src/App.tsx`. The application has a public/customer shell, independent seller/Brand/creator/admin/developer workspaces, seller-owned website routes, and public trust/order routes.

| Route group | Registered routes |
|---|---|
| Public/customer shell | `/`, `/about`, `/how-it-works`, `/contact`, `/privacy`, `/terms`, `/advertising`, `/resources`, `/resources/:slug`, `/discover`, `/products/:id`, `/sellers/:slug`, `/catalogues/:id`, `/apps`, `/basket`, `/enquiry/success`, `/sell`, `/auth`, `/auth/recover`, `/auth/reset`, `/brand/login`, `/brand/register`, `/creator/login`, `/creator/register`, `/creators`, `/creators/:id`, `/account/profile`, `/account/orders`, `/account/enquiries`, `/account/enquiries/:id`, `/account/requirements`, `/account/requirements/:id`, `/account/saved`, `/external-orders`, `/external-orders/:code` |
| Seller-owned website | `/site/:slug`, `/site/:slug/login`, `/site/:slug/account`, `/site/:slug/admin`, `/site/:slug/checkout`, `/site/:slug/order/:token` |
| Public trust | `/trust/product/:publicId`, `/trust/seller/:slug`, `/trust/:publicId` |
| Seller workspace | `/seller/onboarding`, `/seller`, `/seller/products`, `/seller/products/new`, `/seller/products/:id`, `/seller/catalogues`, `/seller/enquiries`, `/seller/enquiries/:id`, `/seller/crm`, `/seller/leads`, `/seller/shipping`, `/seller/marketing`, `/seller/ai`, `/seller/settings`, `/seller/requirements`, `/seller/requirements/:id`, `/seller/profile`, `/seller/verification`, `/seller/orders`, `/seller/inventory`, `/seller/website`, `/seller/website/preview`, `/seller/integrations`, `/seller/apps`, `/seller/analytics`, `/seller/brand` |
| Brand workspace | `/brand`, `/brand/dashboard`, `/brand/onboarding`, `/brand/campaigns`, `/brand/campaigns/new`, `/brand/ad-groups`, `/brand/ads`, `/brand/creative-studio`, `/brand/media-library`, `/brand/audiences`, `/brand/placements`, `/brand/creators`, `/brand/creators/:id`, `/brand/partnerships`, `/brand/catalog`, `/brand/promotions`, `/brand/leads`, `/brand/shortlists`, `/brand/applications`, `/brand/invitations`, `/brand/collaborations`, `/brand/deliverables`, `/brand/payments`, `/brand/analytics`, `/brand/experiments`, `/brand/billing`, `/brand/integrations`, `/brand/developer`, `/brand/team`, `/brand/profile`, `/brand/settings` |
| Creator workspace | `/creator`, `/creator/dashboard`, `/creator/onboarding`, `/creator/profile`, `/creator/social`, `/creator/portfolio`, `/creator/rate-card`, `/creator/campaigns`, `/creator/applications`, `/creator/invitations`, `/creator/negotiations`, `/creator/collaborations`, `/creator/agreements`, `/creator/deliverables`, `/creator/earnings`, `/creator/analytics`, `/creator/settings` |
| Admin workspace | `/admin`, `/admin/sellers`, `/admin/verifications`, `/admin/reports`, `/admin/moderation`, `/admin/campaigns`, `/admin/brands`, `/admin/apps`, `/admin/categories`, `/admin/enquiries`, `/admin/integrations`, `/admin/audit` |
| Developer workspace | `/developer`, `/developer/apps` |

`/offers` is not a registered route. Brand `ad-groups`, `ads`, `experiments`, `billing`, `integrations` and `developer` routes currently show unavailable-dependency UI. Route registration is not evidence that these functions exist.

## B. Existing advertising implementation audit

Statuses below use the requested classification: `IMPLEMENTED`, `PARTIALLY_IMPLEMENTED`, `UI_ONLY`, `CONFIG_ONLY`, `NOT_IMPLEMENTED`, `NOT_VERIFIED`.

| Capability | Status | Evidence and limits |
|---|---|---|
| Admin seller/product sponsorship toggles | PARTIALLY_IMPLEMENTED | `POST /api/v1/admin/sellers/{seller_id}/plan` sets seller plan/sponsored flag; `POST /api/v1/admin/products/{product_id}/sponsor` sets product flag. Admin routes require `CurrentAdmin` and call the audit logger. No campaign, advertiser purchase or payment is attached. |
| Sponsored labels | PARTIALLY_IMPLEMENTED | `ProductCard`, `SellerCardView`, `ProductDetail` and `SellerProfile` render a label from the boolean. A flag can persist beyond `sponsored_until`; the public result serializers and UI do not consistently evaluate the expiry. The label alone is not delivery or billing. |
| Sponsored organic ranking | NOT_IMPLEMENTED | Product default discovery ordering uses `is_featured`, not `is_sponsored`; seller discovery is not sponsored-ranked. Keep any future sponsored results separate from organic sort order. |
| Brand campaign planning/review | PARTIALLY_IMPLEMENTED | `BrandCampaign` stores objective, placements, targeting metadata, total budget and separate creator/affiliate budget fields. Brand owner permissions exist; admin review and approve/pause/activate workflow exists. This workflow supports collaborations, not ad serving or paid delivery. |
| Creator promotion publishing | PARTIALLY_IMPLEMENTED | `ApprovedPromotion` links an approved creator deliverable to a campaign/product and `/public/creator-promotions` serves active records. It is creator promotional content, not a CPC/CPM ad. Creator compensation and affiliate budgets must remain separate from advertiser spend. |
| Sponsored campaign public discovery | PARTIALLY_IMPLEMENTED | `/public/promotions` serves active, time-bounded, verified Brand campaign records matching city/category and a `discover|offers|products` placement. The Discover UI puts these in a distinct Sponsored promotions section. It does not check funded budget, record an impression/click, cap frequency or attribute enquiries/orders. |
| Advertiser account management | PARTIALLY_IMPLEMENTED | Seller and Brand accounts exist and their respective owner/member checks can be reused. There is no separate advertiser registration/account/billing relationship. Prefer Seller/Brand ownership references rather than duplicate identity rows. |
| Ad creative management and approval | PARTIALLY_IMPLEMENTED | Campaign title/brief and creator deliverable review exist. There is no ad creative CRUD/version/media asset model or ad-specific admin moderation. Existing deliverables should not be treated as reusable ads without usage rights and creative approval. |
| Placement and targeting | PARTIALLY_IMPLEMENTED | Placement names and coarse city/category/interests are stored on `BrandCampaign`; no placement inventory registry, eligibility validation, ad slot rendering or richer audience service exists. Avoid sensitive or inferred targeting. |
| Budget, spend and funding | NOT_IMPLEMENTED | Brand campaign budget fields are descriptive values. There is no budget reservation/decrement, spend event, invoice, billing record, payment reconciliation or ad activation gate based on payment. `BrandCampaign` creator and affiliate budget fields are not ad spend. |
| Impression/click/invalid traffic metrics | NOT_IMPLEMENTED | No first-party ad event models or endpoints exist. `SiteVisit`/analytics and creator social metrics are different events and cannot be relabelled as ad impressions or clicks. |
| Lead/referral/order attribution | NOT_IMPLEMENTED | Enquiries, external referrals and canonical Orders exist, but no ad-click attribution or conversion bridge connects them to an ad campaign. A referral/click cannot be called a sale. |
| Advertiser reporting | NOT_IMPLEMENTED | Brand analytics reports campaign/collaboration/deliverable counts. It has no delivery, spend, lead, referral or verified conversion aggregates. |
| Admin ad controls | PARTIALLY_IMPLEMENTED | Admin can review Brand campaigns and toggle legacy sponsored flags. No ad advertiser verification, creative moderation, placement controls, fraud review, spend review or revenue reporting. |
| Google AdSense script/slot | CONFIG_ONLY | `AdSlot` injects the script only on three explicit resource slugs and requires environment IDs/configuration plus the `mw:advertising-consent` event. No code dispatches this event; `.env.example` defaults the feature and consent readiness off. No publisher ID/slot approval or account/site approval evidence is present. |
| AdSense eligibility/policy | NOT_VERIFIED | Account ownership, applicant eligibility, site review/approval and domain/subdomain status cannot be established from source code. Do not enable based on code or documentation alone. |

### Exact relevant source

- Sponsored flags and canonical product/seller models: `backend/app/models/entities.py`; migration `backend/alembic/versions/b2b2c001_b2b_b2c_upgrade.py`.
- Admin toggles: `backend/app/api/v1/admin.py`; UI `frontend/src/pages/admin/Sellers.tsx` and `frontend/src/pages/admin/Moderation.tsx`.
- Public labels: `frontend/src/components/ProductCard.tsx`, `frontend/src/components/SellerCard.tsx`, `frontend/src/pages/customer/ProductDetail.tsx`, `frontend/src/pages/customer/SellerProfile.tsx`.
- Public query ordering and featured results: `backend/app/api/v1/public.py`; seller storefront product ordering in `backend/app/services/website.py`.
- Brand campaign, promotion, and public promotion routes: `backend/app/api/v1/collaboration.py`; models in `backend/app/models/entities.py`; review in `backend/app/api/v1/admin.py`.
- Discovery display: `frontend/src/pages/customer/Discover.tsx`; unavailable Brand ads/billing routes and campaign UI: `frontend/src/pages/brand/Studio.tsx`; admin review UI: `frontend/src/pages/admin/Campaigns.tsx`.
- Conditional publisher slot and its tests: `frontend/src/components/AdSlot.tsx`, `frontend/src/lib/ads.ts`, `frontend/src/lib/ads.test.ts`, `frontend/.env.example`.
- Existing API route registration: `backend/app/api/v1/router.py`.

## C. Existing database/API mapping and reuse decisions

| Existing structure | Reuse | Do not mistake it for |
|---|---|---|
| `Seller`, `BrandAccount`, `BrandMembership` | Advertiser identity/ownership and permission checks; exactly one seller or Brand owner context per new ad campaign. | A new advertiser customer table or general `Business` identity. |
| `Product`, `Catalogue`, seller profile and product images | Campaign targets and canonical display data. Store IDs and render the current approved listing; do not copy product catalogue data into ads. | Ad creatives or ad delivery evidence. |
| `BrandCampaign`, `Collaboration`, `CollaborationDeliverable`, `ApprovedPromotion` | Existing creator partnership and approved content workflows; preserve them, and link to paid ads only through a deliberate, rights-authorized creative reference. | First-party paid ad campaigns, advertiser billing, or ad impressions. |
| `Enquiry`, `ExternalCheckoutReferral`, `ExternalOrderEvent`, `Order`, `OrderEvent` | Canonical lead/referral/order outcomes; attribution should attach to these records or a separate ad-conversion join record. | Separate ad-only customer, lead, referral or order systems. |
| `AuditLog`, `CurrentSeller`, `CurrentAdmin`, Brand permission helpers | Ad management permissions, auditable review actions and tenant ownership checks. | Public tracking authorization. |
| `SiteVisit`, creator snapshots and existing analytics | Existing non-ad reporting remains unchanged. | Ad impression/click metrics. |

New first-party advertising tables are justified because no equivalent ad campaign, creative, placement inventory, spend, billing or event ledger exists. They must be distinct from Brand collaboration campaign records. Exact proposed entities/API contracts are in sections H and I.

## D. Competitor advertising pattern comparison

| Reference | Useful public pattern | MinuteWay decision |
|---|---|---|
| IndiaMART | Clearly identified promoted supplier/product listings relevant to a buyer's current query; paid visibility does not need to replace the organic catalogue. | Use contextual supplier/product placements and qualified enquiry reporting. No official IndiaMART API was verified in this repository audit; no direct integration claim. |
| Shopify | Merchant-owned catalogues and event/webhook attribution can connect listings to downstream commerce. | MinuteWay keeps its own canonical Product/Order records and external referral mapping; no Shopify ad or order API integration is implied. |
| Meta Marketing API | Separate ad account, campaign, ad set, creative, delivery and reporting objects. | Useful separation pattern, not a direct API implementation. MinuteWay's internal Brand collaboration campaigns remain distinct from paid marketplace ads; no Meta Marketing API calls exist. |
| Zoho CRM | Link leads and activities to an account/contact without duplicating core identity. | Ad leads must resolve to canonical MinuteWay Enquiry/CRM records; no Zoho sync is present. |
| Shiprocket / Unicommerce | Shipment/order events are independent, attributable records. | Verified conversions should use canonical supplier-reported/provider evidence; no carrier integration is required for launch and no provider-confirmed sale should be inferred from clicks. |

No competitor private source code or internal architecture was examined. This is a pattern comparison, not an equivalence or integration claim.

## E. Page-by-page placement matrix

All first-party placements below are proposals, not currently implemented paid delivery. Mobile limits apply at narrow viewports; “first-party only” means MinuteWay native ads, never third-party ad-network scripts.

| Route/surface | Audience | Proposed first-party type and location | Device/density/frequency | Targeting/relevance | Label, control and policy | Priority/status |
|---|---|---|---|---|---|---|
| `/` public home | Buyers/visitors | Sponsored suppliers/products in a distinct section after categories and before practical resources; do not replace featured organic lists. | Desktop one section, max 4 cards; mobile one row/carousel up to 2 visible. Max 1 sponsored section/page; 3 impressions/campaign/browser/day. | Broad business category or selected city only; no sensitive profile targeting. | Each card marked Sponsored; organic section headings remain distinct. | P1; not implemented. |
| `/discover` products | Buyers | Sponsored products in a separated band above results or after first 8 organic cards; never inject into organic ranking. | Max 1 slot/8 organic results, max 3 ad cards/page, one above fold. Same frequency cap. | Exact query/category/city match; active product and eligible seller. | “Sponsored” visible before click; no “verified” inference from payment. | P1; campaign promos only, no events/budget gate. |
| `/discover` sellers/search | Buyers | Sponsored supplier card in a separate sponsored block, not sort manipulation. | Max 1 slot/8 organic sellers; max 2 ads/page. | Query/category/city match; active, reviewed seller. | Separate Sponsored label; verified badge independently sourced. | P2; not implemented. |
| `/products/:id` | Buyers | Related sponsored products below primary product, price, seller and enquiry actions. | One block below main content; max 3 cards, no overlay. | Same category; exclude current product/seller where possible. | Sponsored label; never displace primary seller CTA. | P2; not implemented. |
| `/sellers/:slug` | Buyers | Optional sponsored promotion after seller identity/verification and before or after catalogue, only if not misrepresenting this seller as endorsed. | Max 2 cards, one section; mobile below core profile and catalogue lead-in. | Related category/city; no competitor ads without explicit policy/consent. | Sponsored label and clear advertiser identity. | P3; not implemented. |
| `/catalogues/:id` | Buyers | Relevant sponsored items after catalogue content, not within the seller's item ordering. | One block, max 3 items. | Catalogue category/location. | Clear Sponsored heading and label. | P3; not implemented. |
| `/offers` | Buyers | Dedicated native offers surface, if product owner adds the route; currently no `/offers` route. | Max one offer block per screen; mobile single-column. | Offer validity, city/category and active campaign dates. | Display terms/expiry; mark Sponsored when funded. | P3; route absent. |
| `/creators` and `/brand/creators` | Brands/creators | Paid campaign opportunities in a distinct panel; do not sell creator profiles as verified endorsements. | At most one sponsored panel, below core filters/first results. | Campaign category/city; no sensitive creator attributes. | “Sponsored campaign opportunity”; disclose partner terms. | P4; no paid delivery. |
| `/creators/:id` | Brands/visitors | No unrelated ads in the creator's portfolio. Potential relevant paid campaign invitation only after explicit creator opt-in. | No third-party ads; one opt-in opportunity link at most. | Consent-based. | Disclose sponsorship/relationship. | Defer. |
| `/site/:slug` seller storefront | Buyers of that seller | Optional seller-authorized first-party promotion for that seller's own products/offers only. | One owner-controlled block, max 3 items; no cross-seller competitor ads. | Seller's own active catalogue. | Sponsored/Promoted label; seller can disable. | P4; not implemented. |
| `/resources/:slug` editorial guide | Readers | AdSense only if Google explicitly approves the actual site/pages/account and legal consent works; otherwise no third-party ads. | At most one responsive unit/guide as a conservative starting point, away from navigation/CTA. | Network-controlled; not personalized by MinuteWay. | “Advertisement”; no nearby content mimicking ad; disable per route. | Separate; currently gated/config-only. |
| `/advertising` | Prospective advertisers | No paid ad inventory; explain products/terms and signup. | No ads. | N/A | Never self-advertise via AdSense. | Current informational page. |
| Private workspaces, auth, inbox/CRM, messages, checkout/payment, order confirmation/tracking, account, admin, developer | Buyers/sellers/admin/operators | No third-party ads. Native ads also excluded from transactional/private surfaces. | None. | Never use private records for targeting. | Do not inject a publisher script. | Prohibited. |

Frequency caps require a privacy-reviewed, first-party pseudonymous identifier and retention policy before enforcement; until then do not claim unique impressions or users.

## F. Ad-prohibited pages

No third-party ads in `/auth*`, `/account/*`, `/basket`, `/enquiry/success`, `/site/:slug/login`, `/site/:slug/account`, `/site/:slug/admin`, `/site/:slug/checkout`, `/site/:slug/order/:token`, `/external-orders*`, `/seller/*`, `/brand/*`, `/creator/*`, `/admin/*`, `/developer/*`, trust verification workflows, private conversations/inbox/CRM, or pages whose primary purpose is order/payment support.

This also follows the supplied Google policy links: Google disallows ads in private communications and inside software applications, requires ads be distinguishable from content and prohibits placements that encourage accidental clicks. Because MinuteWay is a React application and no publisher approval/eligibility is confirmed, the current resource-guide AdSense code must remain disabled pending direct eligibility/approval confirmation. Google eligibility requires original policy-compliant content and site ownership; code configuration alone does not establish approval.

Official references reviewed 2026-12-23:

- [AdSense best practices for ad placement](https://support.google.com/adsense/answer/1282097?hl=en-GB)
- [AdSense ad placement policies](https://support.google.com/adsense/answer/1346295?hl=en)
- [AdSense Program policies](https://support.google.com/adsense/answer/48182?hl=en)
- [AdSense eligibility requirements](https://support.google.com/adsense/answer/9724?hl=en)

## G. Desktop/mobile placement wireframe plan

```text
Desktop discovery
┌──────────────────────────────────────────────────────────────┐
│ Header / search / filters                                    │
│ Sponsored suppliers/products (label on every card)           │
├──────────────────────────────────────────────────────────────┤
│ Organic results and pagination (ranking unchanged)           │
└──────────────────────────────────────────────────────────────┘

Mobile discovery
┌────────────────────────┐
│ Header / search        │
│ Filters                │
│ Sponsored (label)      │
│ [card] [card]          │
│ Organic results        │
│ ...                    │
└────────────────────────┘

Product detail
Primary product / supplier / enquiry actions
Product specifications, trust and fulfilment details
Related sponsored products (one labelled section)
```

No sticky, overlay, pop-up, pre-roll or CTA-adjacent ad units. Layout must reserve responsive space to avoid content shift; labels must be accessible to screen readers and visible without hover.

## H. Advertising database architecture

Add a distinct advertising domain after schema/migration baseline is clean. Names are conceptual and must be checked against metadata before migration:

- `AdCampaign`: campaign owner (`seller_id` xor `brand_account_id`), objective, pricing model, status, schedule, daily/total cap, spent/reserved paise, target category/city, pause/review reasons.
- `AdCreative`: campaign ID, format, headline/body/CTA, canonical target IDs (Product/Catalogue/Seller/Brand campaign), asset reference, review status/version and destination validation.
- `AdPlacement`: controlled placement registry, enabled state, supported formats and per-placement density policy; campaign-placement association is validated against it.
- `AdBudgetLedger` / `AdBillingRecord`: immutable funding, reservation, spend, invoice and reconciliation entries in integer paise. Keep creator fees and affiliate commissions in their existing separate fields/records.
- `AdEvent`: deduplicated impression/click events with campaign/creative/placement, event timestamp, opaque visitor key, click token and minimal anti-abuse metadata. Never store raw private enquiry content or expose visitor identity in reports.
- `AdConversion`: links ad click/campaign to existing `Enquiry`, `ExternalCheckoutReferral`, or canonical `Order`; include evidence/source class (`minuteWay_created`, `supplier_reported`, `signature_verified_supplier_reported`, `provider_verified`) and event time. No conversion from a click alone.
- `AdReview` or an append-only audit history: advertiser/admin, action, reason and timestamp; reuse `AuditLog` for platform actions where suitable, but keep review states queryable.

Use foreign keys/indexes, tenant-scoped ownership checks and idempotency keys. Do not add a duplicate Customer, Product, Catalogue, Enquiry or Order model. Do not infer ROAS unless a verified order value and reliable payment evidence exist.

## I. Proposed API contracts

These are not current APIs. Use existing auth helpers and add routes only after model/ownership behavior is tested.

| Proposed route | Authorization and behavior |
|---|---|
| `GET/POST /api/v1/ads/campaigns`; `GET/PATCH /api/v1/ads/campaigns/{id}` | Seller owner or permitted Brand member; every read/write filters by that tenant. Validate dates, placements, caps, currency, target ownership and status transitions. |
| `POST /api/v1/ads/campaigns/{id}/pause` and `/resume` | Owner can pause; resume only if reviewed, within dates and funded. Never bypass admin approval or budget gates. |
| `POST /api/v1/ads/campaigns/{id}/creatives`; `PATCH /api/v1/ads/creatives/{id}` | Owner-scoped creative creation/update; media/URL validation, review status, no arbitrary open redirects. |
| `GET /api/v1/ads/placements` | Return enabled inventory and accepted formats, not internal moderation data. |
| `GET /api/v1/ads/serve?placement=...` | Public, bounded result count; only approved, funded, active, in-date campaigns with active canonical targets; deterministic/relevance selection; no organic result mutation. |
| `POST /api/v1/ads/events/impression`, `/click` | Public but rate-limited; opaque event/idempotency token, validate served creative and placement, deduplicate, apply bot/repeat controls. A click redirect is first-party and preserves an auditable click ID. |
| `GET /api/v1/ads/analytics` | Owner-only aggregated campaign metrics; distinguish raw and unique/viewable metrics and unverified outcomes. |
| `GET /api/v1/ads/billing/invoices` | Owner-scoped invoices/ledger; payment state displayed honestly. No provider payment collection exists today. |
| `/api/v1/admin/ads/*` | Admin-only advertiser verification, creative/campaign review, placement settings, fraud review, funding reconciliation and suspension. Every mutation writes audit history. |

Integrate conversions only at trusted backend points where existing Enquiry, referral and Order records are created/updated. Do not accept client-supplied “sale” amounts or mark an external referral as paid.

## J. Advertiser and admin workflow

1. Existing Seller/Brand account owner submits campaign and creative using canonical product/catalogue/business IDs.
2. Validate target ownership, active listing, placement eligibility, schedule, privacy-safe targeting and budget caps.
3. Campaign/creative enter `pending_review`; admin approve/reject with reason and audit record.
4. Campaign remains non-serving until budget has an auditable funded/reconciled balance. There is no live gateway for this product yet.
5. Delivery service selects eligible ads into separated slots and issues a signed/opaque click token.
6. Impression/click records deduplicate and update the ledger under the selected billing model; pause immediately at budget/daily limit.
7. Enquiries/referrals/orders are attributed through trusted backend record creation and retain source/evidence status.
8. Advertiser sees aggregates and cost; admin sees moderation, suspicious traffic, billing reconciliation and revenue. No creator/affiliate compensation is included in advertiser ad spend.

## K. Monetization and billing recommendation

- Start with a clearly priced sponsored listing package or CPC for qualified marketplace intent; do not charge CPM until viewability/unique impression measurement is reliable.
- Consider fixed-duration featured supplier placement only as a separate explicitly labelled package.
- Keep campaign budget in integer paise and maintain an immutable ledger. Budget is a cap, not proof of collection.
- Reuse MinuteWay's existing manual/pending payment boundary: create invoice/ledger and manual payment reconciliation only if the product owner approves this launch model. Do not activate delivery on an unpaid or unverified billing state.
- Keep creator fee, affiliate commission, ad spend, platform revenue and any external supplier transaction values separate.
- Only report ROAS when confirmed order value and payment evidence are reliable; otherwise report enquiries, supplier referrals, and supplier-reported versus verified orders separately.
- Google publisher revenue is a distinct, optional product and must never be merged into advertiser campaign spend.

## L. Third-party network feasibility

The current AdSlot is restricted by path allowlisting and off by default, but no code emits `mw:advertising-consent`; no account or ad-unit approval is evidenced. The official policies reviewed prohibit placements in private communications and software applications (except approved WebView cases), prohibit misleading/accidental-click layouts and require distinct ad labels. Eligibility requires original policy-compliant content and site ownership. Therefore:

- Do not enable AdSense through environment configuration alone.
- Confirm with Google/account owner whether the actual MinuteWay host/app and resource pages are eligible and approved.
- Implement a genuine consent-management integration and verify applicable Indian privacy/consent obligations before loading third-party scripts.
- If approval is not obtained, remove or leave the slot disabled; native MinuteWay ads remain an independent system.
- Never share one configuration across seller subdomains without verifying domain ownership/approval and consent.

## M. Privacy, consent and policy checklist

- Contextual city/category/query matching only; no sensitive or inferred audience traits.
- No private CRM, inbox, enquiry content, order notes, addresses or payment data used for ad targeting.
- Clearly disclose paid placement and advertiser identity; separate Sponsored from Verified.
- Use minimal pseudonymous event identifiers, retention limits, deduplication and documented fraud controls.
- Consent and opt-out policy for any non-essential tracking; consult applicable Indian privacy/legal requirements before launch.
- Validate advertiser/product ownership and landing destinations; reject deceptive or unsafe creative.
- Creative and placement approval, complaint/report path, suspension and appeal history.
- User-facing frequency controls/preferences and keyboard/screen-reader labels.
- No third-party ad scripts on private, transactional, authentication or operational routes.
- Advertiser terms define pricing, invalid traffic, refunds, cancellation, delivery shortfall, tax/invoice and conversion evidence.

## N. Tests and production acceptance

Current relevant tests: `backend/tests/test_collaboration.py` covers Brand campaign review, creator workflows and public promotion response; `frontend/src/lib/ads.test.ts` covers AdSlot allowlist/config gates. No tests cover the legacy sponsored toggle/expiry, paid delivery, ad-event deduplication, budget enforcement, attribution, ad analytics or billing.

Acceptance gates for implementation:

1. Migration up/down and schema check on supported SQLite/PostgreSQL targets; do not touch production during test.
2. Tenant isolation: Seller A/Brand A cannot view or mutate another advertiser's campaigns, creatives, billing or analytics; only admin can review/reconcile.
3. Campaign state machine: draft → pending review → approved → funded → active; pause, resume, reject, expire and budget exhaustion behavior.
4. Serve only active eligible campaigns and targets; expired/unfunded/unreviewed ads never appear; organic result order and totals are unchanged.
5. Clearly labelled ad slots, responsive density limits, disabled on all private/transactional/admin routes.
6. Impression/click idempotency, invalid/repeated event handling, rate limits and no raw private data in analytics.
7. Enquiry/referral/order attribution tests using real application paths; clicks/referrals never become confirmed sales.
8. Spend ledger cannot exceed daily/total cap under concurrent requests; billing/reconciliation audit trail and integer-paise math.
9. Admin moderation, suspension and audit history; advertiser reporting agrees with stored events.
10. Frontend component tests for sponsored/organic distinction and responsive layout; full frontend tests/build and backend API tests.
11. Performance budget: bounded ad query, index-backed eligibility filters, no N+1 and no blocking third-party script on first-party placements.
12. Staging evidence for any provider connection; no provider integration is claimed from configuration or docs.

## Phased implementation plan

| Phase | Deliverable | Dependency / exit gate |
|---|---|---|
| 0. Audit | This report and route/feature inventory. | Complete. |
| 1. Native ads foundation | Separate campaign/creative/placement/event/ledger schema, advertiser ownership via existing Seller/Brand identities, permissions, audit and state machine. | Confirm database branch head and migration baseline; validate product billing policy before accepting funds. |
| 2. First-party serving | Public serving endpoint and isolated sponsored placements on `/` and `/discover`; keep organic ranking unchanged; labels and caps. | Approved creative, active canonical target, campaign review and funded-state gate. |
| 3. Measurement and attribution | Deduplicated impressions/clicks; trusted Enquiry/referral/Order attribution and evidence labels. | Existing enquiry/referral/order creation paths and event provenance understood. |
| 4. Advertiser workspace | Seller/Brand campaign and creative CRUD, preview, approval state, pause/resume, aggregate analytics. | API tenancy tests pass before UI exposure. |
| 5. Billing/admin operations | Invoice/ledger, manual reconciliation or explicitly selected gateway, spend caps, admin fraud/moderation and revenue controls. | Product owner approval of pricing, payment collection, cancellation/refund and tax policy; do not activate charging earlier. |
| 6. Additional inventory | Product, supplier, catalogue, offer, creator and seller-owned storefront placements, each separately enabled and tested. | Density, consent, relevance and rights acceptance for each placement. |
| 7. Optional AdSense | Independently approved public-content-only experiment or remove disabled slot. | Google confirms site/account/page eligibility; consent implementation and policy review pass. |
| 8. Production acceptance | Security, performance, accessibility, migration and staging evidence; updated audit. | All acceptance criteria above. |
