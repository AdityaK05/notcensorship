import { useCallback, useState } from 'react'

export type Settings = {
  model: string
  temperature: number
  instructions: string
  /** Let Ollama add the system prompt that ships with the model. */
  modelPrompt: boolean
  /** Tokens the model can read at once; 0 leaves it to Ollama. */
  contextLength: number
  updateModels: boolean
  modelsUpdated: number
  checkForUpdates: boolean
}
type Stats = { tokens: number | null; seconds: number | null; reason: string | null }
export type Attachment = { name: string; text: string }
export type Turn = {
  id: string
  role: 'user' | 'assistant'
  content: string
  /** Base64 JPEG, without the data: prefix. */
  images?: string[]
  files?: Attachment[]
  thinking?: string
  stats?: Stats
  error?: string
  stopped?: boolean
  truncated?: boolean
}

const DEFAULTS: Settings = {
  model: '',
  temperature: 0.7,
  instructions: '',
  modelPrompt: false,
  contextLength: 0,
  updateModels: false,
  modelsUpdated: 0,
  checkForUpdates: false,
}
const SETTINGS_KEY = 'notcensorship.settings'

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
    // Storage is full or blocked: the setting applies for this visit only.
  }
}

const isObject = (value: unknown) => typeof value === 'object' && value !== null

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
