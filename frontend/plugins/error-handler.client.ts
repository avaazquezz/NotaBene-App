export default defineNuxtPlugin((nuxtApp) => {
  const toast = useToast()

  nuxtApp.vueApp.config.errorHandler = (err, _instance, info) => {
    console.error('[NotaBene] Vue error:', err, info)
    // Don't show toast for navigation errors — they're expected
    if (err instanceof Error && err.message.includes('Navigation cancelled')) return
    toast.error('Une erreur inattendue est survenue.')
  }

  nuxtApp.hook('vue:error', (err) => {
    console.error('[NotaBene] Unhandled error:', err)
  })
})
