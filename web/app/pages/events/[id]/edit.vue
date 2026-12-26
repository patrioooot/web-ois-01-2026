<script setup lang="ts">
import type { Club, EventItem, Room } from '~/types/api'

definePageMeta({ middleware: 'organizer' })
useSeoMeta({ title: 'Изменение мероприятия', robots: 'noindex' })

const route = useRoute()
const user = useUser()

const { data: event, error } = await useFetch<EventItem>(() => `/api/events/${route.params.id}`)

if (error.value) {
  const notFound = error.value.status === 404 || error.value.status === 422
  throw createError({
    status: notFound ? 404 : 502,
    statusText: notFound ? 'Not Found' : 'Bad Gateway',
    message: notFound ? 'Такого мероприятия нет' : 'Не удалось загрузить мероприятие',
    fatal: true,
  })
}

if (!event.value || !canManageEvent(user.value, event.value)) {
  throw createError({
    status: 403,
    statusText: 'Forbidden',
    message: 'Менять мероприятие могут организаторы его клуба и администратор',
    fatal: true,
  })
}

const { data: options } = await useFetch<{ clubs: Club[], rooms: Room[] }>('/bff/event-form')
</script>

<template>
  <div>
    <h1>Изменить мероприятие</h1>
    <EventForm v-if="event && options" :event="event" :clubs="options.clubs" :rooms="options.rooms" />
  </div>
</template>
