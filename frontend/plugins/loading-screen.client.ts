// Phase 3B — Loading screen shown while Nuxt bootstraps.
// Uses the NotaBene circular logo. Fades out on app:mounted.
export default defineNuxtPlugin({
  name: 'nb-loading-screen',
  enforce: 'pre',
  setup(nuxtApp) {
    const screen = document.createElement('div')
    screen.id = 'nb-loading'
    screen.innerHTML = `
      <svg class="nb-loading-logo" viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <radialGradient id="ls-bg" cx="42%" cy="33%" r="75%">
            <stop offset="0%" stop-color="#2478d0"/>
            <stop offset="60%" stop-color="#0e3e96"/>
            <stop offset="100%" stop-color="#040d2e"/>
          </radialGradient>
          <radialGradient id="ls-shine" cx="38%" cy="28%" r="45%">
            <stop offset="0%" stop-color="rgba(255,255,255,0.22)"/>
            <stop offset="100%" stop-color="rgba(255,255,255,0)"/>
          </radialGradient>
        </defs>
        <circle cx="32" cy="32" r="30" fill="url(#ls-bg)"/>
        <circle cx="32" cy="32" r="30" fill="url(#ls-shine)"/>
        <circle cx="32" cy="32" r="29.5" fill="none" stroke="#70baff" stroke-width="1.5" opacity="0.85"/>
        <circle cx="32" cy="32" r="24.5" fill="none" stroke="rgba(100,175,255,0.2)" stroke-width="1"/>
        <circle cx="12" cy="12" r="1.5" fill="rgba(100,175,255,0.45)"/>
        <circle cx="52" cy="12" r="1.5" fill="rgba(100,175,255,0.45)"/>
        <line x1="13.5" y1="12" x2="18" y2="12" stroke="rgba(100,175,255,0.3)" stroke-width="1"/>
        <line x1="46" y1="12" x2="50.5" y2="12" stroke="rgba(100,175,255,0.3)" stroke-width="1"/>
        <text x="32" y="42" text-anchor="middle"
          font-family="Arial Black,Helvetica Neue,Arial,sans-serif"
          font-weight="900" font-size="26" fill="white"
          filter="drop-shadow(0 1px 4px rgba(0,40,160,0.6))">NB</text>
      </svg>
      <p class="nb-loading-text">NotaBene</p>
      <div class="nb-loading-spin"></div>
    `
    document.body.appendChild(screen)

    const start = Date.now()
    const MIN_DISPLAY_MS = 350

    nuxtApp.hook('app:mounted', () => {
      const elapsed = Date.now() - start
      const delay = Math.max(0, MIN_DISPLAY_MS - elapsed)
      setTimeout(() => {
        screen.style.opacity = '0'
        setTimeout(() => screen.parentNode?.removeChild(screen), 460)
      }, delay)
    })
  },
})
