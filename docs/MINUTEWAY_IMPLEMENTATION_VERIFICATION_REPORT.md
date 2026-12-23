# MinuteWay Implementation Verification Report

Audit date: 2026-12-23

## Scope and evidence standard

This report audits the repository working tree, not a clean checkout or a deployed environment. The tree contained pre-existing modified and untracked application files before this audit. No application source, business logic, or migrations were changed as part of this audit. The five audit reports are the only requested additions.

Evidence was checked in frontend routes/components, FastAPI routes, SQLAlchemy models, Alembic migrations, and automated tests. A route, screen, schema, or architecture document alone is not treated as proof of end-to-end implementation. Live external-provider connections were not attempted; no production credentials or approval state were supplied for verification.

Status is assigned to the feature at the scope stated in its row. `COMPLETE` means the stated in-product flow has a connected, tested implementation; it does not mean feature parity with a competitor or an unverified external integration.

## Verification commands and results

| Command | Result |
|---|---|
| `cd frontend && npm test` | PASS: 4 test files, 10 tests. This is a small UI/helper suite, not end-to-end browser coverage. |
| `cd frontend && npm run build` | PASS: `tsc --noEmit` and Vite production build succeeded. Vite warns that the main minified JS chunk is about 740 kB, above its 500 kB advisory threshold. |
| `cd backend && .venv/bin/pytest` | PASS: 68 tests in 71.14s. 138 warnings, including short test JWT HMAC keys and Starlette/httpx deprecation. |
| `cd backend && .venv/bin/alembic heads` | PASS: one head reported, `channel001`. |
| `alembic upgrade head` against a temporary SQLite database | PASS: all migrations applied through `channel001`; the temporary database was removed. |
| `alembic upgrade --sql head` | BLOCKED by existing SQLite batch migration reflection; offline SQL generation asks for a live connection or `copy_from`. This does not invalidate the successful live temporary SQLite upgrade. |
| `alembic check` against the fresh migrated SQLite database | FAIL: detects ORM/migration drift. It reports 20 migration-created columns missing from current ORM declarations across `brand_accounts`, `brand_campaigns`, and `creator_profiles`; an `enquiries.status` type mismatch; and index uniqueness/existence differences. No remediation was performed. |

No separate TypeScript command was needed: the production build includes the configured TypeScript check. No real external provider request was made, and passing tests use local fixtures/mocks where provider APIs are involved.

## Marketplace

| Feature | UI | Backend API | Database / migration | External API | Tests | Status |
|---|---|---|---|---|---|---|
| Discovery | `frontend/src/pages/customer/Discover.tsx` | `GET /api/v1/products`, `/sellers`, `/discovery/*` in `backend/app/api/v1/public.py` | `Category`, `Product`, `Seller` in `backend/app/models/entities.py`; initial/B2B migrations | None required | `backend/tests/test_seller_and_discovery.py` | COMPLETE |
| Product catalogue | `frontend/src/pages/customer/Discover.tsx`, `CatalogueDetail.tsx`, `SellerProfile.tsx`; seller CRUD pages in `frontend/src/pages/seller/` | Public product/catalogue/seller routes in `backend/app/api/v1/public.py`; seller CRUD in `backend/app/api/v1/seller_core.py` | One `Product`, `ProductVariant`, `ProductImage`, `Catalogue`, `CatalogueItem` family in `backend/app/models/entities.py` | None required | `backend/tests/test_seller_and_discovery.py`, `backend/tests/test_seller_website.py` | COMPLETE |
| Basket and enquiry submission | `frontend/src/pages/customer/Basket.tsx`; basket state in `frontend/src/lib/basket.tsx` | `POST /api/v1/enquiries` splits per seller in `backend/app/api/v1/enquiries.py` | `Enquiry`, `EnquiryItem`, `EnquiryEvent` | None; this is enquiry submission, not payment | `backend/tests/test_enquiries.py`, `frontend/src/lib/basket.test.ts` | COMPLETE |
| Marketplace checkout | Marketplace basket explicitly says enquiry-only; no payment checkout page | No marketplace order-placement endpoint | No marketplace checkout transaction model | None | Regression behavior covered by enquiry tests | NOT IMPLEMENTED |
| Marketplace payment | UI explicitly states MinuteWay does not collect marketplace payment | No payment-gateway collection endpoint | No platform payment transaction/escrow model | No gateway | No gateway tests | NOT IMPLEMENTED |
| Customer order history | `frontend/src/pages/customer/MyOrders.tsx` | `GET /api/v1/account/orders` in `backend/app/api/v1/commerce_public.py` | Reads `Order`/`OrderItem` in `backend/app/models/entities.py`; external supplier order only after supplier event | No marketplace payment provider | `backend/tests/test_commerce.py`, `backend/tests/test_external_orders.py` | PARTIAL |

