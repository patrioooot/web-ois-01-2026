<script setup lang="ts">
import type { User } from '~/types/api'

const route = useRoute()
const user = useUser()

const fullName = ref('')
const email = ref('')
const password = ref('')

const errors = reactive<{ full_name?: string, email?: string, password?: string }>({})
const commonError = ref('')
const pending = ref(false)

const next = computed(() => safeNext(route.query.next))

type ValidationItem = { loc?: (string | number)[], msg?: string }

function clearErrors() {
  errors.full_name = undefined
  errors.email = undefined
  errors.password = undefined
  commonError.value = ''
}

function showError(e: unknown) {
  const status = (e as { status?: number, statusCode?: number }).status ?? (e as { statusCode?: number }).statusCode
  const detail = (e as { data?: { detail?: unknown } }).data?.detail

  if (status === 409) {
    errors.email = 'Этот email уже зарегистрирован'
    return
  }
  if (status === 422 && Array.isArray(detail)) {
    for (const item of detail as ValidationItem[]) {
      const field = String(item.loc?.[item.loc.length - 1] ?? '')
      const msg = String(item.msg ?? '')
      if (field === 'password') errors.password = 'Пароль — не короче 15 символов'
      else if (field === 'email') errors.email = 'Проверьте адрес почты'
      else if (field === 'full_name') errors.full_name = msg.includes('at least 2') ? 'Имя — не короче 2 символов' : 'Проверьте имя'
      else commonError.value = msg.replace(/^Value error, /, '')
    }
    if (!errors.email && !errors.password && !errors.full_name && !commonError.value) {
      commonError.value = apiErrorMessage(e)
    }
    return
  }
  commonError.value = apiErrorMessage(e)
}

async function submit() {
  clearErrors()
  pending.value = true
  try {
    user.value = await $fetch<User>('/bff/register', {
      method: 'POST',
      body: { full_name: fullName.value, email: email.value, password: password.value },
    })
    await navigateTo(next.value)
  }
  catch (e) {
    showError(e)
  }
  finally {
    pending.value = false
  }
}

useSeoMeta({ title: 'Регистрация', robots: 'noindex' })
</script>

<template>
  <form class="form" @submit.prevent="submit">
    <h1>Регистрация</h1>

    <label class="field">
      <span>Имя</span>
      <input v-model.trim="fullName" autocomplete="name" required minlength="2" maxlength="200">
      <p v-if="errors.full_name" class="form__error" role="alert">{{ errors.full_name }}</p>
    </label>

    <label class="field">
      <span>Email</span>
      <input v-model.trim="email" type="email" autocomplete="email" required>
      <p v-if="errors.email" class="form__error" role="alert">{{ errors.email }}</p>
    </label>

    <label class="field">
      <span>Пароль</span>
      <input v-model="password" type="password" autocomplete="new-password" required minlength="15" maxlength="128">
      <span class="form__hint">Не короче 15 символов</span>
      <p v-if="errors.password" class="form__error" role="alert">{{ errors.password }}</p>
    </label>

    <p v-if="commonError" class="form__error" role="alert">{{ commonError }}</p>
    <button class="button" :disabled="pending">{{ pending ? 'Регистрируем…' : 'Зарегистрироваться' }}</button>
    <p class="form__switch">Уже есть аккаунт? <NuxtLink :to="{ path: '/login', query: next !== '/' ? { next } : {} }">Войти</NuxtLink></p>
  </form>
</template>
