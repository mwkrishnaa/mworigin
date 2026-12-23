import { Link, useParams } from 'react-router-dom'
import AdSlot from '../../components/AdSlot'
import Seo from '../../components/Seo'
import { findGuide, guides } from '../../content/guides'

const contactEmail = import.meta.env.VITE_PUBLIC_CONTACT_EMAIL || 'support@mworigin.com'

function PageIntro({ eyebrow, title, lead }: { eyebrow: string; title: string; lead: string }) {
  return (
    <header className="content-hero">
      <div className="container">
        <div className="eyebrow">{eyebrow}</div>
        <h1>{title}</h1>
        <p className="content-lead">{lead}</p>
      </div>
    </header>
  )
}

function ContentPage({
  path,
  title,
  description,
  eyebrow,
  lead,
  children,
}: {
  path: string
  title: string
  description: string
  eyebrow: string
  lead: string
  children: React.ReactNode
}) {
  return (
    <>
      <Seo title={title} description={description} path={path} />
      <PageIntro eyebrow={eyebrow} title={title} lead={lead} />
      <div className="container content-layout">{children}</div>
    </>
  )
}

export function AboutPage() {
  return (
    <ContentPage
      path="/about"
      title="About MinuteWay"
      description="Learn how MinuteWay helps buyers discover local suppliers and helps businesses connect through catalogues and structured enquiries."
      eyebrow="About us"
      lead="A clearer way to discover businesses, compare products and start a useful conversation."
    >
      <section className="content-card">
        <h2>Built around the first business conversation</h2>
        <p>
          Finding a supplier often begins with scattered listings, incomplete product details and repeated
          questions. MinuteWay brings business profiles, catalogues and buyer enquiries together so people
          can find relevant businesses and share what they need.
        </p>
        <p>
          The platform serves local shops, wholesalers, manufacturers, distributors, artisans and service
          providers. Buyers can explore public listings and send enquiries; sellers manage their own
          products, catalogue and conversations.
        </p>
      </section>
      <section className="content-card">
        <h2>Discovery is not a transaction guarantee</h2>
        <p>
          MinuteWay helps people discover businesses and communicate with them. A seller confirms product
          availability, quotation, tax, payment, delivery and after-sales terms. Payments and fulfilment
          agreed directly with a seller remain between the buyer and that seller.
        </p>
        <p>
          Separate Seller, Brand and Creator workspaces support commerce management, marketing
          collaborations and creator publishing while sharing authorized business records where appropriate.
        </p>
        <Link className="btn btn-primary" to="/discover">Explore the marketplace</Link>
      </section>
    </ContentPage>
  )
}

export function HowItWorksPage() {
  return (
    <ContentPage
      path="/how-it-works"
      title="How MinuteWay works"
      description="See how buyers, sellers, brands and creators use MinuteWay's connected discovery and collaboration platform."
      eyebrow="How it works"
      lead="A shared platform with distinct workspaces for discovery, commerce, brand marketing and creator collaboration."
    >
      <section className="content-card">
        <h2>For buyers: discover and enquire</h2>
        <p>Search businesses and catalogues, review available product information and send a structured enquiry. Each seller receives only the items and message intended for that business. The seller confirms the quote and any eventual order directly with you.</p>
        <Link className="link" to="/discover">Browse businesses and products →</Link>
      </section>
      <section className="content-card">
        <h2>For sellers: manage commerce</h2>
        <p>Maintain your business profile, products, catalogues, inventory, buyer enquiries and optional seller website from the Seller workspace. You remain the source of truth for your products, quotations, transactions and fulfilment.</p>
        <Link className="link" to="/sell">Start with Seller registration →</Link>
      </section>
      <section className="content-card">
        <h2>For brands: organize marketing</h2>
        <p>Use a separate Brand Platform experience to manage campaigns and creator invitations. When a brand has authorized access to a MinuteWay seller business, it can reference canonical product records instead of copying them.</p>
        <Link className="link" to="/brand/login">Visit the Brand Platform →</Link>
      </section>
      <section className="content-card">
        <h2>For creators: publish and collaborate</h2>
        <p>Creators manage a public profile, publish content according to audience controls and review collaboration opportunities. Social metrics are only shown when supported by a real authorized source; they are not estimated or invented.</p>
        <Link className="link" to="/creator/login">Visit the Creator Platform →</Link>
      </section>
    </ContentPage>
  )
}

