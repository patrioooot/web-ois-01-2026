import type { Ref } from 'vue'

export type StreamState = 'online' | 'reconnecting'

export interface LiveStream {
  state: Ref<StreamState>
  open: () => void
  close: () => void
  destroy: () => void
}

const HIDDEN_CLOSE_MS = 60_000
const REOPEN_MS = 3_000

/**
 * EventSource с двумя заботами:
 *  - состояние связи для индикатора в шапке: 'online' | 'reconnecting';
 *  - скрытая вкладка больше минуты отпускает соединение, при возвращении — открывает заново.
 */
export function liveStream(url: string, handlers: Record<string, (data: string) => void>): LiveStream {
  const state = ref<StreamState>('reconnecting')
  let source: EventSource | null = null
  let hiddenTimer: ReturnType<typeof setTimeout> | undefined
  let reopenTimer: ReturnType<typeof setTimeout> | undefined

  function open() {
    clearTimeout(reopenTimer)
    reopenTimer = undefined
    if (source) return

    const es = new EventSource(url)
    source = es
    state.value = 'reconnecting'

    es.addEventListener('open', () => {
      if (source === es) state.value = 'online'
    })

    es.addEventListener('error', () => {
      if (source !== es) return
      state.value = 'reconnecting'
      // Пока readyState === CONNECTING (0), браузер переподключается сам — с задержкой из retry.
      // Если соединение закрыто окончательно (CLOSED, 2), EventSource больше не пробует: открываем заново.
      if (es.readyState === EventSource.CLOSED) {
        source = null
        es.close()
        reopenTimer = setTimeout(open, REOPEN_MS)
      }
    })

    for (const [event, handler] of Object.entries(handlers)) {
      es.addEventListener(event, (message) => handler((message as MessageEvent<string>).data))
    }
  }

  function close() {
    clearTimeout(reopenTimer)
    reopenTimer = undefined
    const es = source
    source = null
    es?.close()
  }

  function onVisibilityChange() {
    if (document.visibilityState === 'hidden') {
      clearTimeout(hiddenTimer)
      hiddenTimer = setTimeout(() => {
        if (document.visibilityState === 'hidden') close()
      }, HIDDEN_CLOSE_MS)
    } else {
      clearTimeout(hiddenTimer)
      hiddenTimer = undefined
      open()
    }
  }

  open()
  document.addEventListener('visibilitychange', onVisibilityChange)

  return {
    state,
    open,
    close,
    destroy() {
      document.removeEventListener('visibilitychange', onVisibilityChange)
      clearTimeout(hiddenTimer)
      close()
    },
  }
}
