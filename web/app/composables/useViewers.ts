import type { MaybeRefOrGetter } from 'vue'
import type { ViewersUpdate } from '~/types/api'
import type { LiveStream } from '~/utils/live'

/** «Сейчас смотрят»: число зрителей мероприятия из потока, пока страница открыта. */
export function useViewers(eventId: MaybeRefOrGetter<number | string>) {
  const count = ref<number | null>(null)
  let stream: LiveStream | null = null

  onMounted(() => {
    stream = liveStream(`/api/live/events/${toValue(eventId)}/viewers`, {
      viewers: (data) => {
        count.value = (JSON.parse(data) as ViewersUpdate).count
      },
    })
  })

  onBeforeUnmount(() => {
    stream?.destroy()
    stream = null
  })

  return count
}
