# MinuteWay Implementation Progress

## Execution guardrails

- MinuteWay remains the source of truth for users, sellers, brands, products, stores,
  campaigns, collaborations, enquiries and orders.
- Preserve separate Seller, Brand and Creator entry points and existing Seller
  Commerce. Reuse shared identities and canonical records; do not duplicate them.
- Do not run production migrations or change DNS/hosting without explicit approval. The user has
  now explicitly approved committing and pushing completed work after validation.
- Do not claim Instagram is connected or synthesize social metrics.
- Keep all seven phases in scope. Start Phase 3 only after Phase 2 acceptance is
  verified; Phase 2 local acceptance is complete and Phase 3 implementation is active.

## Verified baseline

- Phase 1 external Brand registration/verification, separate Brand login, Seller-linked
  Brand access, canonical product selection and shared campaign/product IDs were
  verified before this work in the isolated development environment.
- An isolated development database was used for local acceptance; the runtime database and
  acceptance data are intentionally excluded from the repository transfer.
- Historical Phase 2 baseline revision: `collab002`. The current repository head is
  `brandcreator005`; the full chain was also applied to a disposable SQLite database during the
  continuation documented below. No production database was migrated.
- Existing Seller Commerce and Brand regression flows remain covered by the backend
  suite; no production configuration was changed.

## Phase 2 — Creator Social Platform (local acceptance complete)

### Implemented

- [x] Separate Creator registration/login entry backed by the existing MinuteWay user
      identity; Creator identity does not alter `User.role`.
- [x] Creator profile editing, discovery preference, self-reported source labeling,
      public portfolio/detail route and content-to-profile links.
- [x] Post/Reel/Story private upload endpoints and local/S3 private storage support;
      file type/size checks; protected range playback; HTTPS link submissions remain.
- [x] Approval-gated public feed/profile content. Story visibility lasts 24 hours from
      approval, not while pending review.
- [x] Likes, moderated comments, follow/unfollow, reports, blocks/unblocks, creator
      appeals and admin moderation queues/actions.
- [x] Public/followers/private audience choices and private pending/rejected content.
- [x] Creator feed, Reels/Stories filters, upload, account connection status, social
      discovery and collaboration navigation with responsive styling.
- [x] Admin comment moderation queue with approve/reject actions; successful comment
      submission now displays a distinct confirmation rather than silently clearing it.
- [x] Instagram OAuth foundation with single-use owner-bound state, server-side KMS
      token encryption, status, disconnect and refresh. It remains configuration-gated.
- [x] API checks for media privacy/ranges, ownership, visibility, moderation, story
      expiry, interactions, blocking/reporting/appeals and OAuth state.

### Acceptance status: implemented vs browser verified

| Acceptance area | Implemented / API verified | Browser verified |
|---|---|---|
| Creator profile, portfolio and content-to-profile links | Yes | Yes; profile links and follower-only Story portfolio rendered |
| Public and followers-only media authorization | Yes; privacy, ownership and blocking covered by tests | Yes; public media returned 200, follower media rendered, anonymous/non-follower/unfollowed/blocked requests returned 404, owner playback loaded |
| Post/Reel/Story upload and playback | Yes; private storage, type checks, ranges and expiry tests | Yes; private image and a short locally generated WebM Reel were uploaded at 390px, moderated, and Reel playback advanced |
| Likes, comments and counts | Yes; duplicate-like idempotency and authorization covered | Yes; like/unlike changed 0→1→0, comments stayed hidden pending review, appeared after admin approval and counts updated |
| Follow/unfollow and block/unblock | Yes; duplicate follow and blocked interactions covered | Yes; follow/unfollow and block/unblock controls worked; blocked media endpoint returned 404 |
| Reporting and appeals | Yes; API moderation lifecycle covered | Yes; report upheld, owner appeal submitted, admin restored the Story |
| Admin Creator moderation | Yes, including comment queue added in this continuation | Yes; content/comment/report/appeal actions exercised |
| Mobile Creator experience | Responsive layout implemented | Yes at 390×844: feed, Stories, Reels, creator portfolio, upload form and admin moderation; no horizontal overflow |
| Social account connection | Configuration-gated OAuth/state/token lifecycle implemented | Yes; UI showed 0 connected and connection returned 503 when Meta/KMS config was absent; no connection claimed |