## Seller Workspace

| Feature | UI | Backend API | Database / migration | External API | Tests | Status |
|---|---|---|---|---|---|---|
| Overview | `frontend/src/pages/seller/Dashboard.tsx` | `GET /api/v1/seller/analytics`, enquiries and notifications in `backend/app/api/v1/seller_core.py` and `seller_enquiries.py` | Products, enquiries, sellers in `backend/app/models/entities.py` | None | `backend/tests/test_seller_and_discovery.py` | COMPLETE |
| Inbox and CRM | `frontend/src/pages/seller/Crm.tsx`, `Enquiries.tsx`, `EnquiryDetail.tsx` | `/seller/enquiries/*`, `/seller/crm/*`, Instagram inbox routes | Enquiries/messages/events; CRM customer/follow-up/channel models; `crm001`, `channel001` | Instagram integration is credential-dependent; WhatsApp remains click-to-chat | `backend/tests/test_enquiries.py`, `backend/tests/test_integrations.py` | PARTIAL |
| Customers and leads | CRM page and `frontend/src/pages/seller/Integrations.tsx` | `/seller/crm/customers*`, `/seller/integration-leads*`, `/integrations/v1/leads` | `CrmCustomer`, `IntegrationLead`, `CrmFollowUp`; `crm001` | Generic inbound API only; no Zoho/WATI/Interakt/Zoko connector | `backend/tests/test_integrations.py` | PARTIAL |
| Brand Studio entry | Seller navigation in `frontend/src/components/Layout.tsx` links into Brand workspace | Existing `/brand/*` APIs in `backend/app/api/v1/collaboration.py` | `BrandAccount` optionally links to `Seller` in `backend/app/models/entities.py` | No Meta Marketing API | `backend/tests/test_collaboration.py` | PARTIAL |
| Products and catalogue | `frontend/src/pages/seller/Products.tsx`, `ProductEditor.tsx`, `Catalogues.tsx`, `Inventory.tsx` | `/seller/products*`, `/seller/catalogues*`, `/seller/inventory*` in `backend/app/api/v1/seller_core.py` and `seller_commerce.py` | Shared `Product` and `Catalogue` entities in `backend/app/models/entities.py` | No vendor sync for Shopify; generic seller push-sync API exists in `backend/app/api/v1/integrations_api.py` | `backend/tests/test_seller_and_discovery.py`, `backend/tests/test_commerce.py` | COMPLETE |
| Orders | `frontend/src/pages/seller/Orders.tsx` | `/seller/orders*`, invoice/export APIs | One `Order`, `OrderItem`, `OrderEvent`; commerce migrations | No gateway or carrier adapter | `backend/tests/test_commerce.py`, `backend/tests/test_external_orders.py` | PARTIAL |
| Shipping and fulfilment | Order form exposes manual status, courier, tracking fields and package-photo upload | Seller order patch/photo APIs | `Order`, `OrderEvent`, `InventoryMovement`, `Order.package_photos` | No Shiprocket or Unicommerce calls | `backend/tests/test_commerce.py` | PARTIAL |
| Marketing and campaigns | `frontend/src/pages/seller/BrandCollaboration.tsx` links to campaign and creator collaboration workspaces | `/brand/campaigns/*` and collaboration routes in `backend/app/api/v1/collaboration.py` | Brand campaign/collaboration/deliverable records in `backend/app/models/entities.py` | No Meta ad delivery | `backend/tests/test_collaboration.py` | PARTIAL |
| AI Business Assistant | CRM page calls the API | `POST /api/v1/seller/crm/ai/query` | Uses current seller-owned products, enquiries and orders; query audit log | No LLM/provider integration | `backend/tests/test_integrations.py` | PARTIAL |
| Analytics | `frontend/src/pages/seller/Analytics.tsx` | `/seller/analytics`, `/seller/website/analytics` | Real product, enquiry, visit, order records | None | `backend/tests/test_seller_and_discovery.py`, `backend/tests/test_commerce.py` | COMPLETE |
| Integrations | `frontend/src/pages/seller/Integrations.tsx` | API keys, product sync, lead ingest, webhooks, WhatsApp connection | Integration connection/map/lead, webhook and API-key models | Generic push API and signed webhook delivery; no direct listed vendor adapter | `backend/tests/test_integrations.py` | PARTIAL |
| Settings and profile | `frontend/src/pages/seller/Profile.tsx`, `Verification.tsx`, `Website.tsx` | `/seller/profile`, `/seller/verification`, `/seller/website` | `Seller`, `VerificationRequest`, `SellerWebsite` | None required | `backend/tests/test_admin_trust_apps.py`, `backend/tests/test_seller_website.py` | COMPLETE |

