<script setup lang="ts">
import type { Club, EventPage } from '~/types/api'

const route = useRoute()
const config = useRuntimeConfig()

const { data: club, error } = await useFetch<Club>(() => `/api/clubs/slug/${route.params.slug}`)

if (error.value) {
  const notFound = error.value.status === 404
  throw createError({
    status: notFound ? 404 : 502,
    statusText: notFound ? 'Not Found' : 'Bad Gateway',
    message: notFound ? 'Такого клуба нет' : 'Не удалось загрузить клуб',
    fatal: true,
  })
}

const { data: events, error: eventsError } = await useFetch<EventPage>('/api/events', {
  query: { club_id: club.value?.id, size: 100 },
})

if (eventsError.value) {
  throw createError({
    status: 502,
    statusText: 'Bad Gateway',
    message: 'Не удалось загрузить мероприятия клуба',
    fatal: true,
  })
}

const title = computed(() => club.value?.name ?? '')
const description = computed(() =>
  club.value?.description || `${club.value?.name}: мероприятия клуба`,
)

useSeoMeta({
  title,
  description,
  ogTitle: title,
  ogDescription: description,
  ogImage: `${config.public.siteUrl}/og-default.png`,
  ogImageWidth: 1200,
  ogImageHeight: 630,
  ogUrl: () => `${config.public.siteUrl}/clubs/${route.params.slug}`,
  ogType: 'website',
  ogSiteName: 'WEB-ОИС',
  ogLocale: 'ru_RU',
  twitterCard: 'summary_large_image',
})
</script>

<template>
  <div v-if="club">
    <NuxtLink to="/" class="back">← Вся афиша</NuxtLink>
    <h1>{{ club.name }}</h1>
    <p v-if="club.description" class="club__description">{{ club.description }}</p>

    <p v-if="!events?.items.length" class="empty">У клуба пока нет мероприятий</p>

    <div v-else class="grid">
      <EventCard v-for="event in events.items" :key="event.id" :event="event" />
    </div>
  </div>
</template>
