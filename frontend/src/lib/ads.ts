export interface AdSlotSettings {
  enabled: boolean
  consentReady: boolean
  consentGranted: boolean
  clientId: string
  slotId: string
  pathname: string
}

export interface ResolvedAdSlot {
  clientId: string
  slotId: string
}

const adClickStorageKey = 'mw:ad-click-id'

export function rememberAdClick(eventId: string) {
  sessionStorage.setItem(adClickStorageKey, eventId)
}

export function currentAdClickId(): string {
  return sessionStorage.getItem(adClickStorageKey) ?? ''
}

export function clearAdClick() {
  sessionStorage.removeItem(adClickStorageKey)
}

const editorialPaths = new Set([
  '/resources/compare-supplier-quotes',
  '/resources/catalogue-checklist',
  '/resources/creator-campaign-brief',
])

export function resolveAdSlot(settings: AdSlotSettings): ResolvedAdSlot | null {
  if (!settings.enabled || !settings.consentReady || !settings.consentGranted || !editorialPaths.has(settings.pathname)) return null
  if (!/^ca-pub-\d{10,24}$/.test(settings.clientId) || !/^\d{6,20}$/.test(settings.slotId)) return null
  return { clientId: settings.clientId, slotId: settings.slotId }
}
