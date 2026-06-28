// ─────────────────────────────────────────────────────────────────────────────
// NotaBene Frontend — nuxt.config.ts
// Branch 3: auth-frontend — SSR, Pinia, i18n, runtimeConfig
// ─────────────────────────────────────────────────────────────────────────────

export default defineNuxtConfig({
  devtools: { enabled: false },
  ssr: false,

  // Workaround for @nuxt/vite-builder 3.21.x bug: resolveServerEntry() looks for
  // rollupOptions.input.server in the client config (which only has input.entry).
  // Adding .server = .entry makes it find a valid path and not throw.
  hooks: {
    'vite:extendConfig'(config, { isClient }) {
      if (!isClient) return
      const input = config.build?.rollupOptions?.input
      if (input && !Array.isArray(input) && typeof input !== 'string') {
        const inp = input as Record<string, string>
        if (inp.entry && !inp.server) inp.server = inp.entry
      }
    },
  },

  app: {
    head: {
      title: 'Lab NotaBene App',
      htmlAttrs: { lang: 'fr' },
      meta: [
        { charset: 'utf-8' },
        { name: 'viewport', content: 'width=device-width, initial-scale=1, viewport-fit=cover' },
        { name: 'description', content: 'Cahier de laboratoire numérique pour les équipes de recherche universitaire' },
        { name: 'theme-color', content: '#070f1a' },
        { name: 'apple-mobile-web-app-capable', content: 'yes' },
        { name: 'apple-mobile-web-app-status-bar-style', content: 'black-translucent' },
        { name: 'apple-mobile-web-app-title', content: 'NotaBene' },
        { name: 'msapplication-TileColor', content: '#070f1a' },
        { name: 'color-scheme', content: 'dark' },
      ],
      link: [
        { rel: 'icon', type: 'image/svg+xml', href: '/favicon.svg' },
        { rel: 'icon', type: 'image/x-icon', href: '/favicon.svg' },
        { rel: 'apple-touch-icon', href: '/logo.svg' },
        { rel: 'manifest', href: '/site.webmanifest' },
      ],
    },
  },

  modules: ['@pinia/nuxt', '@nuxtjs/i18n'],

  components: {
    dirs: [{ path: '~/components', pathPrefix: false }],
  },

  // Lazy-load heavy pages via route-level code splitting
  experimental: {
    payloadExtraction: false,
  },

  vite: {
    server: {
      // In Docker, Nuxt serves on port 3000. Vite's HMR client defaults to port 5173
      // (its own standalone server port), which is not exposed. Force the browser to
      // connect HMR WebSocket through the same port as the app.
      hmr: { clientPort: 3000 },
    },
    build: {
      rollupOptions: {
        output: {
          manualChunks(id) {
            if (id.includes('chart.js') || id.includes('chartjs')) return 'charts'
            if (id.includes('/pages/admin/')) return 'admin'
            if (id.includes('/pages/experiments/')) return 'experiments'
          },
        },
      },
    },
  },

  css: ['~/assets/css/main.css', '~/assets/css/admin.css'],

  i18n: {
    locales: [
      { code: 'fr', file: 'fr.json', name: 'Français' },
      { code: 'en', file: 'en.json', name: 'English' },
      { code: 'es', file: 'es.json', name: 'Español' },
    ],
    defaultLocale: 'fr',
    lazy: true,
    langDir: 'locales/',
    strategy: 'no_prefix',
    restructureDir: false,
    bundle: {
      optimizeTranslationDirective: false,
    },
  },

  runtimeConfig: {
    // Server-side only (SSR uses Docker internal network)
    apiInternalUrl: process.env.NUXT_API_INTERNAL_URL || 'http://localhost:8000',
    public: {
      apiBase: process.env.NUXT_PUBLIC_API_BASE || 'http://localhost:8000',
    },
  },
})
