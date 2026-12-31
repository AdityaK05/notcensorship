import type { ChatMessage } from './api'
import type { Turn } from './store'

// The server takes 200 messages and 25 MB; the oldest turns go first.
const MAX_MESSAGES = 200
const MAX_BYTES = 24_000_000

function toMessage({ role, content, files, images }: Turn, vision: boolean): ChatMessage {
  const attached = (files ?? []).map((f) => `File ${f.name}:\n\`\`\`\n${f.text}\n\`\`\``)
  const message: ChatMessage = { role, content: [...attached, content].filter(Boolean).join('\n\n') }
  if (vision && images?.length) message.images = images
  return message
}

export function toMessages(turns: Turn[], instructions: string, vision: boolean): ChatMessage[] {
  const messages = turns
    .map((turn) => toMessage(turn, vision))
    .filter((message) => message.content || message.images)
  if (instructions.trim()) messages.unshift({ role: 'system', content: instructions })
  const fixed = instructions.trim() ? 1 : 0
  const sizes = messages.map((m) => new TextEncoder().encode(JSON.stringify(m)).length)
  let total = sizes.reduce((sum, size) => sum + size, 0)
  while (messages.length > fixed + 1 && (messages.length > MAX_MESSAGES || total > MAX_BYTES)) {
    messages.splice(fixed, 1)
    total -= sizes.splice(fixed, 1)[0]
  }
  return messages
}
