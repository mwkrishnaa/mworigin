# MinuteWay Unified Implementation Roadmap

## Phase 0: Reference architecture

Completed:

- Repository component mapping
- Competitor reference documentation
- Existing domain source-of-truth identification

## Phase 1: Unified Seller Workspace

In progress:

- Overview
- Inbox and CRM entry
- Customers and leads
- Brand Studio entry
- Products and catalogue
- Central orders
- Shipping and fulfilment
- Marketing and campaigns
- AI assistant dependency state
- Analytics
- Integrations
- Settings

Existing Marketplace, Brand and Seller routes remain available. New Seller routes link to existing working modules.

## Phase 2: CRM foundation

Reuse:

- `Enquiry`
- `EnquiryMessage`
- `EnquiryEvent`
- `Quotation`
- `IntegrationLead`
- `User`
- `Order`

Build next:

- Explicit customer identity links
- Customer 360 query service
- Pipeline and follow-up tasks
- Unified conversation records
- Enquiry-to-order conversion
- Support and return cases

Phase 2 foundation implementation status:

- Added seller-scoped CRM customer identity records
- Added explicit customer status updates
- Added CRM follow-up scheduling and completion
- Added Customer 360 enquiry, quotation and order counts
- Added integration-lead synchronization into CRM customer records

## Later phases

- Central marketplace checkout
- Channel source normalization
- Fulfilment provider adapters
- Social and WhatsApp conversation ingestion
- AI assistant grounded tools
- Marketing attribution and real analytics
- Webhook outbox and retry processing