### Regression and environment results

- [x] Full backend suite: **58 passed** (including commerce, Brand and Creator
      regression tests).
- [x] Frontend suite: **2 passed**.
- [x] TypeScript check and production build passed. Vite emitted its existing advisory
      that the minified JS chunk exceeds 500 KB.
- [x] `collab002` is current on the isolated development database. No
      production migration or configuration change was made.
- [x] `git diff --check` passed.
- [x] Public discovery did not expose pending content; approved follower Story expiry
      is set from approval and the automated expiry regression passes.
- Browser acceptance accounts and test media/posts/comments remain in the isolated
  development database. A separate local moderator account was created and the
  existing Creator test account password was reset for UI-only acceptance; no
  production account was changed.
- [ ] Production security/accessibility review remains separate from this local
  acceptance. Real Meta credentials, approved permissions, callback and KMS are
  unavailable; Instagram OAuth is not verified and no provider metrics are claimed.

### Phase 2 exit criteria

- [x] Verify public, follower, owner, non-follower and blocked-user media access.
- [x] Verify likes/unlikes, duplicate prevention, comments/moderation/counts,
      follow/unfollow, reports, blocks/unblocks and appeals.
- [x] Verify mobile Creator feed, Stories, Reels/video playback, profile, upload and
      admin moderation without horizontal overflow.
- [x] Re-run full backend/frontend suites/build and API privacy/ownership regressions.
- [x] Verify OAuth reports an unconfigured state honestly; real Meta/KMS callback
      verification remains an external prerequisite and is not claimed.

Phase 2 local acceptance is complete. Phase 3 implementation is active; the
revision/resubmission lifecycle below is implemented and API-tested.

## Phase 3 — Creator discovery and collaboration (in progress)

### Implemented in this continuation

- [x] Brand can approve a pending creator submission, reject it with a required
      reason, or request a revision with a required change note.
- [x] Creator can resubmit a requested revision only for their own active
      collaboration. Each resubmission is a new deliverable record linked to the
      prior version; the prior version becomes superseded, preserving its URL,
      evidence, review note and audit history.
- [x] Brand can review and promote only approved deliverables. Superseded submissions
      cannot be re-reviewed or promoted.
- [x] Brand and Creator workspaces display revision status/feedback and provide the
      request-revision and resubmission actions.
- [x] Additive `collab002` migration adds the self-referencing revision lineage and
      index. It was applied and schema-verified only in the isolated development DB.
- [x] API tests cover required revision notes, unauthorized creators, repeated
      revision lineage, stale submission rejection, approval/promotion of the latest
      submission and explicit rejection.

### Verification

- [x] Targeted backend collaboration tests: **3 passed**.
- [x] Full backend regression suite: **58 passed**.
- [x] Frontend TypeScript check and production build passed.
- [x] Frontend test suite: **2 passed**.
- [x] `collab002` schema verified on the isolated DB, including the nullable
      self-referencing foreign key and lookup index.
- [x] `collab002` downgrade and re-upgrade verified on a disposable copy of the
      isolated database.
- [ ] Browser verification of Brand revision request and Creator resubmission UI
      remains.
- The applied migration's column, self-reference and index were verified directly.
  Alembic `check` still reports unrelated existing schema drift in enquiries/order/
  seller website indexes and external checkout tables; no unrelated schema or
  migrations were changed.
- [ ] Remaining Phase 3 work includes fuller creator profile/rate management and
      portfolio, collaboration lifecycle gaps, and supported social integrations;
      no real Meta connection is claimed.

