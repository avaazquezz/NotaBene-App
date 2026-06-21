// Phase 3B — Loading screen shown while Nuxt bootstraps and auth restores.
// Removed with a fade on app:mounted to avoid flash of unauthenticated content.
export default defineNuxtPlugin({
  name: 'nb-loading-screen',
  enforce: 'pre',
  setup(nuxtApp) {
    const screen = document.createElement('div')
    screen.id = 'nb-loading'
    screen.innerHTML = `
      <svg class="nb-loading-logo" viewBox="0 0 48 48" fill="none">
        <rect x="4" y="4" width="40" height="40" rx="12"
          fill="rgba(0,212,255,0.10)" stroke="rgba(0,212,255,0.35)" stroke-width="1.5"/>
        <path d="M14 14h4l6 10 6-10h4v20h-4V21l-6 9-6-9v13h-4z" fill="#00d4ff"/>
      </svg>
      <p class="nb-loading-text">NotaBene</p>
      <div class="nb-loading-spin"></div>
    `
    document.body.appendChild(screen)

    const start = Date.now()
    const MIN_DISPLAY_MS = 300

    nuxtApp.hook('app:mounted', () => {
      const elapsed = Date.now() - start
      const delay = Math.max(0, MIN_DISPLAY_MS - elapsed)
      setTimeout(() => {
        screen.style.transition = 'opacity 0.4s ease'
        screen.style.opacity = '0'
        setTimeout(() => screen.parentNode?.removeChild(screen), 420)
      }, delay)
    })
  },
})