export function ContactPage() {
  return (
    <ContentPage
      path="/contact"
      title="Contact MinuteWay"
      description="Contact MinuteWay about marketplace support, business accounts, brand campaigns, creator collaborations or privacy requests."
      eyebrow="Contact"
      lead="Choose the right route for your question. Include the relevant listing or account reference, but never send passwords or payment credentials."
    >
      <div className="contact-grid">
        <section className="content-card">
          <h2>General support</h2>
          <p>For access, listings, enquiries or platform questions, email our support address.</p>
          <a className="btn btn-primary" href={`mailto:${contactEmail}`}>{contactEmail}</a>
          <p className="small muted mt-2">We do not request passwords, one-time codes or card details by email.</p>
        </section>
        <section className="content-card">
          <h2>Business and account help</h2>
          <div className="content-link-list">
            <Link to="/sell">Open a Seller account <span>Manage products and enquiries</span></Link>
            <Link to="/brand/login">Brand Platform <span>Manage advertising and collaborations</span></Link>
            <Link to="/creator/login">Creator Platform <span>Manage your profile and content</span></Link>
            <Link to="/discover">Report a listing <span>Open the listing and use its report action</span></Link>
          </div>
        </section>
        <section className="content-card">
          <h2>Privacy and legal requests</h2>
          <p>
            For a privacy request, write from the email associated with your account and describe the
            information or action you need. We may ask for reasonable proof that you control the account.
          </p>
          <a className="link" href={`mailto:${contactEmail}?subject=Privacy%20request`}>Email a privacy request</a>
        </section>
      </div>
    </ContentPage>
  )
}

export function ResourcesPage() {
  return (
    <ContentPage
      path="/resources"
      title="Business guides and resources"
      description="Practical guides for comparing supplier quotations, preparing product catalogues and planning creator collaborations."
      eyebrow="MinuteWay resources"
      lead="Straightforward checklists for better buying, clearer catalogues and more accountable collaborations."
    >
      <section className="resource-grid" aria-label="Guides">
        {guides.map((guide) => (
          <article className="content-card resource-card" key={guide.slug}>
            <div className="row">
              <span className="badge badge-teal">{guide.audience}</span>
              <span className="small muted">{guide.readTime}</span>
            </div>
            <h2>{guide.title}</h2>
            <p>{guide.description}</p>
            <Link className="link" to={`/resources/${guide.slug}`}>Read the guide <span aria-hidden="true">→</span></Link>
          </article>
        ))}
      </section>
      <section className="content-card mt-3">
        <h2>Use the marketplace</h2>
        <p>Browse current listings, then confirm availability and final terms with the business.</p>
        <Link className="btn btn-primary" to="/discover">Discover products and suppliers</Link>
      </section>
    </ContentPage>
  )
}

