import { useRef, useState } from 'react'
import { api, ApiError } from './api'

type State = {
  name: string
  status: string
  completed: number
  total: number
  done: boolean
  error: string
}
const IDLE: State = { name: '', status: '', completed: 0, total: 0, done: false, error: '' }

/** Lives in the app shell so a download survives switching pages. */
export function usePull(onDone: (name: string) => void) {
  const [state, setState] = useState<State>(IDLE)
  const controller = useRef<AbortController>(null)

  const start = async (name: string) => {
    controller.current?.abort()
    const abort = new AbortController()
    controller.current = abort
    setState({ ...IDLE, name, status: 'starting' })
    try {
      await api.pull(name, abort.signal, (event) => {
        if (event.type !== 'progress') return
        setState({
          ...IDLE,
          name,
          status: event.status,
          completed: event.completed ?? 0,
          total: event.total ?? 0,
        })
      })
      setState({ ...IDLE, name, done: true })
      onDone(name)
    } catch (caught) {
      if (abort.signal.aborted) return
      const error = caught instanceof ApiError ? caught.message : 'Something went wrong.'
      setState({ ...IDLE, name, error })
    }
  }

  const cancel = () => {
    controller.current?.abort()
    setState(IDLE)
  }

  return { ...state, start, cancel }
}

export type Pull = ReturnType<typeof usePull>