## Remaining roadmap

| Phase | Scope | Status |
|---|---|---|
| 1. Shared Brand/Seller workspaces | Separate login/workspaces on shared identities and canonical business/product/store/campaign data | Baseline verified; outstanding membership, editing, controls and reporting gaps remain |
| 2. Creator Social Platform | Profiles, media, feed, Reels/Stories, interactions, moderation, privacy and optional social accounts | Local acceptance complete; production Meta/KMS and security/accessibility review remain |
| 3. Creator discovery and collaboration | Discovery, rate cards, applications/invitations, agreements, deliverables and secure supported social integration | In progress; revision/resubmission API lifecycle and regression suite pass; browser checks and remaining discovery/integration scope remain |
| 4. Discover, Offers and Promotions | Canonical offers and clear organic/sponsored discovery | Not started |
| 5. Product pages and storefront creator content | Approved creator identity/content and supported playback linked to canonical products | Not started |
| 6. Attribution and analytics | Campaign events linked to canonical enquiries/orders, with measured/unavailable labeling | Not started |
| 7. AI matching and advanced advertising | Explainable creator matching, explicit invite/spend confirmation, separately designed billing | Not started |

## Public website and AdSense preparation (implemented locally)

### Implemented

- [x] Added public About, How it works, Contact, Privacy, Terms, Advertising and Resources routes
      without replacing marketplace discovery or Seller, Brand, Creator, storefront or account flows.
- [x] Added three original practical guides for buyers, sellers and brand/creator collaboration; linked
      them from the homepage and public navigation.
- [x] Added route-specific titles, descriptions, canonical and social metadata, Organization structured
      data, an SVG favicon, crawler rules and a static sitemap for stable public pages.
- [x] Added responsive public content layouts and a mobile-scrollable public utility navigation.
- [x] Implemented AdSense as disabled-by-default and restricted it to three editorial guides. Rendering
      requires valid configured IDs, explicit operator readiness and a runtime consent grant event.
- [x] Added focused tests for ad opt-in, consent and path/identifier gating.
- [x] Documented the current Compose deployment, absent Render configuration, safe GoDaddy DNS steps,
      legal review, mailbox and publisher-account prerequisites in
      `docs/WEBSITE_ADSENSE_RENDER.md`.

### Verification status

| Area | Implemented | Locally verified | External verification |
|---|---|---|---|
| Public pages and responsive navigation | Yes | Yes; About and Privacy rendered at desktop width, Privacy and a buyer guide at 390×844 without horizontal overflow | Not production deployed |
| Route metadata, sitemap, robots, favicon | Yes | Yes; page title, canonical URL, description and sitemap XML checked | Search-engine indexing not verified |
| AdSense safety and eligible guide placements | Yes; disabled by default | Yes; 4 focused gate tests pass; no slot rendered without configuration/consent | No publisher ID, approval, certified CMP or `ads.txt` supplied |
| GoDaddy + Render | Runbook only; no external settings changed | Repository topology inspected | DNS and Render account inaccessible from this session |
| Contact and legal pages | Drafts and contact route implemented | Pending UI inspection | Contact mailbox and jurisdiction-specific legal review unverified |

Production DNS, Render deployment, AdSense approval, consent deployment and `ads.txt` remain external
prerequisites. External reference-site/DNS research was unavailable because this environment could
not resolve external hosts.

Website regression: frontend suite **6 passed**, TypeScript/build passed (existing large-chunk
advisory), backend suite **58 passed**, sitemap XML valid and `git diff --check` clean. During
anonymous browser checks, `/auth/me` returned expected `401` responses; public page rendering and
route metadata succeeded. A disposable SQLite database under `/tmp` was used for browser testing;
no repository or production database was migrated for this website task.

## Brand/Creator workspace continuation (2026-12-21)

### Implemented

