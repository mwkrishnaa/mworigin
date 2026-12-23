import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api, queryString } from '../lib/api'
import { rememberAdClick } from '../lib/ads'
import type { PublicSponsoredAd } from '../lib/types'
import { useApi } from '../lib/useApi'

interface ClickResult {
  event_id: string
  recorded: boolean
  destination_path: string
}

export default function SponsoredAdSlot({
  placement,
  city = '',
  category = '',
}: {
  placement: string
  city?: string
  category?: string
}) {
  const ads = useApi<PublicSponsoredAd[]>(
    `/public/ads${queryString({ placement, city, category })}`,
    [placement, city, category],
  )

  if (!ads.data?.length) return null

  return (
    <section className="card mb-2" aria-label="Sponsored listings">
      <div className="row-between">
        <div>
          <div className="eyebrow">Paid placement</div>
          <h2 style={{ margin: 0 }}>Sponsored</h2>
        </div>
        <span className="badge badge-amber">Sponsored</span>
      </div>
      <div className="grid-3 mt-1">
        {ads.data.map((ad) => <SponsoredAdCard key={ad.creative_id} ad={ad} />)}
      </div>
    </section>
  )
}

function SponsoredAdCard({ ad }: { ad: PublicSponsoredAd }) {
  const navigate = useNavigate()
  const cardRef = useRef<HTMLElement>(null)
  const viewableReported = useRef(false)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    void api.post('/public/ads/events', {
      token: ad.event_token,
      event_type: 'impression',
    }).catch(() => {
      if (active) setError('Impression tracking is temporarily unavailable.')
    })

    const node = cardRef.current
    if (!node || typeof IntersectionObserver === 'undefined') {
      return () => { active = false }
    }

    const observer = new IntersectionObserver((entries) => {
      if (viewableReported.current || !entries.some((entry) => entry.isIntersecting && entry.intersectionRatio >= 0.5)) return
      viewableReported.current = true
      void api.post('/public/ads/events', {
        token: ad.event_token,
        event_type: 'viewable_impression',
      }).catch(() => {
        if (active) setError('Viewable impression tracking is temporarily unavailable.')
      })
    }, { threshold: [0.5] })
    observer.observe(node)
    return () => {
      active = false
      observer.disconnect()
    }
  }, [ad.event_token])

  async function followAd() {
    setError('')
    try {
      const result = await api.post<ClickResult>('/public/ads/click', {
        token: ad.event_token,
        event_type: 'click',
      })
      try {
        rememberAdClick(result.event_id)
      } catch {
        setError('The ad was opened, but conversion attribution could not be saved.')
      }
      navigate(result.destination_path)
    } catch {
      setError('Ad tracking is temporarily unavailable. You can still open the listing directly.')
    }
  }

  return (
    <article ref={cardRef} className="card card-hover">
      <span className="badge badge-amber">Sponsored</span>
      <h3>{ad.headline}</h3>
      <p className="small">{ad.body}</p>
      <div className="small muted">
        {ad.business_name}{ad.product_name ? ` · ${ad.product_name}` : ''}
      </div>
      <button className="btn btn-primary btn-sm mt-1" type="button" onClick={() => void followAd()}>
        {ad.cta_label}
      </button>
      {error ? (
        <div className="small mt-1" role="status">
          {error} <Link className="link" to={ad.destination_path}>Open listing</Link>
        </div>
      ) : null}
    </article>
  )
}
