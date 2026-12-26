import type { EventItem, User } from '~/types/api'

export function canManageEvent(user: User | null, event: EventItem): boolean {
  if (!user) return false
  if (user.role === 'admin') return true
  return user.role === 'organizer' && user.clubs.some(club => club.id === event.club.id)
}
