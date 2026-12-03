/** Shared labels and formats for tables and KPIs. */
export const number = (value: number) => new Intl.NumberFormat('en-GB').format(value)

export function money(amount: string, currency = 'GBP') {
  return new Intl.NumberFormat('en-GB', { style: 'currency', currency }).format(Number(amount))
}

export function dateTime(iso: string) {
  return new Intl.DateTimeFormat('en-GB', { dateStyle: 'medium', timeStyle: 'short' })
    .format(new Date(iso))
}

export function shortDate(iso: string) {
  return new Intl.DateTimeFormat('en-GB', { weekday: 'short', timeZone: 'UTC' })
    .format(new Date(iso))
}

export const shortId = (id: string) => id.slice(0, 8).toUpperCase()

export const titleCase = (value: string) =>
  value ? value[0].toUpperCase() + value.slice(1).replaceAll('_', ' ') : ''
