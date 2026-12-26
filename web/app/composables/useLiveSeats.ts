import type { MaybeRefOrGetter } from 'vue'
import type { EventItem, SeatsUpdate } from '~/types/api'

export const useLiveSeats = () => useState<Record<number, SeatsUpdate>>('live-seats', () => ({}))

export type ConnectionState = 'online' | 'reconnecting'

// ставит плагин потока мест; шапка читает и рисует индикатор
export const useLiveConnection = () => useState<ConnectionState>('live-connection', () => 'reconnecting')

export function useFreeSeats(event: MaybeRefOrGetter<Pick<EventItem, 'id' | 'free_seats'>>) {
    const live = useLiveSeats()
    return computed(() => {
        const { id, free_seats } = toValue(event)
        return live.value[id]?.free_seats ?? free_seats
    })
}

export function useEventStatus(event: MaybeRefOrGetter<Pick<EventItem, 'id' | 'status'>>) {
    const live = useLiveSeats()
    return computed(() => {
        const { id, status } = toValue(event)
        return live.value[id]?.status ?? status
    })
}

export function useEventCapacity(event: MaybeRefOrGetter<Pick<EventItem, 'id' | 'capacity'>>) {
    const live = useLiveSeats()
    return computed(() => {
        const { id, capacity } = toValue(event)
        return live.value[id]?.capacity ?? capacity
    })
}
