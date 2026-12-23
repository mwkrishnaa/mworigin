import { useEffect, useState } from 'react'
import { NavLink, Navigate, Outlet, Link, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../lib/auth'
import { useBasket } from '../lib/basket'
import { Icon } from './icons'
import { Spinner } from './ui'
import { api } from '../lib/api'

interface WorkspaceNotification {
  id: string
  title: string
  body: string
  link: string
  read_at: string | null
  created_at: string
}

export function Logo({ light = false }: { light?: boolean }) {
  return (
    <Link to="/" className={light ? 'brand brand-light' : 'brand'}>
      <span className="brand-mark">MW</span>
      <span className="brand-word">
        Minute<span>Way</span>
        <small>Discover. Connect. Trust.</small>
      </span>
    </Link>
  )
}

export function PublicLayout() {
  const { user, seller, logout } = useAuth()
  const basket = useBasket()
  const navigate = useNavigate()
  const [query, setQuery] = useState('')
  return (
    <>
      <header className="site-header">
        <div className="im-topbar">
          <div className="container im-topbar-inner">
            <span>India&apos;s B2B marketplace for local suppliers</span>
            <div className="im-top-links">
              <Link to="/sell">Sell on MinuteWay</Link>
              <Link to="/brand/login">Brand Platform</Link>
              <Link to="/resources">Business guides</Link>
              <Link to="/about">About</Link>
              <Link to="/contact">Contact</Link>
              <Link to="/discover?verified=true">Verified suppliers</Link>
              <Link to="/apps">Apps</Link>
              {!user ? <Link to="/auth">Sign In</Link> : null}
              {user && user.role !== 'admin' && user.role !== 'developer' ? <Link to="/creator">Creator workspace</Link> : null}
              {!user ? <Link to="/creator/login">Creator Platform</Link> : null}
            </div>
          </div>
        </div>
        <div className="container im-header-main">
          <Logo />
          <form
            className="im-search"
            onSubmit={(event) => {
              event.preventDefault()
              navigate(`/discover?q=${encodeURIComponent(query)}`)
            }}
          >
            <Icon name="search" />
            <input
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Search for products, suppliers, cities..."
              aria-label="Search products, suppliers and cities"
            />
            <button type="submit">Search</button>
          </form>
          <div className="im-header-actions">
            {!user || (user.role === 'customer' && user.account_type === 'customer') ? (
              <Link to="/basket" className="im-action">
                <Icon name="cart" />
                Enquiry Basket
                {basket.count > 0 ? <span className="im-count">{basket.count}</span> : null}
              </Link>
            ) : null}
            {user ? (
              <>
                {seller ? <Link className="im-action" to="/seller">Seller Dashboard</Link> : null}
                <Link className="im-action" to="/brand">Brand Workspace</Link>
                {user.role === 'admin' ? <Link className="im-action" to="/admin">Admin</Link> : null}
                {user.role === 'developer' ? <Link className="im-action" to="/developer">Developer</Link> : null}
                {user.role === 'customer' && user.account_type === 'customer' ? (
                  <>
                    <Link className="im-get-price" to="/account/requirements">Get Best Price</Link>
                    <Link className="im-action" to="/account/profile">{user.name.split(' ')[0]}</Link>
                  </>
                ) : null}
                <button className="im-signout" onClick={() => void logout()} title="Sign out">Sign out</button>
              </>
            ) : (
              <>
                <Link className="im-get-price" to="/auth?next=%2Faccount%2Frequirements">Get Best Price</Link>
                <Link className="im-signin" to="/auth">Sign In</Link>
              </>
            )}
          </div>
        </div>
        <div className="im-catbar">
          <div className="container im-catbar-inner">
            <Link className="im-all-cats" to="/discover"><Icon name="grid" /> All Categories</Link>
            <Link to="/discover?category=apparel-textiles">Clothing &amp; Textiles</Link>
            <Link to="/discover?category=handicrafts-artisan">Handicrafts</Link>
            <Link to="/discover?category=home-kitchen">Home &amp; Kitchen</Link>
            <Link to="/discover?category=electronics">Electronics</Link>
            <Link to="/discover?category=industrial-supplies">Industrial Supplies</Link>
            <Link to="/discover?category=packaging-printing">Packaging</Link>
            <Link to="/discover?category=agriculture">Agriculture</Link>
            <Link to="/discover?category=building-materials">Building Materials</Link>
          </div>
        </div>
      </header>
      <main>
        <Outlet />
      </main>
      <footer className="footer">
        <div className="container">
          <div className="footer-grid">
            <div>
              <Logo light />
              <p className="small" style={{ marginTop: '0.9rem', maxWidth: 320 }}>
                A B2B + B2C discovery and business enquiry platform. Find local shops, wholesalers,
                manufacturers and artisans, then talk to them directly.
              </p>
              <div className="disclaimer" style={{ marginTop: '1rem' }}>
                MinuteWay is a discovery and enquiry platform. When a seller enables orders on their
                MinuteWay website, checkout, payment and delivery stay between you and that seller.
              </div>
            </div>
            <div>
              <h4>Discover</h4>
              <Link to="/discover">All products</Link>
              <Link to="/discover?view=sellers">Shops and suppliers</Link>
              <Link to="/discover?type=wholesale">Wholesale</Link>
              <Link to="/discover?verified=true">Verified sellers</Link>
              <Link to="/apps">App marketplace</Link>
            </div>
            <div>
              <h4>For sellers</h4>
              <Link to="/sell">Open a shop</Link>
              <Link to="/seller">Seller dashboard</Link>
              <Link to="/auth?mode=register&role=seller">Create seller account</Link>
            </div>
            <div>
              <h4>Workspaces</h4>
              <Link to="/brand/login">Brand Platform</Link>
              <Link to="/creator/login">Creator Platform</Link>
              <Link to="/how-it-works">How it works</Link>
              <Link to="/advertising">Advertising</Link>
            </div>
            <div>
              <h4>Company</h4>
              <Link to="/about">About MinuteWay</Link>
              <Link to="/resources">Business guides</Link>
              <Link to="/contact">Contact</Link>
              <Link to="/privacy">Privacy policy</Link>
              <Link to="/terms">Terms of use</Link>
            </div>
          </div>
          <div className="footer-bottom">
            <span>© {new Date().getFullYear()} MinuteWay. Discover. Connect. Trust.</span>
            <span>No transaction protection is promised for sales completed outside MinuteWay.</span>
          </div>
        </div>
      </footer>
    </>
  )
}

function AppShell({
  nav,
  title,
  role,
  children,
  headerExtras,
}: {
  nav: { to: string; label: string; icon: Parameters<typeof Icon>[0]['name']; section?: string }[]
  title: string
  role: string
  children: React.ReactNode
  headerExtras?: React.ReactNode
}) {
  const { user, logout } = useAuth()
  const [collapsed, setCollapsed] = useState(false)
  const [mobileNavOpen, setMobileNavOpen] = useState(false)
  const [notifications, setNotifications] = useState<WorkspaceNotification[]>([])
  const [notificationError, setNotificationError] = useState('')
  const [showNotifications, setShowNotifications] = useState(false)

  async function loadNotifications() {
    try {
      setNotificationError('')
      setNotifications(await api.get<WorkspaceNotification[]>('/workspace/notifications'))
    } catch (reason) {
      setNotificationError(reason instanceof Error ? reason.message : 'Could not load notifications.')
    }
  }

  useEffect(() => {
    if (user) void loadNotifications()
    else setNotifications([])
  }, [user?.id])

  async function markNotificationRead(notification: WorkspaceNotification) {
    try {
      await api.post(`/workspace/notifications/${notification.id}/read`)
      await loadNotifications()
    } catch (reason) {
      setNotificationError(reason instanceof Error ? reason.message : 'Could not update notification.')
    }
  }

  return (
    <div className={`app-shell${collapsed ? ' app-shell-collapsed' : ''}${mobileNavOpen ? ' app-shell-mobile-open' : ''}`}>
      <aside className="sidebar">
        <button
          className="icon-btn studio-sidebar-toggle"
          type="button"
          aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          aria-expanded={!collapsed}
          onClick={() => setCollapsed((value) => !value)}
        >
          <Icon name="layers" />
        </button>
        <Logo light />
        <div>
          <div className="small" style={{ color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.08em' }}>
            {role}
          </div>
          <div style={{ fontWeight: 700, marginTop: '0.25rem' }}>{user?.name}</div>
        </div>
        <nav className="sidebar-nav">
          {nav.map((item, index) => (
            <div key={item.to}>
              {item.section && item.section !== nav[index - 1]?.section && (
                <div
                  className="small"
                  style={{
                    color: '#94a3b8',
                    textTransform: 'uppercase',
                    letterSpacing: '0.08em',
                    padding: '0.9rem 0.65rem 0.35rem',
                  }}
                >
                  {item.section}
                </div>
              )}
              <NavLink to={item.to} end={item.to.split('/').length <= 2}>
                <span className="row" style={{ gap: '0.55rem' }}>
                  <Icon name={item.icon} />
                  {item.label}
                </span>
              </NavLink>
            </div>
          ))}
        </nav>
        <div className="sidebar-foot">
          {user?.role !== 'seller' ? (
            <Link to="/" style={{ color: '#cbd5e1' }}>
              ← Back to marketplace
            </Link>
          ) : null}
          <button className="icon-btn" style={{ color: '#cbd5e1', paddingLeft: 0 }} onClick={() => void logout()}>
            Sign out
          </button>
        </div>
      </aside>
      <div className="app-main">
        <div className="app-topbar">
          <div className="studio-topbar-title">
            <button className="icon-btn studio-mobile-menu" type="button" aria-label="Open navigation" onClick={() => setMobileNavOpen((value) => !value)}>
              <Icon name="layers" />
            </button>
            <div>
              <div style={{ fontWeight: 700 }}>{title}</div>
            </div>
          </div>
          <div className="row">
            {headerExtras}
            {user ? (
              <button
                className="btn btn-ghost btn-sm"
                aria-expanded={showNotifications}
                onClick={() => {
                  setShowNotifications((shown) => !shown)
                  if (!showNotifications) void loadNotifications()
                }}
              >
                Notifications{notifications.some((item) => !item.read_at) ? ` · ${notifications.filter((item) => !item.read_at).length}` : ''}
              </button>
            ) : null}
            {user?.role !== 'seller' ? (
              <Link to="/discover" className="small link">
                View marketplace
              </Link>
            ) : null}
          </div>
        </div>
        {showNotifications ? (
          <div className="card" role="region" aria-label="Notifications">
            <div className="row-between"><strong>Notifications</strong><button className="link" onClick={() => void loadNotifications()}>Refresh</button></div>
            {notificationError ? <p className="small" role="alert">{notificationError}</p> : null}
            {notifications.length ? notifications.map((item) => (
              <div className="row-between" key={item.id}>
                <div>
                  {item.link ? <Link to={item.link} onClick={() => !item.read_at && void markNotificationRead(item)}>{item.title}</Link> : <strong>{item.title}</strong>}
                  <div className="small muted">{item.body}</div>
                  <div className="small muted">{new Date(item.created_at).toLocaleString()}</div>
                </div>
                {!item.read_at ? <button className="btn btn-ghost btn-sm" onClick={() => void markNotificationRead(item)}>Mark read</button> : null}
              </div>
            )) : <p className="small muted">No notifications yet.</p>}
          </div>
        ) : null}
        <div className="app-content">{children}</div>
      </div>
    </div>
  )
}

export function SellerLayout() {
  return (
    <AppShell
      role="Seller workspace"
      title="MinuteWay Seller"
      nav={[
        { to: '/seller', label: 'Overview', icon: 'grid', section: 'Workspace' },
        { to: '/seller/crm', label: 'Inbox & CRM', icon: 'inbox', section: 'CRM' },
        { to: '/seller/leads', label: 'Customers & Leads', icon: 'user', section: 'CRM' },
        { to: '/brand', label: 'Brand Studio', icon: 'badge', section: 'Growth' },
        { to: '/seller/products', label: 'Products & Catalogue', icon: 'box', section: 'Commerce' },
        { to: '/seller/orders', label: 'Orders', icon: 'cart', section: 'Commerce' },
        { to: '/seller/shipping', label: 'Shipping & Fulfilment', icon: 'globe', section: 'Commerce' },
        { to: '/seller/marketing', label: 'Marketing & Campaigns', icon: 'badge', section: 'Growth' },
        { to: '/seller/ads', label: 'Sponsored ads', icon: 'badge', section: 'Growth' },
        { to: '/seller/ai', label: 'AI Business Assistant', icon: 'shield', section: 'Intelligence' },
        { to: '/seller/analytics', label: 'Analytics', icon: 'chart', section: 'Intelligence' },
        { to: '/seller/integrations', label: 'Integrations', icon: 'plug', section: 'Platform' },
        { to: '/seller/settings', label: 'Settings', icon: 'layers', section: 'Platform' },
      ]}
    >
      <Outlet />
    </AppShell>
  )
}

export function BrandLayout() {
  const { seller } = useAuth()
  const [accountId, setAccountId] = useState('')
  const [accounts, setAccounts] = useState<{ id: string; name: string }[]>([])
  useEffect(() => {
    api.get<{ id: string; name: string }[]>('/brand/accounts')
      .then((rows) => {
        setAccounts(rows)
        setAccountId(rows[0]?.id ?? '')
      })
      .catch(() => setAccounts([]))
  }, [])
  return (
    <AppShell
      role="Brand Platform"
      title="Brand Studio"
      headerExtras={
        <>
          <select
            className="studio-header-select"
            aria-label="Business portfolio"
            value={accountId}
            onChange={(event) => setAccountId(event.target.value)}
          >
            {accounts.length ? accounts.map((account) => (
              <option key={account.id} value={account.id}>{account.name}</option>
            )) : <option value="">No business connected</option>}
          </select>
          <select className="studio-header-select" aria-label="Ad account" defaultValue="" disabled>
            <option value="">Ad accounts unavailable</option>
          </select>
          <Link to="/discover" className="small link studio-marketplace-link">Marketplace</Link>
        </>
      }
      nav={[
        { to: '/brand', label: 'Overview', icon: 'grid', section: 'Marketing' },
        { to: '/brand/campaigns', label: 'Campaigns', icon: 'badge', section: 'Advertising' },
        { to: '/brand/ad-groups', label: 'Ad groups', icon: 'layers', section: 'Advertising' },
        { to: '/brand/ads', label: 'Ads', icon: 'box', section: 'Advertising' },
        { to: '/brand/creative-studio', label: 'Creative studio', icon: 'check', section: 'Creative' },
        { to: '/brand/media-library', label: 'Media library', icon: 'apps', section: 'Creative' },
        { to: '/brand/audiences', label: 'Audiences', icon: 'user', section: 'Creative' },
        { to: '/brand/placements', label: 'Placements', icon: 'globe', section: 'Creative' },
        { to: '/brand/creators', label: 'Creator marketplace', icon: 'search', section: 'Creators' },
        { to: '/brand/partnerships', label: 'Partnerships', icon: 'badge', section: 'Creators' },
        { to: '/brand/catalog', label: 'Product catalog', icon: 'box', section: 'Commerce' },
        { to: '/brand/promotions', label: 'Promotions', icon: 'badge', section: 'Commerce' },
        { to: '/brand/leads', label: 'Lead center', icon: 'inbox', section: 'Commerce' },
        { to: '/brand/analytics', label: 'Analytics', icon: 'chart', section: 'Reporting' },
        { to: '/brand/experiments', label: 'Experiments', icon: 'shield', section: 'Reporting' },
        { to: '/brand/billing', label: 'Billing', icon: 'cart', section: 'Account' },
        { to: '/brand/integrations', label: 'Integrations', icon: 'plug', section: 'Account' },
        { to: '/brand/developer', label: 'Developer tools', icon: 'apps', section: 'Account' },
        { to: '/brand/team', label: 'Team & invitations', icon: 'user', section: 'Marketing' },
        ...(seller ? [{ to: '/seller', label: 'Seller Commerce', icon: 'store' as const, section: 'Connected workspace' }] : []),
        { to: '/discover', label: 'Discover', icon: 'search', section: 'MinuteWay' },
      ]}
    >
      <Outlet />
    </AppShell>
  )
}

export function CreatorLayout() {
  return (
    <AppShell
      role="Creator workspace"
      title="Creator Studio"
      nav={[
        { to: '/creator', label: 'Home feed', icon: 'grid', section: 'Creator' },
        { to: '/creator/collaborations', label: 'Collaborations', icon: 'user', section: 'Creator' },
        { to: '/creators', label: 'Creator discovery', icon: 'search', section: 'MinuteWay' },
      ]}
    >
      <Outlet />
    </AppShell>
  )
}

export function AdminLayout() {
  return (
    <AppShell
      role="Platform admin"
      title="Admin console"
      nav={[
        { to: '/admin', label: 'Overview', icon: 'grid' },
        { to: '/admin/sellers', label: 'Sellers', icon: 'store' },
        { to: '/admin/verifications', label: 'Verification queue', icon: 'badge' },
        { to: '/admin/brands', label: 'Brand verification', icon: 'store' },
        { to: '/admin/reports', label: 'Reports', icon: 'flag' },
        { to: '/admin/moderation', label: 'Listings', icon: 'shield' },
        { to: '/admin/campaigns', label: 'Campaign review', icon: 'shield' },
        { to: '/admin/ads', label: 'Sponsored ads', icon: 'badge' },
        { to: '/admin/enquiries', label: 'Enquiries', icon: 'inbox' },
        { to: '/admin/categories', label: 'Categories', icon: 'layers' },
        { to: '/admin/integrations', label: 'Integrations', icon: 'plug' },
        { to: '/admin/apps', label: 'App review', icon: 'apps' },
        { to: '/admin/audit', label: 'Audit log', icon: 'inbox' },
      ]}
    >
      <Outlet />
    </AppShell>
  )
}

export function DeveloperLayout() {
  return (
    <AppShell
      role="Developer"
      title="Developer workspace"
      nav={[
        { to: '/developer/apps', label: 'My apps', icon: 'apps' },
        { to: '/apps', label: 'Marketplace', icon: 'store' },
      ]}
    >
      <Outlet />
    </AppShell>
  )
}

function roleHome(user: { role: string; account_type: string }) {
  if (user.account_type === 'brand') return '/brand'
  if (user.account_type === 'creator') return '/creator'
  if (user.role === 'seller') return '/seller'
  if (user.role === 'admin') return '/admin'
  if (user.role === 'developer') return '/developer'
  return '/'
}

export function CustomerOnly({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth()
  if (loading) {
    return (
      <div className="container section">
        <div className="empty">
          <Spinner dark />
        </div>
      </div>
    )
  }
  if (user && (user.role !== 'customer' || user.account_type !== 'customer')) return <Navigate to={roleHome(user)} replace />
  return <>{children}</>
}

export function RequireAuth({ children, roles, loginPath = '/auth' }: { children: React.ReactNode; roles?: string[]; loginPath?: string }) {
  const { user, loading } = useAuth()
  const location = useLocation()
  if (loading) {
    return (
      <div className="container section">
        <div className="empty">
          <Spinner dark />
        </div>
      </div>
    )
  }
  if (!user) return <Navigate to={`${loginPath}?next=${encodeURIComponent(location.pathname)}`} replace />
  if (roles && !roles.includes(user.role) && !roles.includes(user.account_type)) return <Navigate to={roleHome(user)} replace />
  return <>{children}</>
}

export function RequireSeller() {
  const { seller, loading } = useAuth()
  if (loading) {
    return (
      <div className="container section">
        <div className="empty">
          <Spinner dark />
          <div className="mt-1">Loading your shop…</div>
        </div>
      </div>
    )
  }
  if (!seller) return <Navigate to="/seller/onboarding" replace />
  return <Outlet />
}

export function RequireAdmin() {
  return <RequireAuth roles={['admin']}>{<Outlet />}</RequireAuth>
}
