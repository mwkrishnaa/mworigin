import { describe, expect, it } from 'vitest'
import { SELLER_WORKSPACE_ROUTES } from './Crm'

describe('Seller Workspace route map', () => {
  it('contains the unified workspace navigation destinations', () => {
    expect(new Set(SELLER_WORKSPACE_ROUTES).size).toBe(SELLER_WORKSPACE_ROUTES.length)
    expect(SELLER_WORKSPACE_ROUTES).toContain('/seller/crm')
    expect(SELLER_WORKSPACE_ROUTES).toContain('/seller/leads')
    expect(SELLER_WORKSPACE_ROUTES).toContain('/seller/orders')
  })

  it('links Brand Studio rather than duplicating it under Seller routes', () => {
    expect(SELLER_WORKSPACE_ROUTES).toContain('/brand')
  })
})
