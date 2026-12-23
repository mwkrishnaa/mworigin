# MinuteWay Competitor Technical Reference

This document records verified public engineering patterns used as references. It does not claim access to competitor source code or private implementation details.

| Reference | Public documentation | Verified pattern | MinuteWay adaptation | Status |
|---|---|---|---|---|
| Meta Marketing / Business | `https://developers.facebook.com/documentation/ads-commerce/marketing-api/` | Campaign/ad set/ad hierarchy, insights, permissions and OAuth | Brand Studio campaign hierarchy and optional authorized insights | Partial |
| Meta WhatsApp / Instagram | Meta developer business-messaging documentation | Business accounts, webhooks, messaging, templates and permissions | Channel adapter and unified inbox work is pending | Partial adapter groundwork |
| Shopify | `https://shopify.dev/docs/apps/build/apis` | Modular product, inventory, checkout, order and webhook domains | Shared Product and central Order models | Existing foundations |
| Zoho CRM | `https://www.zoho.com/crm/developer/api.html` | Leads, contacts, accounts, deals, activities and follow-ups | CRM entities are derived from existing Enquiry and IntegrationLead records | Partial |
| WATI / WABA | Public WATI and Meta documentation | Team inbox, conversation state, templates and webhook status events | WhatsApp Cloud click-to-chat exists; Cloud conversation ingestion is pending | Partial |
| Shiprocket | `https://apidocs.shiprocket.in/` | Shipment, AWB, courier, tracking and return synchronization | Existing shipping fields and package evidence need a provider adapter | Partial |
| Unicommerce | Public Uniware documentation | Consolidated orders, inventory and forward/reverse fulfilment | Central Order and InventoryMovement models are reused | Partial |

## Engineering adaptations

MinuteWay keeps a modular monolith and reuses SQLAlchemy, FastAPI, Alembic and React/Vite. Competitor patterns are adapted as domain boundaries, not copied as proprietary UI or implementation.

No metrics or integrations are reported as live unless real API/configuration and tests verify them.
