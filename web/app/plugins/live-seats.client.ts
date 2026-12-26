import type { SeatsUpdate } from '~/types/api'

export default defineNuxtPlugin(() => {
    const live = useLiveSeats()
    const connection = useLiveConnection()

    onNuxtReady(() => {
        const stream = liveStream('/api/live/seats', {
            snapshot: (data) => {
                const items: SeatsUpdate[] = JSON.parse(data)
                const fresh = Object.fromEntries(items.map(item => [item.event_id, item]))
                // события, которых нет в снимке, больше не в потоке (отменили, отклонили, начались):
                // их последнее известное состояние не трогаем
                live.value = { ...live.value, ...fresh }
            },
            seats: (data) => {
                const update: SeatsUpdate = JSON.parse(data)
                live.value[update.event_id] = update
            },
        })

        watch(stream.state, (state) => { connection.value = state }, { immediate: true })
    })
})
