# MinuteWay Reference Architecture

MinuteWay is a modular monolith with these connected experiences:

- **Marketplace**: discovery, enquiry, checkout and customer order tracking.
- **Brand Studio**: brand identity, storefront, products, campaigns and creator partnerships.
- **Seller Workspace**: CRM, fulfilment, inventory, analytics, integrations and settings.

## Domain boundaries

| Domain | Existing source of truth | Key records |
|---|---|---|
| Identity | Existing user and seller records | `User`, `Seller`, `BrandAccount`, memberships |
| Products | Shared seller catalogue | `Product`, variants, images, catalogues |
| Storefront | One website per seller | `SellerWebsite`, visits and reviews |
| CRM | Existing enquiry and integration records | `Enquiry`, `EnquiryMessage`, `EnquiryEvent`, `Quotation`, `IntegrationLead` |
| Commerce | Existing central order domain | `Order`, `OrderItem`, `OrderEvent`, `InventoryMovement` |
| Trust | Existing trust ledger | Trust records, product identities and warranty records |
| Marketing | Existing collaboration domain | Campaigns, collaborations, approved promotions |

## Rules

1. Brand Studio reuses Seller products and Seller website records.
2. Marketplace, website, social and external checkout orders use the central `Order` domain.
3. Seller ownership is enforced for every seller query.
4. Channel attribution is retained on the enquiry or order source field.
5. Customer matching is explicit and verified; no automatic merge based on name.
6. AI actions require authorized data, source grounding and human approval for sensitive actions.
7. Webhooks and external events must be idempotent and signature verified.
