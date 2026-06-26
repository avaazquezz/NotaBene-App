/**
 * Centralised locale-aware date formatting.
 * Maps the active i18n locale to the correct BCP-47 tag so dates
 * always render in the user's chosen language.
 *
 * fr → fr-FR  |  es → es-ES  |  en → en-GB
 */
export function useI18nDate() {
  const { locale } = useI18n()

  const tag = computed<string>(() => {
    if (locale.value === 'fr') return 'fr-FR'
    if (locale.value === 'es') return 'es-ES'
    return 'en-GB'
  })

  /** Format date-only (e.g. "26 juin 2026" / "26 jun 2026" / "26 Jun 2026") */
  function fmtDate(d: string | Date | null | undefined, opts?: Intl.DateTimeFormatOptions): string {
    if (!d) return '—'
    const date = typeof d === 'string' ? new Date(d) : d
    return new Intl.DateTimeFormat(tag.value, opts ?? { day: '2-digit', month: 'short', year: 'numeric' }).format(date)
  }

  /** Format date + time (e.g. "26/06/2026 14:30") */
  function fmtDateTime(d: string | Date | null | undefined): string {
    if (!d) return '—'
    const date = typeof d === 'string' ? new Date(d) : d
    return new Intl.DateTimeFormat(tag.value, { dateStyle: 'short', timeStyle: 'short' }).format(date)
  }

  /** Format date short: day + month only (e.g. "26 juin" / "26 jun" / "26 Jun") */
  function fmtDateShort(d: string | Date | null | undefined): string {
    if (!d) return '—'
    const date = typeof d === 'string' ? new Date(d) : d
    return new Intl.DateTimeFormat(tag.value, { day: '2-digit', month: 'short' }).format(date)
  }

  /** Voice recognition language code */
  const voiceLang = computed<string>(() => {
    if (locale.value === 'fr') return 'fr-FR'
    if (locale.value === 'es') return 'es-ES'
    return 'en-US'
  })

  return { tag, fmtDate, fmtDateTime, fmtDateShort, voiceLang }
}
