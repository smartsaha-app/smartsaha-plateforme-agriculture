/**
 * app/composables/useSesilyChat.ts
 *
 * Outils partagés par les écrans de chat Sesily AI :
 *  - renderMarkdown : réponses Markdown → HTML assaini (DOMPurify)
 *  - renderUserText : texte saisi par l'utilisateur, échappé (jamais de HTML)
 *  - describeError  : erreur de /api/v2/smart-assistant/ → message traduit
 *  - useSlowHint    : passe à true quand une réponse tarde (Sesily peut
 *                     prendre plus d'une minute)
 *  - useSesilyQuota : messages gratuits restants (offre Gratuite) et page Pro
 */
import { marked } from 'marked'
import DOMPurify from 'dompurify'
import { ref, computed, watch, onBeforeUnmount, type Ref } from 'vue'
import { useApi } from '~/composables/useApi'

marked.setOptions({ gfm: true, breaks: true })

let hookInstalled = false
function installLinkHook() {
  if (hookInstalled || !import.meta.client) return
  // Les liens des réponses s'ouvrent dans un nouvel onglet, sans accès à la page.
  DOMPurify.addHook('afterSanitizeAttributes', (node: Element) => {
    if (node.tagName === 'A') {
      node.setAttribute('target', '_blank')
      node.setAttribute('rel', 'noopener noreferrer')
    }
  })
  hookInstalled = true
}

function escapeHtml(text: string): string {
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;')
}

export function renderUserText(text: string): string {
  return escapeHtml(text || '').replace(/\n/g, '<br>')
}

export function renderMarkdown(text: string): string {
  if (!text) return ''
  // DOMPurify a besoin du DOM : côté serveur, on se contente d'échapper.
  if (!import.meta.client) return renderUserText(text)
  installLinkHook()
  const html = marked.parse(text, { async: false }) as string
  return DOMPurify.sanitize(html, { USE_PROFILES: { html: true } })
}

export interface ChatError {
  text: string
  retryable: boolean
  sessionId?: string
  /** Limite de l'offre Gratuite atteinte : proposer de passer Pro. */
  upgrade?: boolean
}

/** Traduit une erreur $fetch de l'endpoint de chat en message pour l'utilisateur. */
export function describeError(err: any, t: (key: string) => string): ChatError {
  const status: number | undefined = err?.status ?? err?.statusCode ?? err?.response?.status
  // Les erreurs de proxy ne sont pas toujours du JSON : data peut être une chaîne.
  const data = typeof err?.data === 'object' && err?.data !== null ? err.data : {}
  const sessionId = data.session_id

  if (!status) return { text: t('sesilyChat.errNetwork'), retryable: true }
  if (status === 429) return { text: t('sesilyChat.errRateLimit'), retryable: false, sessionId }
  if (data.code === 'PLAN_LIMIT_SESILY') {
    return { text: t('sesilyChat.errProRequired'), retryable: false, upgrade: true }
  }

  switch (data.code) {
    case 'invalid':
      return { text: data.error || t('sesilyChat.errUpstream'), retryable: false, sessionId }
    case 'busy':
      return { text: t('sesilyChat.errBusy'), retryable: false, sessionId }
    case 'timeout':
      return { text: t('sesilyChat.errTimeout'), retryable: true, sessionId }
    case 'llm_unavailable':
      return { text: t('sesilyChat.errLlm'), retryable: true, sessionId }
  }
  if (status === 400 && data.error) return { text: data.error, retryable: false, sessionId }
  if (status === 504) return { text: t('sesilyChat.errTimeout'), retryable: true, sessionId }
  return { text: t('sesilyChat.errUpstream'), retryable: true, sessionId }
}

/** true après `delayMs` de chargement continu, false dès que le chargement s'arrête. */
export function useSlowHint(isLoading: Ref<boolean>, delayMs = 12000) {
  const isSlow = ref(false)
  let timer: ReturnType<typeof setTimeout> | null = null
  const clear = () => { if (timer) { clearTimeout(timer); timer = null } }

  watch(isLoading, (loading) => {
    clear()
    isSlow.value = false
    if (loading) timer = setTimeout(() => { isSlow.value = true }, delayMs)
  })
  onBeforeUnmount(clear)
  return isSlow
}

export interface SesilyQuota {
  plan: 'FREE' | 'PRO'
  limit: number | null
  used: number | null
  remaining: number | null
}

/**
 * Quota Sesily de l'utilisateur. `update` accepte une réponse ou une erreur de
 * l'endpoint de chat (les deux portent `quota`) ; `refresh` le lit au chargement.
 */
export function useSesilyQuota() {
  const { apiFetch } = useApi()
  const route = useRoute()
  const quota = ref<SesilyQuota | null>(null)

  const isFree = computed(() => quota.value?.plan === 'FREE')
  const isUsedUp = computed(() => isFree.value && quota.value?.remaining === 0)
  // Page « Abonnement » de la barre latérale, selon l'espace courant.
  const upgradePath = computed(() => {
    if (route.path.includes('/organization/')) return '/organization/subscription'
    if (route.path.includes('/seller/')) return '/seller/subscription'
    return '/farmer/subscription'
  })

  function update(source: any) {
    const q = source?.quota ?? source?.data?.quota
    if (q && typeof q === 'object') quota.value = q
  }

  async function refresh() {
    try {
      update(await apiFetch('/api/v2/smart-assistant/sessions/'))
    } catch { /* le quota sera connu au premier message */ }
  }

  return { quota, isFree, isUsedUp, upgradePath, update, refresh }
}
