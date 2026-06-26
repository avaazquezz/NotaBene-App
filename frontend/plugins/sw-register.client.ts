// Register the NotaBene service worker for PWA/offline support
export default defineNuxtPlugin(() => {
  if ('serviceWorker' in navigator) {
    navigator.serviceWorker.register('/sw.js', { scope: '/' }).catch(() => {
      // SW registration failure is non-critical — app still works online
    })
  }
})
