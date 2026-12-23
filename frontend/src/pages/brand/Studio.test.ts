import { describe, expect, it } from 'vitest'
import { BRAND_STUDIO_ROUTES } from './Studio'

describe('Brand Studio route map', () => {
  it('includes the primary navigation destinations once', () => {
    expect(new Set(BRAND_STUDIO_ROUTES).size).toBe(BRAND_STUDIO_ROUTES.length)
    expect(BRAND_STUDIO_ROUTES).toContain('/brand/campaigns/new')
    expect(BRAND_STUDIO_ROUTES).toContain('/brand/analytics')
  })

  it('keeps Marketplace routes outside the Brand Studio route map', () => {
    expect(BRAND_STUDIO_ROUTES).not.toContain('/discover')
    expect(BRAND_STUDIO_ROUTES).not.toContain('/seller')
  })
})
