import type { Conversation } from './db'

export function toMarkdown({ title, turns }: Conversation) {
  const parts = turns.map((turn) => {
    const attached = [
      ...(turn.files ?? []).map((file) => `_Attached file: ${file.name}_`),
      ...(turn.images ?? []).map(() => '_Attached image_'),
    ]
    const speaker = turn.role === 'user' ? 'You' : 'Model'
    return [`## ${speaker}`, ...attached, turn.content].filter(Boolean).join('\n\n')
  })
  return `# ${title}\n\n${parts.join('\n\n')}\n`
}

export function download(conversation: Conversation) {
  const name = conversation.title.replace(/[^\p{L}\p{N} _-]+/gu, '').trim() || 'chat'
  const url = URL.createObjectURL(new Blob([toMarkdown(conversation)], { type: 'text/markdown' }))
  const link = document.createElement('a')
  link.href = url
  link.download = `${name}.md`
  link.click()
  // The download reads the URL after click() returns.
  window.setTimeout(() => URL.revokeObjectURL(url), 60_000)
}