## Brand Studio

| Feature | UI | Backend API | Database / migration | External API | Tests | Status |
|---|---|---|---|---|---|---|
| Brand account and profile | `frontend/src/pages/brand/Auth.tsx`, `Onboarding.tsx` | `/brand/accounts*` | `BrandAccount`; brand identity migrations | None | `backend/tests/test_brand_creator_auth.py` | PARTIAL |
| Brand team/members | `frontend/src/pages/brand/Team.tsx` | `/brand/accounts/{id}/members*`, invitations in `backend/app/api/v1/collaboration.py` | `BrandMembership` and `brand_memberships` in `backend/app/models/entities.py` and `backend/alembic/versions/collab001_brand_creator_collaboration.py` | None | No focused member-endpoint test found in `backend/tests/test_collaboration.py` or `test_brand_creator_auth.py` | PARTIAL |
| Storefront linkage | Campaign destination selector in `frontend/src/pages/brand/Studio.tsx`; connected seller view/link action in `frontend/src/pages/seller/BrandCollaboration.tsx` | `/brand/stores`, `/brand/accounts/link-seller` in `backend/app/api/v1/collaboration.py` | Reuses `Seller`, `SellerWebsite` in `backend/app/models/entities.py` | None | `backend/tests/test_collaboration.py`; no independent storefront-link test | PARTIAL |
| Shared product catalogue | `frontend/src/pages/brand/Studio.tsx` catalogue view | `/brand/products` in `backend/app/api/v1/collaboration.py` reads seller products | Reuses canonical `Product` in `backend/app/models/entities.py`; no BrandProduct table | None | `backend/tests/test_collaboration.py` | PARTIAL |
| Creative Studio | `frontend/src/pages/brand/Studio.tsx` displays creator deliverables and links content | Collaboration/deliverable APIs in `backend/app/api/v1/collaboration.py` | `CollaborationDeliverable` in `backend/app/models/entities.py` | No ad network publishing | `backend/tests/test_collaboration.py` | PARTIAL |
| Media Library | Studio route renders unavailable-dependency view | No Brand media-library API | No Brand asset-library model | None | Route-list UI test only | UI ONLY |
| Campaign Manager | `Studio.tsx` campaign list/editor/actions | `/brand/campaigns*`, activate/pause, admin review | `BrandCampaign`; campaign migration | No Meta campaign/ad-set/ad calls | `backend/tests/test_collaboration.py`, `frontend/src/pages/brand/Studio.test.ts` | PARTIAL |
| Creator marketplace | `frontend/src/pages/brand/CreatorDiscovery.tsx` | `/brand/creators`, shortlist, invitations; creator APIs | `CreatorProfile`, shortlist, `Collaboration` | Creator profile OAuth may call Instagram for connected metrics | `backend/tests/test_collaboration.py`, `backend/tests/test_creator_social.py` | PARTIAL |
| Partnerships | Brand/creator collaboration screens | Application, invitation, agreement, deliverable and review routes | `Collaboration`, `CollaborationDeliverable` | Payment fields are records, not payment processing | `backend/tests/test_collaboration.py` | PARTIAL |
| Promotions | `StudioPromotions` and seller collaboration UI | `/brand/promotions`, public promotion routes | `ApprovedPromotion`, deliverables | MinuteWay in-app placement only | `backend/tests/test_collaboration.py` | PARTIAL |
| Audience Insights | `StudioAudiences` shows campaign targeting metadata; creator analytics screen uses consented insights | `/brand/creators/{id}/analytics`; campaign targeting fields | Brand campaign target metadata, creator metric snapshots/consent | Meta Instagram insights when authorized | `backend/tests/test_collaboration.py`, `backend/tests/test_creator_social.py` | PARTIAL |
| Brand analytics | `frontend/src/pages/brand/Dashboard.tsx` labels API counts and unavailable delivery metrics | `/brand/analytics` returns counts for campaigns/collaborations/deliverables | Brand campaigns/collaborations | No ad delivery/attribution network | `backend/tests/test_collaboration.py` | PARTIAL |
| Meta Business / Marketing integration | Some explanatory Brand route screens; no ad-account connect flow | No Meta Marketing API campaign endpoints | No external ad account/token/ad-set/ad models | Meta Marketing API not wired | No Marketing API tests | NOT IMPLEMENTED |
| Instagram creator-account connection | Creator Social UI; not the Brand ad integrations flow | `/creator/social/instagram/*` and `creator_social_oauth.py` | Creator social connection, OAuth state and metric snapshots | Instagram OAuth/Graph requests in source; live account was not tested | `backend/tests/test_creator_social.py` | BLOCKED BY CREDENTIALS |
| Advertised placeholder routes | Ads, ad groups, experiments, billing, Brand integrations/developer routes show unavailable UI | No corresponding operational APIs for these functions | No delivery, billing or experiment entities | None | `frontend/src/pages/brand/Studio.test.ts` checks route list only | UI ONLY |