- [x] Persisted Brand/Creator account types separately from the existing marketplace `User.role`;
      added Creator usernames and role-specific registration/login APIs while retaining the shared
      identity and secure cookie/session architecture.
- [x] Account-aware workspace redirects/navigation and backend Brand/Creator restrictions,
      including denial of customer-only buyer operations to these account types.
- [x] Added single-use, expiring password-reset tokens stored as hashes; delivery requires SMTP
      configuration and is reported as unavailable when SMTP is not configured.
- [x] Added backend Creator discovery filters and Brand-owned Creator shortlists.
- [x] Added campaign editing with review-state reset, persisted workspace notifications/read state,
      record-based campaign activity counts, and collaboration completion after all latest
      deliverables have approval. Deliverable revision lineage remains preserved.
- [x] Added migration revisions `brandcreator003` (workspace identities),
      `brandcreator004` (password recovery) and `brandcreator005` (Creator shortlists).
- [x] Updated Brand and Creator registration screens, password recovery, workspace notification
      access, Creator discovery/shortlisting and campaign controls.

### Verification

- [x] Full backend suite: **63 passed**.
- [x] Focused auth, collaboration and Creator Social suites passed.
- [x] Frontend suite: **6 passed**.
- [x] TypeScript check and production build passed; Vite reports the existing >500 KB bundle
      advisory.
- [x] Full Alembic chain upgraded cleanly to `brandcreator005` in a disposable SQLite database.
- [x] `git diff --check` passed.

### Still incomplete

- [ ] Invitation delivery for accounts that do not already exist in MinuteWay; current team invites
      require an existing account and are delivered through the workspace notification panel.
- [ ] Full workspace-page coverage for messaging, deliverables/content review, Creator settings,
      performance reporting and analytics; existing shared workflows are not a substitute for every
      requested dedicated screen.
- [ ] Browser-level acceptance of the newly added registration, password-reset, shortlist and
      collaboration-completion journeys.
- [ ] Real authorized Meta/Instagram integration, platform metrics, and advanced matching/
      attribution/promotions roadmap work remain unavailable or unimplemented.
- [ ] Full completion of all seven requested product phases is not claimed. The remaining roadmap
      in this document continues to apply.

## Brand team membership continuation

### Implemented

- [x] Existing MinuteWay accounts can be invited to a Brand workspace with
      `admin`, `campaign_manager`, `analyst` or `viewer` roles.
- [x] Persisted membership states support `invited`, `active`, `declined` and
      `revoked`, including accept/decline, role update and revoke APIs.
- [x] Owner/admin permission checks, audit records and workspace notifications
      protect membership actions.
- [x] Dedicated `/brand/team` UI displays pending invitations and team members.
- [x] Brand collaboration UI exposes the backend completion action once every latest
      deliverable is approved.

### Verification

- [x] Focused Brand auth, team, collaboration and Creator Social suites pass.
- [x] Frontend TypeScript and production build pass.

## Complete Brand/Creator redesign foundation

### Implemented

- [x] Added dedicated `/brand/dashboard`, `/brand/onboarding` and `/creator/dashboard`,
      `/creator/onboarding` route surfaces with real data hooks.
- [x] Expanded Brand and Creator canonical profile fields for location, state, country,
      language, interests, availability, phone, website and onboarding state.
- [x] Added Creator rate-card delivery, revision, usage, exclusivity and add-on fields.
- [x] Added Brand discovery filters for state, country, language, audience location,
      follower range and availability.
- [x] Added a guided seven-step campaign builder shell, audience/deliverable fields and
      campaign cancellation.
- [x] Added separate Brand navigation and Creator navigation with the requested workspace
      information architecture and aliases.
- [x] Added `brandcreator006` for expanded workspace profile and campaign targeting fields.

### Verification

- [x] Full backend suite passed.
- [x] Frontend tests and production build passed.
- [x] Migration chain upgrades to `brandcreator006` on disposable SQLite.
