import { useCallback, useRef, useState } from 'react'
import { api, ApiError, type UpdateSummary } from './api'

type State = {
  running: boolean
  model: string
  status: string
  completed: number
  total: number
  summary?: UpdateSummary
  error: string
}
const IDLE: State = { running: false, model: '', status: '', completed: 0, total: 0, error: '' }

/** Lives in the app shell so an update survives switching pages. */
export function useModelUpdate(onDone: () => void) {
  const [state, setState] = useState<State>(IDLE)
  const controller = useRef<AbortController>(null)
  const done = useRef(onDone)
  done.current = onDone

  const start = useCallback(async () => {
    controller.current?.abort()
    const abort = new AbortController()
    controller.current = abort
    setState({ ...IDLE, running: true })
    try {
      await api.updateModels(abort.signal, (event) => {
        if (event.type === 'done') {
          setState({ ...IDLE, summary: event })
          return
        }
        setState({
          ...IDLE,
          running: true,
          model: event.model,
          status: event.status,
          completed: event.completed ?? 0,
          total: event.total ?? 0,
        })
      })
      done.current()
    } catch (caught) {
      if (abort.signal.aborted) return
      setState({ ...IDLE, error: caught instanceof ApiError ? caught.message : 'Something went wrong.' })
    }
  }, [])

  const cancel = useCallback(() => {
    controller.current?.abort()
    setState(IDLE)
  }, [])

  return { ...state, start, cancel }
}

export type ModelUpdate = ReturnType<typeof useModelUpdate>