## CRM

| Feature | UI | Backend API | Database / migration | External API | Tests | Status |
|---|---|---|---|---|---|---|
| Unified Inbox | Enquiries plus an Instagram panel in `seller/Crm.tsx`; not one unified channel view | Seller enquiry and Instagram inbox routes | `EnquiryMessage`, `ChannelConversation`, `ChannelMessage` | Instagram only; WhatsApp click-to-chat; Facebook disabled | `backend/tests/test_integrations.py`, `backend/tests/test_enquiries.py` | PARTIAL |
| Customer 360 | CRM customer detail view and relationship counts | `/seller/crm/customers/{id}` | `CrmCustomer` linked/matched to enquiries/orders | None | `backend/tests/test_integrations.py` | PARTIAL |
| Identity matching | CRM records can be matched on user ID, normalized email, or phone | Internal matching/sync in `seller_crm.py` | Seller-scoped `CrmCustomer` with optional source user and lead | No third-party identity resolution | `backend/tests/test_integrations.py` | PARTIAL |
| Leads and pipeline | CRM list/status controls and integration leads | CRM customer and integration-lead routes | `CrmCustomer.lead_status`, `IntegrationLead.status` | Generic API ingestion only | `backend/tests/test_integrations.py` | PARTIAL |
| Conversations | Marketplace enquiry thread and Instagram messages | Enquiry message APIs; `/seller/crm/instagram/*` | Enquiry messages/events plus Instagram channel tables | No WhatsApp/Facebook ingestion | `backend/tests/test_enquiries.py`, `backend/tests/test_integrations.py` | PARTIAL |
| Follow-ups | CRM follow-up create/list/complete UI | `/seller/crm/follow-ups*` | `CrmFollowUp`, `crm_follow_ups`; `crm001` | No reminder delivery/scheduler | `backend/tests/test_integrations.py` | PARTIAL |
| Quotations | Enquiry detail and buyer requirement responses display quote data | Seller quote routes and requirement quote routes; buyer receives quote in detail payload | `Quotation`, `QuotationItem`, `RequirementQuote` | None | `backend/tests/test_enquiries.py`, `backend/tests/test_requirements.py` | PARTIAL |
| Enquiry-to-Order | Enquiry handoff button flows to seller website checkout | Single-use handoff API and site order API | `EnquiryHandoff` links `Enquiry` to `Order` | No payment capture | `backend/tests/test_commerce.py` | PARTIAL |
| Customer support cases | No support case/ticket UI or endpoint | None | No support-case model | None | No support-case tests | NOT IMPLEMENTED |
| AI Sales Assistant | CRM UI sends question and displays answer/sources | Seller-scoped read-only keyword/data query | Existing seller data; audit log | No AI service | `backend/tests/test_integrations.py` | PARTIAL |

