// ─────────────────────────────────────────────────────────────────────────────
// NotaBene Frontend — nuxt.config.ts
//
// Branch 0: minimal config so the container starts cleanly.
// Branch 3 (auth-frontend) will expand this with modules, i18n, CSS, runtimeConfig.
// ─────────────────────────────────────────────────────────────────────────────

export default defineNuxtConfig({
  devtools: { enabled: false },
  ssr: true,
})
