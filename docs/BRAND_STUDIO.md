# MinuteWay Brand Studio

Brand Studio is implemented inside the existing authenticated `/brand` application shell.
It preserves the Marketplace, Seller, Creator and Admin routes and reuses the existing campaign,
creator, collaboration and product APIs.

## Routes

| Route | Screen | Current implementation |
|---|---|---|
| `/brand` | Overview | Real campaign and collaboration counts; ad metrics explicitly unavailable |
| `/brand/campaigns` | Campaign manager | Search, status, objective, sorting, selection, activation, pause, duplicate and detail drawer |
| `/brand/campaigns/new` | Campaign wizard | Eight-step interactive setup, local draft, validation and campaign API submit |
| `/brand/ad-groups` | Ad groups | Honest unavailable state; ad-set API missing |
| `/brand/ads` | Ads | Honest unavailable state; ad-unit API missing |
| `/brand/creative-studio` | Creative studio | Existing collaboration deliverables |
| `/brand/media-library` | Media library | Honest unavailable state |
| `/brand/audiences` | Audiences | Existing campaign city/category/interest metadata |
| `/brand/placements` | Placements | Existing campaign placement metadata |
| `/brand/creators` | Creator marketplace | Existing creator discovery and collaboration integration |
| `/brand/partnerships` | Partnerships | Existing collaboration records |
| `/brand/catalog` | Product catalog | Existing Brand product API |
| `/brand/promotions` | Promotions | Existing approved promotion API |
| `/brand/leads` | Lead center | Honest unavailable state |
| `/brand/analytics` | Analytics | Existing account/campaign/collaboration counts; ad metrics unavailable |
| `/brand/experiments` | Experiments | Honest unavailable state |
| `/brand/billing` | Billing | Honest unavailable state |
| `/brand/integrations` | Integrations | Honest unavailable state |
| `/brand/developer` | Developer tools | Honest unavailable state |
| `/brand/team` | Team | Existing membership workflow |
| `/brand/settings` | Settings | Existing Brand onboarding/profile workflow |

## Backend capabilities reused

- `/brand/accounts`
- `/brand/campaigns`
- `/brand/analytics`
- `/brand/collaborations`
- `/brand/creators`
- `/brand/products`
- `/brand/stores`
- `/brand/promotions`
- `/workspace/notifications`

## Explicitly unavailable

The following features require new backend schemas and APIs:

- AdSense revenue, impressions and click reporting
- Ad groups and individual ad units
- Ad spend, reach, frequency, CPC, CPM, CTR and conversions
- Revenue attribution and ROAS
- Custom audiences and pixel/conversion events
- Creative media upload, thumbnails and version history
- Lead center records
- A/B experiments
- Wallet, invoices and payment methods
- Brand ad-account integrations and developer advertising keys
