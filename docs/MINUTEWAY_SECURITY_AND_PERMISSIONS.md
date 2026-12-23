# MinuteWay Security and Permissions

## Existing controls

- Cookie-authenticated mutations require matching CSRF tokens.
- API key mutation routes are separate from cookie-authenticated routes.
- Seller ownership is enforced for seller and CRM records.
- Customer accounts are restricted from seller-only actions.
- Webhook secrets sign outbound payloads with HMAC-SHA256.
- External order events support signature verification.
- Audit events record seller mutations and AI queries.

## Remaining production work

- Encrypted external OAuth credentials and refresh tokens
- Secret rotation and provider token revocation
- Webhook replay limits and signed-event timestamps
- Background retry scheduling and dead-letter handling
- Staff role enforcement for CRM and fulfilment operations
- Rate limits for public and AI endpoints
- Explicit provider scopes and capability validation
