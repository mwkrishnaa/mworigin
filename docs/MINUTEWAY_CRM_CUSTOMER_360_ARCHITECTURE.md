# MinuteWay CRM and Customer 360 Architecture

## Existing sources reused

Customer 360 now links existing records without creating a second customer or order source:

- `User` accounts for authenticated customers
- `Enquiry` and `EnquiryMessage` for marketplace conversations
- `Quotation` and `QuotationItem` for commercial offers
- `IntegrationLead` for ingested external leads
- `Order` and `OrderItem` for website, handoff and external checkout activity

## CRM customer identity

The `crm_customers` table is a seller-scoped identity aggregation record. A customer is matched by:

1. Existing `customer_user_id`
2. Existing normalized email
3. Existing normalized phone

Name-only matches are not used. Explicit `merged_into_id` support is reserved for seller-reviewed merges.

## Customer pipeline

Supported CRM lead states are:

- `new`
- `contacted`
- `qualified`
- `interested`
- `converted`
- `lost`
- `spam`

Integration lead states remain compatible with the existing API.

## Follow-ups

The `crm_follow_ups` table stores seller-owned tasks with:

- customer identity
- optional enquiry or order attribution
- title and note
- due date
- assigned seller user
- pending/completed status
- completion timestamp

## API surface

- `GET /api/v1/seller/crm/customers`
- `PATCH /api/v1/seller/crm/customers/{customer_id}`
- `GET /api/v1/seller/crm/customers/{customer_id}`
- `GET /api/v1/seller/crm/follow-ups`
- `POST /api/v1/seller/crm/follow-ups`
- `POST /api/v1/seller/crm/follow-ups/{follow_up_id}/complete`
- `GET /api/v1/seller/crm/instagram/connection`
- `POST /api/v1/seller/crm/instagram/connection`
- `GET /api/v1/seller/crm/instagram/conversations`
- `POST /api/v1/seller/crm/instagram/conversations/{conversation_id}/messages`
- `GET|POST /api/v1/public/webhooks/instagram`

## Instagram inbox

Instagram webhook messages are signature-verified and de-duplicated by `provider_message_id`.
Inbound sender identities are linked to seller-scoped CRM channel identities and customers.
Outbound replies use the configured Instagram account and Graph API access token.

## Still unavailable

- Live Meta inbox credentials and webhook approval are external prerequisites
- WhatsApp and Facebook conversation ingestion
- Automatic customer merge across unverified identities
- Conversation assignment and team routing
- Follow-up notifications and background scheduling
- Complaints and support cases
- AI-generated CRM actions