export function GuidePage() {
  const { slug } = useParams()
  const guide = findGuide(slug)
  if (!guide) {
    return (
      <ContentPage
        path="/resources"
        title="Business guides and resources"
        description="Practical business guides from MinuteWay."
        eyebrow="MinuteWay resources"
        lead="The guide you requested could not be found."
      >
        <Link className="btn btn-primary" to="/resources">Browse all guides</Link>
      </ContentPage>
    )
  }

  const path = `/resources/${guide.slug}`
  return (
    <>
      <Seo title={guide.title} description={guide.description} path={path} />
      <header className="content-hero content-hero-article">
        <div className="container">
          <div className="breadcrumbs"><Link to="/resources">Resources</Link> / {guide.audience}</div>
          <div className="eyebrow">{guide.audience} · {guide.readTime}</div>
          <h1>{guide.title}</h1>
          <p className="content-lead">{guide.description}</p>
        </div>
      </header>
      <article className="container article-layout">
        <div className="article-body">
          {guide.sections.map((section, index) => (
            <div key={section.heading}>
              <section className="article-section" id={`guide-section-${index}`}>
                <h2>{section.heading}</h2>
                {section.paragraphs.map((paragraph) => <p key={paragraph}>{paragraph}</p>)}
                {section.bullets ? (
                  <ul>{section.bullets.map((bullet) => <li key={bullet}>{bullet}</li>)}</ul>
                ) : null}
              </section>
              {index === 1 ? <AdSlot placement="guideMiddle" /> : null}
            </div>
          ))}
          <AdSlot placement="guideEnd" />
          <aside className="content-callout">
            <strong>Continue with MinuteWay</strong>
            <p>Explore current businesses and catalogues, then confirm details directly with the seller.</p>
            <Link className="btn btn-primary" to="/discover">Browse the marketplace</Link>
          </aside>
          <Link className="link" to="/resources">← Back to all guides</Link>
        </div>
        <aside className="article-aside">
          <div className="content-card">
            <span className="eyebrow">On this page</span>
            <nav aria-label="Article sections">
              {guide.sections.map((section, index) => (
                <a key={section.heading} href={`#guide-section-${index}`}>{section.heading}</a>
              ))}
            </nav>
          </div>
          <div className="content-card">
            <h3>Explore MinuteWay</h3>
            <p>Discover suppliers, products and local businesses.</p>
            <Link className="link" to="/discover">Start exploring →</Link>
          </div>
        </aside>
      </article>
    </>
  )
}

export function AdvertisingPage() {
  return (
    <ContentPage
      path="/advertising"
      title="Advertising on MinuteWay"
      description="Learn about MinuteWay brand campaigns, sponsored discovery and clearly labelled publisher advertising."
      eyebrow="Advertising"
      lead="Reach relevant business audiences with transparent campaigns and useful product information."
    >
      <section className="content-card">
        <h2>MinuteWay Sponsored Marketplace</h2>
        <p>
          Verified sellers and seller-linked brands can request clearly labelled placements for existing
          products or business profiles. Campaigns and creatives are reviewed, and delivery is subject to
          placement availability and reconciled campaign funding. MinuteWay does not collect online ad
          payments in this release.
        </p>
        <p>
          A sponsored placement does not change organic search ranking. Campaign performance distinguishes
          impressions, viewable impressions, clicks, enquiries, supplier referrals and verified orders.
          A click or referral is not a confirmed sale.
        </p>
        <Link className="btn btn-primary" to="/sell">Open Seller workspace</Link>
        <Link className="btn btn-ghost" to="/brand/login">Open Brand Platform</Link>
      </section>
      <section className="content-card">
        <h2>Creator collaborations</h2>
        <p>
          Brand creator campaigns, creator compensation, affiliate commissions and MinuteWay ad spend are
          distinct records. A collaboration or creator promotion is not automatically a paid Marketplace
          ad placement.
        </p>
      </section>
      <section className="content-card">
        <h2>Publisher advertisements</h2>
        <p>
          Display ads are separate from brand campaigns. They are restricted to editorial resource guides
          and remain disabled unless a real publisher account, valid ad slots and consent requirements are
          configured. MinuteWay does not claim Google AdSense approval.
        </p>
        <p>We do not place publisher ads in sign-in, checkout, seller storefront or private workspace flows.</p>
      </section>
    </ContentPage>
  )
}

