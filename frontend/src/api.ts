export type Health = {
  version: string
  ollama: { reachable: boolean; url: string; loopback: boolean; version?: string; error?: string }
}
export type Model = { name: string; size: number | null; remote: boolean }
export type ChatMessage = {
  role: 'system' | 'user' | 'assistant'
  content: string
  images?: string[]
}
export type ModelInfo = {
  system: string
  messages: { role: string; content: string }[]
  vision: boolean
  context_length: number | null
}
export type Release = { current: string; latest: string; newer: boolean; url: string }
type ChatRequest = {
  model: string
  messages: ChatMessage[]
  temperature: number
  builtin_prompt: boolean
  context_length?: number
}
type ChatEvent =
  | { type: 'token'; content: string; thinking: string }
  | {
      type: 'done'
      tokens: number | null
      seconds: number | null
      reason: string | null
      truncated: boolean
    }
type Progress = {
  type: 'progress'
  status: string
  completed: number | null
  total: number | null
}
type PullEvent = Progress | { type: 'done' }
export type UpdateSummary = {
  type: 'done'
  checked: number
  updated: string[]
  failed: { model: string; message: string }[]
}
type UpdateEvent = (Progress & { model: string }) | UpdateSummary
type Failure = { type: 'error'; code: string; message: string }

export class ApiError extends Error {
  code: string
  constructor(code: string, message: string) {
    super(message)
    this.code = code
  }
}

const OFFLINE = 'The !Censorship server did not respond. Is it still running?'

async function send(path: string, body?: unknown, signal?: AbortSignal): Promise<Response> {
  let response: Response
  try {
    response = await fetch(path, {
      method: body === undefined ? 'GET' : 'POST',
      headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body),
      signal,
    })
  } catch (caught) {
    if (signal?.aborted) throw caught
    throw new ApiError('network', OFFLINE)
  }
  if (!response.ok) {
    const data = await response.json().catch(() => null)
    throw new ApiError(
      data?.error?.code ?? 'http_error',
      data?.error?.message ?? `The server returned HTTP ${response.status}.`,
    )
  }
  return response
}

/** Read one JSON event per line until the stream ends. */
async function stream<T extends { type: string }>(
  path: string,
  body: unknown,
  signal: AbortSignal,
  onEvent: (event: T) => void,
): Promise<void> {
  const response = await send(path, body, signal)
  const reader = response.body!.pipeThrough(new TextDecoderStream()).getReader()
  let buffer = ''
  let finished = false
  for (;;) {
    let chunk
    try {
      chunk = await reader.read()
    } catch (caught) {
      if (signal.aborted) throw caught
      throw new ApiError('network', OFFLINE)
    }
    if (chunk.done) break
    buffer += chunk.value
    const lines = buffer.split('\n')
    buffer = lines.pop()!
    for (const line of lines.filter(Boolean)) {
      const event = JSON.parse(line) as T | Failure
      if (event.type === 'error') {
        const failure = event as Failure
        throw new ApiError(failure.code, failure.message)
      }
      finished ||= event.type === 'done'
      onEvent(event as T)
    }
  }
  if (!finished) throw new ApiError('incomplete', 'The reply ended early.')
}

export const api = {
  health: async (): Promise<Health> => (await send('/health')).json(),
  models: async (): Promise<Model[]> => (await send('/api/models')).json(),
  info: async (model: string): Promise<ModelInfo> =>
    (await send(`/api/models/info?model=${encodeURIComponent(model)}`)).json(),
  release: async (): Promise<Release> => (await send('/api/update')).json(),
  remove: async (model: string): Promise<void> => {
    await send('/api/delete', { model })
  },
  chat: (body: ChatRequest, signal: AbortSignal, onEvent: (event: ChatEvent) => void) =>
    stream('/api/chat', body, signal, onEvent),
  pull: (name: string, signal: AbortSignal, onEvent: (event: PullEvent) => void) =>
    stream('/api/pull', { name }, signal, onEvent),
  updateModels: (signal: AbortSignal, onEvent: (event: UpdateEvent) => void) =>
    stream('/api/models/update', {}, signal, onEvent),
}
