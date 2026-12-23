import { describe, expect, it } from 'vitest'
import { clearAdClick, currentAdClickId, rememberAdClick, resolveAdSlot } from './ads'

const readySlot = {
  enabled: true,
  consentReady: true,
  consentGranted: true,
  clientId: 'ca-pub-1234567890123456',
  slotId: '1234567890',
  pathname: '/resources/compare-supplier-quotes',
}

describe('resolveAdSlot', () => {
  it('enables a configured slot only on an approved editorial guide', () => {
    expect(resolveAdSlot(readySlot)).toEqual({
      clientId: 'ca-pub-1234567890123456',
      slotId: '1234567890',
    })

    describe('ad click attribution storage', () => {
      it('remembers the latest ad click and clears it after conversion submission', () => {
        rememberAdClick('click-1')
        expect(currentAdClickId()).toBe('click-1')
        rememberAdClick('click-2')
        expect(currentAdClickId()).toBe('click-2')
        clearAdClick()
        expect(currentAdClickId()).toBe('')
      })
    })
  })

  it('keeps publisher ads disabled until account and consent configuration is ready', () => {
    expect(resolveAdSlot({ ...readySlot, enabled: false })).toBeNull()
    expect(resolveAdSlot({ ...readySlot, consentReady: false })).toBeNull()
    expect(resolveAdSlot({ ...readySlot, consentGranted: false })).toBeNull()
  })

  it('does not render ads on product, account, checkout or workspace paths', () => {
    for (const pathname of ['/products/123', '/account/orders', '/site/shop/checkout', '/seller', '/brand']) {
      expect(resolveAdSlot({ ...readySlot, pathname })).toBeNull()
    }
  })

  it('rejects absent or malformed publisher and slot identifiers', () => {
    expect(resolveAdSlot({ ...readySlot, clientId: '' })).toBeNull()
    expect(resolveAdSlot({ ...readySlot, slotId: 'not-a-slot' })).toBeNull()
  })
})
