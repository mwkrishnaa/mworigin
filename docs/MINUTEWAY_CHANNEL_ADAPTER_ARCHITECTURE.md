# MinuteWay Channel Adapter Architecture

## Implemented

- Seller Website checkout and order tracking
- External supplier checkout referral events
- Integration API product sync and lead ingestion
- WhatsApp click-to-chat handoff
- Webhook registration, signing and delivery history
- Channel capability reporting for the Seller workspace

## Capability states

The channel API reports live capability rather than assuming provider access:

- Marketplace: enquiry and order-history operations
- Seller Website: checkout, order and tracking
- WhatsApp: click-to-chat or not configured
- Instagram: unavailable until provider credentials and messaging permissions exist
- Facebook: unavailable until provider credentials and messaging permissions exist

## Required adapter contract

Each future provider adapter should define:

- Authentication and OAuth refresh
- Webhook signature verification
- Message ingestion
- Message sending
- Media support
- Idempotency
- Rate limits
- Permission and provider status
- Central CRM customer matching
- Central Order attribution
