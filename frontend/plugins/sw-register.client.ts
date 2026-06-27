// Register the NotaBene service worker — only in production.
// In dev the SW caches Vite's virtual JS modules (served as text/javascript for CSS
// URLs) and returns stale text/css responses on reload, causing MIME type errors.
export default defineNuxtPlugin(() => {
  if (import.meta.dev) return   // skip in development
  if ('serviceWorker' in navigator) {
    navigator.serviceWorker.register('/sw.js', { scope: '/' }).catch(() => {})
  }
})
