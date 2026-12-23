# MinuteWay Duplicate Architecture Audit

Audit date: 2026-12-23

No destructive refactoring was performed. Findings are based on current SQLAlchemy models, API route behavior and migration declarations.

## Entity source-of-truth findings

| Domain | Current source(s) | Duplication assessment | Reuse/consolidation recommendation |
|---|---|---|---|
| Product | One `Product` table, with `ProductVariant`, `ProductImage`, `Catalogue`, `CatalogueItem`; brand catalogue reads seller-owned products when a Brand account is linked | No duplicate product or BrandProduct table identified | Keep `Product` canonical. Continue to link Brand campaigns to existing product IDs. |
| Catalogue | `Catalogue`/`CatalogueItem`; Brand Studio lists linked seller products | No second product catalogue model identified | Keep seller catalogue source-of-truth. If Brand needs curated sets, model a reference/selection over product IDs, not copied product rows. |
| Order | One `Order`, `OrderItem`, `OrderEvent`; website, handoff and external supplier events converge here | No duplicate order table identified | Keep one order source. Preserve `ExternalCheckoutReferral` as a referral lifecycle, not another completed-order ledger. |
| Customer identity | `User` represents an authenticated person; `CrmCustomer` is seller-scoped CRM identity; enquiries/orders/integration leads contain contact snapshots | Not exact duplicate entities, but contact data is repeated across CRM, enquiry, lead and order records. CRM matching copies or matches using user ID/email/phone and may drift as source data changes. | Keep user identity separate from business identity and CRM relationship identity. Document field provenance/consent and matching rules; prefer references to source records and snapshots only where commercial history requires them. |
| Seller vs Brand | `Seller` is seller commerce/profile identity. `BrandAccount` is campaign/creator workspace identity and may optionally link one seller; both contain overlapping business labels/type/location/website information. | Separate models with intentional different workflows, but the overlap can create inconsistent business profile data. `link-seller` is the current bridge, not a shared identity layer. | Do not merge tables blindly. Consider one Business identity with Seller/Brand role profiles after backfill/ownership and permission design; preserve existing Brand memberships and campaign IDs. |
| CRM vs Enquiry | `CrmCustomer` is a seller-specific index/aggregation; `Enquiry` remains an independent seller-specific transaction/conversation with messages/events and quotations. CRM detail joins by customer user ID/email/phone and reports counts. | Not a duplicate operation: CRM identity does not replace enquiry or quote source-of-truth. Relationship linkage is inferred/matched rather than represented as a first-class relationship timeline. | Keep enquiry/quotation history canonical. Add explicit join/event references for Customer 360 only after identity matching policy is defined. |
| Quotation vs requirement quote | `Quotation` is attached to an enquiry; `RequirementQuote` is attached to a public requirement | Two quote schemas reflect distinct flows, but duplicate commercial-field structure may lead to divergent lifecycle behavior | Preserve each flow now. Extract a shared quotation value schema/service only if tests prove semantics align; do not collapse without migration/backfill plan. |
| Website vs seller profile | `SellerWebsite` is a separate published store configuration attached one-to-one to seller; seller public profile is at `/sellers/{slug}` | Separate profile/storefront concepts are intentional, not duplicate product or order systems | Maintain explicit publish/accept-order boundaries. Do not make seller profile publication imply storefront publication. |
| External order events vs order events | `ExternalOrderEvent` records supplier callback payload/idempotency; `OrderEvent` records internal order timeline once a referral creates an order | Different purpose, linked through referral/order; not a second order system | Retain raw supplier-event audit for deduplication, and project accepted events into the canonical `Order`/`OrderEvent`. |
| Trust records vs order events | `TrustRecord` is an append-only public trust ledger; `OrderEvent` is internal operational order history | Similar event concepts but different visibility/provenance use | Keep separate unless a proven common event envelope is introduced; never expose raw private evidence merely because a trust record exists. |

## Duplicate API and workflow review

- No second product CRUD or order-creation system was found. Public seller-site orders and external supplier callbacks ultimately use the same `Order`.
- Public product/seller/catalogue reads and seller-private CRUD have different access purposes; they are not duplicate APIs.
- Seller website orders and `/seller/orders` expose the same seller-owned order data for different workspace surfaces; they are intended shared consumers.
- Marketplace enquiry basket and seller website checkout are intentionally different operations. One creates enquiries; the other creates seller website orders.
- `/integrations/v1/products/sync` is a generic inbound push API. It should not be described as Shopify/WooCommerce-specific merely because the UI has a WooCommerce option or a connection record.
- No direct Zoho, WATI, Interakt, Zoko, Shiprocket or Unicommerce API implementation was identified.
- `Order.source` is stored as a free string rather than a constrained enum. Audited code uses `website`, `handoff`, and `external`; channel architecture documentation proposes additional values that are not established as live order producers. Normalize and validate before adding producers.
- No duplicate route was confirmed to implement the same business mutation with independent persistence. A complete request/response semantic diff across every route was not performed.

## Potentially dormant or divergent schema

The migration/model comparison found concrete drift:

- The `brandcreator006` migration adds six profile columns to `brand_accounts`, five target/deliverable columns to `brand_campaigns`, and nine profile columns to `creator_profiles`. The latest ORM declarations do not include those 20 columns.
- Alembic also reports an `enquiries.status` type mismatch and index existence/uniqueness differences.
- A successful migration upgrade followed by failed `alembic check` means migration execution itself worked on fresh SQLite, but the ORM metadata does not match that migrated schema.
- No evidence in this audit proves that the database columns are safe to remove. They may be required by existing data/UI paths, especially where models have been reduced in the current dirty tree. Do not generate a destructive migration from the check output alone.
- The models include `SellerAppProfile`, `OAuthClient`, and additional app/trust/creator structures; source contains API/service consumers for many models. A full table-by-table runtime liveness proof was not performed, so no table is declared safely unused here.

## Guardrails for future consolidation

1. Preserve one `Product` and one `Order` source of truth.
2. Keep user identity, business identity, seller CRM identity and transaction snapshots conceptually separate.
3. Keep Brand membership permissions isolated until seller workspace membership authorization is explicitly designed and tested.
4. Build a migration inventory before changing overlapping `Seller`/`BrandAccount` fields.
5. Resolve migration/ORM drift before considering column removal.
6. Maintain seller scoping on all CRM data and test cross-seller access for notes, follow-ups, channel conversations and timeline aggregation.
