import { useState } from 'react'
import { Link } from 'react-router-dom'
import { EmptyState, ErrorNote, PageLoader, StatusBadge } from '../../components/ui'
import type { CreatorSocialPost, PublicCreatorProfile } from '../../lib/types'
import { useApi } from '../../lib/useApi'

export default function CreatorDiscovery() {
  const [filters, setFilters] = useState({ q: '', category: '', location: '', platform: '' })
  const [search, setSearch] = useState(filters)
  const query = new URLSearchParams(Object.entries(search).filter(([, value]) => value).map(([key, value]) => [key, value]))
  const profiles = useApi<PublicCreatorProfile[]>(`/public/creator-profiles${query.size ? `?${query}` : ''}`, [query.toString()])
  const posts = useApi<CreatorSocialPost[]>('/public/creator-posts')

  function submit(event: React.FormEvent) {
    event.preventDefault()
    setSearch(filters)
  }

  return (
    <div className="container section">
      <div className="breadcrumbs"><Link to="/">MinuteWay</Link> / Creator discovery</div>
      <div className="page-head">
        <div><h1>Discover creators</h1><p>Browse profiles and content creators have chosen to make discoverable.</p></div>
        <Link className="btn btn-primary" to="/creator/login">Creator Platform</Link>
      </div>
      <form className="card row mb-2" onSubmit={submit}>
        <label className="field grow">Name or username<input value={filters.q} onChange={(event) => setFilters({ ...filters, q: event.target.value })} /></label>
        <label className="field grow">Category<input value={filters.category} onChange={(event) => setFilters({ ...filters, category: event.target.value })} /></label>
        <label className="field grow">Location<input value={filters.location} onChange={(event) => setFilters({ ...filters, location: event.target.value })} /></label>
        <label className="field">Platform
          <select value={filters.platform} onChange={(event) => setFilters({ ...filters, platform: event.target.value })}>
            <option value="">All platforms</option>
            {['instagram', 'youtube', 'tiktok', 'facebook', 'other'].map((platform) => <option key={platform}>{platform}</option>)}
          </select>
        </label>
        <button className="btn btn-primary">Search</button>
      </form>

      <section className="mb-2">
        <h2>Creator profiles</h2>
        <ErrorNote message={profiles.error} />
        {profiles.loading ? <PageLoader /> : profiles.data?.length ? (
          <div className="grid-2">
            {profiles.data.map((profile) => (
              <article className="card" key={profile.id}>
                <h3><Link to={`/creators/${profile.id}`}>{profile.display_name}</Link></h3>
                <div className="small muted">@{profile.username}</div>
                <div className="small muted">{profile.category}{profile.location ? ` · ${profile.location}` : ''}</div>
                <p>{profile.bio || 'Creator profile'}</p>
                {profile.portfolio_url ? <a href={profile.portfolio_url} target="_blank" rel="noreferrer">Portfolio</a> : null}
                <div className="stack mt-1">
                  {profile.platforms.map((platform) => (
                    <div className="small" key={platform.platform}>
                      <a href={platform.url} target="_blank" rel="noreferrer">{platform.platform} profile</a>
                      {platform.followers !== null ? ` · ${platform.followers.toLocaleString()} followers (self-reported)` : ''}
                    </div>
                  ))}
                </div>
                <p className="small muted">Audience data: {profile.audience_source.replaceAll('_', ' ')}</p>
              </article>
            ))}
          </div>
        ) : <EmptyState title="No discoverable creator profiles match" />}
      </section>

      <section>
        <h2>Approved creator content</h2>
        <ErrorNote message={posts.error} />
        {posts.loading ? <PageLoader /> : posts.data?.length ? (
          <div className="grid-2">
            {posts.data.map((post) => (
              <article className="card" key={post.id}>
                <div className="row-between"><strong>{post.creator_name}</strong><StatusBadge status={post.content_type} /></div>
                <p className="small muted">{post.category}</p>
                <p>{post.caption || 'Creator content'}</p>
                <a href={post.media_url} target="_blank" rel="noreferrer">Open creator media</a>
                {post.expires_at ? <p className="small muted">Story · expires {new Date(post.expires_at).toLocaleString()}</p> : null}
              </article>
            ))}
          </div>
        ) : <EmptyState title="No approved creator content yet" />}
      </section>
    </div>
  )
}
