import { defineNuxtConfig } from 'nuxt/config'

export default defineNuxtConfig({
  compatibilityDate: '2025-10-01',
  srcDir: 'app',
  devtools: { enabled: true },

  // Leaflet CSS global (controls zoom, popups, tiles)
  css: ['leaflet/dist/leaflet.css', '~/assets/css/sesily-markdown.css'],

  // Pré-bundlés au démarrage : sinon Vite les découvre en pleine navigation,
  // recharge ses dépendances et la page charge deux copies de Vue.
  vite: {
    optimizeDeps: {
      include: ['marked', 'dompurify'],
    },
  },

  modules: [
    '@nuxtjs/tailwindcss',
    '@pinia/nuxt',
    '@nuxtjs/i18n',
  ],

  i18n: {
    locales: [
      { code: 'en', iso: 'en-US', name: 'English', file: 'en.ts' },
      { code: 'fr', iso: 'fr-FR', name: 'Français', file: 'fr.ts' },
      { code: 'mg', iso: 'mg-MG', name: 'Malagasy', file: 'mg.ts' }
    ],
    lazy: true,
    langDir: 'locales',
    defaultLocale: 'fr',
    strategy: 'prefix_except_default',
    detectBrowserLanguage: {
      useCookie: true,
      cookieKey: 'i18n_redirected',
      redirectOn: 'root'
    }
  } as any,

  runtimeConfig: {
    public: {
      apiBase: process.env.NUXT_PUBLIC_API_BASE_URL || 'http://127.0.0.1:8000',
      nasaFirmsKey: process.env.NUXT_PUBLIC_NASA_FIRMS_KEY || '',
      stripePublishableKey: process.env.NUXT_PUBLIC_STRIPE_PUBLISHABLE_KEY || ''
    }
  }
})