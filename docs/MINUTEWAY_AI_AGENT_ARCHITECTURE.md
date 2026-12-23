# MinuteWay AI Agent Architecture

The first business assistant implementation is grounded and read-only.

## Implemented agent

`POST /api/v1/seller/crm/ai/query`

The assistant currently answers questions using authorized seller-owned data:

- Product and catalogue counts
- Low-stock tracked products
- Enquiry counts
- Open enquiry counts
- Order counts
- Recorded order value

The endpoint never returns or fabricates campaign, payment or accounting metrics it cannot prove.

## Safety controls

- Seller ownership is required.
- Questions are audited.
- No write tools are exposed.
- The response identifies source record types and counts.
- Sensitive actions require separate human-approved workflows.

## Future agents

Customer support, marketing, campaign analysis, order operations and fulfilment agents require dedicated tools, approval gates and provider credentials. They must not issue writes through the same unrestricted chat surface.
