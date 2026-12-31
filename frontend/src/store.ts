import { useCallback, useState } from 'react'

export type Settings = {
  model: string
  temperature: number
  instructions: string
  /** Let Ollama add the system prompt that ships with the model. */
  modelPrompt: boolean
}
type Stats = { tokens: number | null; seconds: number | null; reason: string | null }
export type Turn = {
  id: string
  role: 'user' | 'assistant'
  content: string
  thinking?: string
  stats?: Stats
  error?: string
  stopped?: boolean
}

const DEFAULTS: Settings = { model: '', temperature: 0.7, instructions: '', modelPrompt: false }
const SETTINGS_KEY = 'notcensorship.settings'
const CHAT_KEY = 'notcensorship.chat'

function load<T>(key: string, valid: (value: unknown) => boolean, fallback: T): T {
  try {
    const value: unknown = JSON.parse(localStorage.getItem(key) ?? 'null')
    return valid(value) ? (value as T) : fallback
  } catch {
    return fallback
  }
}

function save(key: string, value: unknown) {
  try {
    localStorage.setItem(key, JSON.stringify(value))
  } catch {
    // Storage is full or blocked: the app keeps working for this visit.
  }
}

const isObject = (value: unknown) => typeof value === 'object' && value !== null

export const loadChat = () =>
  load<Turn[]>(CHAT_KEY, Array.isArray, []).filter((turn) => typeof turn?.content === 'string')
export const saveChat = (turns: Turn[]) => save(CHAT_KEY, turns.slice(-200))

export function useSettings() {
  const [settings, setSettings] = useState<Settings>(() => ({
    ...DEFAULTS,
    ...load<Partial<Settings>>(SETTINGS_KEY, isObject, {}),
  }))
  const update = useCallback((change: Partial<Settings>) => {
    setSettings((previous) => {
      const next = { ...previous, ...change }
      save(SETTINGS_KEY, next)
      return next
    })
  }, [])
  return [settings, update] as const
}
