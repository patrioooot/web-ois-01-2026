<script setup lang="ts">
import type { EventItem, Participant } from '~/types/api'

const props = defineProps<{ event: EventItem }>()

// Список запрашивается только в браузере: в HTML страницы от сервера его нет
const { data: participants } = await useFetch<Participant[]>(() => `/bff/events/${props.event.id}/participants`, {
  server: false,
})
</script>

<template>
  <section v-if="participants" class="participants">
    <h2>Участники ({{ participants.length }})</h2>
    <p v-if="!participants.length" class="empty">Пока никто не записался</p>
    <ul v-else class="participants__list">
      <li v-for="p in participants" :key="`${p.user_id}-${p.created_at}`" class="participants__item">
        <span>{{ p.full_name }}</span>
        <time class="participants__time">{{ formatDateTime(p.created_at) }}</time>
      </li>
    </ul>
  </section>
</template>