export function PrivacyPage() {
  return (
    <ContentPage
      path="/privacy"
      title="Privacy policy"
      description="MinuteWay privacy information covering account details, enquiries, business listings, security and your choices."
      eyebrow="Legal"
      lead="This policy explains the information MinuteWay uses to provide discovery, account and business collaboration services."
    >
      <section className="content-card policy-copy">
        <p className="small muted">Last updated: December 21, 2026. Have this policy reviewed for your operating jurisdictions before launch.</p>
        <h2>Information you provide</h2>
        <p>Depending on how you use MinuteWay, this can include account name, email address, phone number, business profile, product and catalogue details, enquiry messages, order information on a seller website, creator profile information, submitted content and support communications.</p>
        <h2>Information generated by using the service</h2>
        <p>MinuteWay processes service and security information such as authentication and session data, request details, records of actions needed to operate the platform, and interaction or campaign attribution data where those features are used. Do not submit sensitive personal information unless a feature specifically asks for it.</p>
        <h2>How information is used</h2>
        <ul>
          <li>To create and secure accounts, provide workspaces and operate marketplace features.</li>
          <li>To deliver a buyer enquiry to the relevant seller and allow the parties to respond.</li>
          <li>To show public business, product or creator information according to its visibility settings.</li>
          <li>To moderate content, investigate reports, prevent abuse and maintain service security.</li>
          <li>To provide support, improve reliability and meet applicable legal obligations.</li>
        </ul>
        <h2>When information is shared</h2>
        <p>When you send an enquiry, the relevant seller receives the information included in that enquiry so they can respond. Public profile and listing details are visible to visitors. Information may also be processed by hosting, storage, email or other service providers needed to operate MinuteWay, and disclosed when required by law or to protect the service and its users.</p>
        <h2>Cookies and advertising</h2>
        <p>Essential session and security mechanisms may be used for sign-in and request protection. Publisher advertising is not enabled by default. If advertising is configured later, required consent controls and a clear notice must be provided before applicable advertising technologies are activated.</p>
        <h2>Retention and your choices</h2>
        <p>Information is retained while needed to provide the service, resolve disputes, enforce agreements, meet legal obligations and protect platform security. You can contact us to request account access, correction or deletion, subject to identity checks and records we are required or permitted to retain.</p>
        <h2>Security and third-party services</h2>
        <p>MinuteWay uses technical and organizational safeguards appropriate to the service, but no internet transmission or storage method can be guaranteed completely secure. Links to seller websites and external services are governed by those providers' own terms and privacy notices.</p>
        <h2>Contact</h2>
        <p>Send privacy questions or requests to <a className="link" href={`mailto:${contactEmail}`}>{contactEmail}</a>.</p>
      </section>
    </ContentPage>
  )
}

export function TermsPage() {
  return (
    <ContentPage
      path="/terms"
      title="Terms of use"
      description="Terms for using MinuteWay marketplace discovery, seller accounts, advertising workspaces and creator collaboration features."
      eyebrow="Legal"
      lead="Use MinuteWay responsibly and confirm important product, payment and delivery terms directly with the business involved."
    >
      <section className="content-card policy-copy">
        <p className="small muted">Last updated: December 21, 2026. These terms require legal review before launch.</p>
        <h2>MinuteWay's role</h2>
        <p>MinuteWay provides online discovery, business profiles, catalogues, enquiries and related workspaces. Unless a specific seller website feature says otherwise, a marketplace listing or enquiry is not an order, purchase contract, payment or promise of delivery.</p>
        <h2>Seller and buyer responsibilities</h2>
        <p>Sellers are responsible for accurate business and product information, valid rights to published content, quotations, stock, applicable taxes, payment arrangements, fulfilment and after-sales obligations. Buyers should verify the seller, quotation, payment destination and delivery terms before paying or placing an order.</p>
        <p>MinuteWay does not provide transaction protection for arrangements completed directly between a buyer and seller. A Seller's own MinuteWay website may support ordering features configured by that seller; the seller remains responsible for its sales and fulfilment.</p>
        <h2>Accounts and acceptable use</h2>
        <p>Keep account details accurate, protect your credentials and promptly report suspected unauthorized use. Do not impersonate another person or business, misuse another user's information, interfere with the service, submit unlawful or misleading listings, or upload content you do not have the right to use.</p>
        <h2>Creator and campaign content</h2>
        <p>Creators and brands are responsible for agreeing on deliverables, disclosures, compensation, review, usage rights and campaign claims. Only submit material you have the right to publish. Do not make deceptive endorsements or unsupported product claims.</p>
        <h2>Moderation and availability</h2>
        <p>MinuteWay may review, restrict or remove content or access where reasonably necessary for safety, law, platform integrity or these terms. Features may change or be unavailable during maintenance. We do not guarantee that any listing, campaign, creator metric or business profile is complete or error-free.</p>
        <h2>Contact</h2>
        <p>Questions about these terms can be sent to <a className="link" href={`mailto:${contactEmail}`}>{contactEmail}</a>.</p>
      </section>
    </ContentPage>
  )
}
