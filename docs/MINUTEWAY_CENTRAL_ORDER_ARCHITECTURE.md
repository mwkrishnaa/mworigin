# MinuteWay Central Order Architecture

All forward-order sources currently converge on `Order` and `OrderItem`.

## Current implementation

The existing `source` values include:

- `website`
- `handoff`
- `external`

The existing order lifecycle contains pending, confirmed, packed, shipped, delivered, cancelled and returned states.

The same order record also stores:

- seller and website
- optional enquiry and customer
- customer and shipping snapshots
- payment state and method
- tracking and courier fields
- package photos
- order events
- trust evidence

## Required normalization

The channel-attribution schema should support:

- `marketplace`
- `website`
- `whatsapp`
- `instagram`
- `facebook`
- `direct`
- `external`
- `handoff`

## Implemented repository foundations

- Central `Order` and `OrderItem` records remain the source of truth.
- Website, handoff and external checkout orders share one order table.
- Order records now include attribution JSON and an optional idempotency key.
- Existing place-order duplicate handling returns the existing order for a repeated idempotency key.
- Seller order APIs accept source filtering and website attribution.

Marketplace checkout is not yet implemented as an order. It currently creates per-seller enquiries.

## Required controls

- One order creation service for every channel
- Idempotency key or external-reference uniqueness
- Product and price snapshots
- Stock reservation/lock during order creation
- Channel and campaign attribution
- Signed webhook processing
- One order event stream for fulfilment and tracking
