export default defineEventHandler(async (event) => {
  const body = await readBody(event)

  const created = await callApi(event, '/api/auth/register', { method: 'POST', body })
  if (created.status !== 201) {
    setResponseStatus(event, created.status)
    return created.data
  }

  // Сразу входим: браузер получает cookie сессии в этом же ответе
  let status = 0
  let user: unknown = null
  try {
    const loggedIn = await callApi(event, '/api/auth/login', {
      method: 'POST',
      body: { email: body.email, password: body.password },
    })
    status = loggedIn.status
    user = loggedIn.data
  }
  catch {
    // API не ответил (перезапуск, сеть): аккаунт уже создан, но сессии нет
    status = 0
  }

  if (status !== 201) {
    setResponseStatus(event, 502)
    return { detail: 'Аккаунт создан, но войти автоматически не удалось. Войдите на странице входа.' }
  }

  setResponseStatus(event, 201)
  return user
})