## Commerce

| Feature | UI | Backend API | Database / migration | External API | Tests | Status |
|---|---|---|---|---|---|---|
| Central Order model | Seller orders and customer tracking | Seller, public order, account order, and external event routes | One `Order`/`OrderItem` table family | None required for internal source flows | Commerce and external-order tests | COMPLETE |
| Marketplace order source | Marketplace basket is enquiry-only | No marketplace order creator | No marketplace orders created | None | Enquiry-only tests | NOT IMPLEMENTED |
| Seller website order source | Website cart and checkout | `/public/sites/{slug}/orders` | `Order.source="website"` | None; payment handled by seller | `backend/tests/test_commerce.py` | COMPLETE |
| Handoff/external order sources | Tracking, order list and seller order screens | Enquiry handoff; supplier event ingestion | Same `Order` model plus `ExternalCheckoutReferral`/`ExternalOrderEvent` | Supplier must call MinuteWay event API | `backend/tests/test_commerce.py`, `backend/tests/test_external_orders.py` | COMPLETE |
| WhatsApp/Instagram/Facebook attribution | Website checkout can carry extension attribution; no channel checkout frontends | Attribution JSON is set by checkout/handoff; no channel-specific order creators | `Order.attribution`; commerce attribution migration | No direct channel-order adapter | Limited attribution tests; no full channel integration test | PARTIAL |
| Payment integration | Manual payment state is shown and seller-editable | Payment state updated through seller order API; no collection API | `Order.payment_status`, `payment_method` | No Razorpay/UPI gateway integration | Commerce tests cover manual/COD state only | NOT IMPLEMENTED |
| Inventory synchronization | Seller inventory UI; checkout stock checks | Seller inventory adjustment and website order deductions/restores | `Product`, `InventoryMovement` | No Shopify/WooCommerce/Unicommerce/Shiprocket inventory connector | `backend/tests/test_commerce.py` | PARTIAL |
| Order events | Order status and history views | Order events emitted by checkout/status updates | `OrderEvent` and event indexes | None required | `backend/tests/test_commerce.py` | COMPLETE |
| Shipping and tracking | Seller manually sets courier/tracking; tracking UI | Seller order update and public token tracking | Courier/tracking fields on `Order` | No carrier API | `backend/tests/test_commerce.py` | PARTIAL |
| Returns and refunds | Seller can set returned/cancelled and payment state | Status update restores tracked stock; return marks payment status refunded | Same `Order`, events and inventory movements | No refund transaction or payment-provider refund call | `backend/tests/test_commerce.py` | PARTIAL |

## MinuteWay Trust

