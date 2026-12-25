const TIME_ZONE = 'Asia/Tomsk'

const dayMonth = new Intl.DateTimeFormat('ru-RU', { timeZone: TIME_ZONE, day: 'numeric', month: 'long' })
const weekday = new Intl.DateTimeFormat('ru-RU', { timeZone: TIME_ZONE, weekday: 'short' })
const hourMinute = new Intl.DateTimeFormat('ru-RU', { timeZone: TIME_ZONE, hour: '2-digit', minute: '2-digit' })
const plural = new Intl.PluralRules('ru-RU')

const isoDate = new Intl.DateTimeFormat('en-CA', { timeZone: TIME_ZONE })
const hourMinute24 = new Intl.DateTimeFormat('en-GB', { timeZone: TIME_ZONE, hour: '2-digit', minute: '2-digit', hourCycle: 'h23' })

export function formatDate(iso: string): string {
  const date = new Date(iso)
  return `${dayMonth.format(date)}, ${weekday.format(date)}`
}

export function formatTimeRange(startIso: string, endIso: string): string {
  return `${hourMinute.format(new Date(startIso))}–${hourMinute.format(new Date(endIso))}`
}

export function seatsLabel(free: number): string {
  if (free <= 0) return 'мест нет'
  const word = { one: 'место', few: 'места', many: 'мест', other: 'места' }[plural.select(free)] ?? 'мест'
  return `осталось ${free} ${word}`
}

export function tomskDate(iso: string): string {
  return isoDate.format(new Date(iso))
}

export function tomskTime(iso: string): string {
  return hourMinute24.format(new Date(iso))
}

export function formatDateTime(iso: string): string {
  return `${formatDate(iso)}, ${hourMinute24.format(new Date(iso))}`
}