| Feature | UI | Backend API | Database / migration | External API | Tests | Status |
|---|---|---|---|---|---|---|
| Product identity | Public product trust page/QR | Product identity synchronization and public verification APIs | Append-only `TrustRecord` identity events | None | `backend/tests/test_marketplace_trust_apps.py` | COMPLETE |
| Package identity | No package-specific identity screen | None | No package identity entity | None | None | NOT IMPLEMENTED |
| Packing evidence | Seller can upload order package photos; tracking shows them | `/seller/orders/{id}/package-photos` | `Order.package_photos` | None | Commerce tests cover photos/tracking | PARTIAL |
| Photos and videos | Package-ready photos only; no evidence-video flow | Image upload path; no video-evidence endpoint | JSON photo paths on order | None | Package-photo test coverage | PARTIAL |
| Weight evidence | No UI/API/model | None | None | None | None | NOT IMPLEMENTED |
| Seal events | No UI/API/model | None | None | None | None | NOT IMPLEMENTED |
| Courier custody | Manual courier/tracking fields | No custody scan or carrier webhook route | Order tracking fields only | No carrier API | None for custody | NOT IMPLEMENTED |
| Delivery evidence | Seller can manually mark delivered; public tracking reflects status | Seller order patch creates order/trust events | `OrderEvent`, `TrustRecord` | No carrier-confirmed delivery | Commerce tests verify seller-updated status | PARTIAL |
| Customer verification | Optional app adds seller-entered handover code | Seller verifies order code | Order verification fields, trust/order events | None | `backend/tests/test_marketplace_trust_apps.py` | PARTIAL |

`TrustRecord` is an application audit/verification ledger. The existence of a “verified” record does not establish physical authenticity, package custody, or carrier-confirmed delivery.

## AI Intelligence

| Feature | UI | Backend API | Database / migration | External API | Tests | Status |
|---|---|---|---|---|---|---|
| AI Sales Assistant | CRM page question panel | `POST /seller/crm/ai/query` returns data-derived counts | Existing seller records and audit log | No model/provider call | `backend/tests/test_integrations.py` | PARTIAL |
| AI Customer Support | None | None | None | None | None | NOT IMPLEMENTED |
| AI Marketing Assistant | None | None | Campaign records do not provide an AI assistant | No LLM/marketing provider | None | NOT IMPLEMENTED |
| AI Campaign Analyst | Brand dashboard reports only existing workflow counts | `/brand/analytics` is aggregation, not AI analysis | Brand campaign/collaboration records | No Meta Insights/ad data | Collaboration tests cover counts, not AI | NOT IMPLEMENTED |
| AI Product Assistant | Product pages may offer deterministic contextual actions, but no AI assistant UI/API exists | Product data APIs only; no AI product-assistant endpoint | Product/seller fields only | No LLM | No AI product-assistant test | NOT IMPLEMENTED |
| AI Order Assistant | None | No order assistant API | Order records exist | None | None | NOT IMPLEMENTED |
| AI Business Analyst | Same read-only seller CRM query can answer a small keyword-triggered set of questions | `/seller/crm/ai/query` | Products, enquiries, orders | No LLM | `backend/tests/test_integrations.py` | PARTIAL |
| Permission-controlled AI actions | Endpoint is authenticated and seller-scoped; it exposes no write tools | Current seller dependency and seller filters | Existing tenant-owned records | No external agent tools | Seller-scoped tests | PARTIAL |
| Human approval and audit | No autonomous write; response says approval is required; query audited | Audit log records question and sources | `AuditLog` | None | AI query test | PARTIAL |

## Current boundaries and unverified items

- The existing product boundary is deliberate: MinuteWay marketplace discovery creates enquiries, while seller storefront checkout can create orders. No marketplace payment or platform escrow is present.
- External checkout starts as a referral; supplier order/payment state is reported by an external API key caller. A redirect is not treated as payment.
- `frontend/src/pages/brand/Studio.tsx` explicitly identifies unavailable ad delivery, media-library, custom-audience, experiment, billing, and integration APIs.
- Seller Instagram inbox source code includes token validation, encrypted token storage, signed webhook verification, message ingestion, and send calls. Local tests verify signed payload handling with fixtures; actual account credentials, Meta app review/permissions, and live send/receive were not tested. Runtime provider state is therefore not verified.
- The `.env.example` contains empty Meta application/token-key/webhook settings. This is example configuration, not proof about any deployment environment.
- No screenshot or live-app walkthrough was produced during this audit.
- `backend/tests/` has broad API coverage but the frontend suite is limited to basket helpers, ads helpers, CRM route constants, and Brand Studio route constants. It is not a browser-level end-to-end suite.
