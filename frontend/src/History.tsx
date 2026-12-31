import { useState } from 'react'
import type { Conversation } from './db'
import { download } from './export'

type Props = {
  items: Conversation[]
  currentId: string
  /** The chat being answered, if any. */
  busy: string
  onSelect: (id: string) => void
  onNew: () => void
  onDelete: (id: string) => void
}

export function History({ items, currentId, busy, onSelect, onNew, onDelete }: Props) {
  // Only matters on narrow windows, where the list is folded away.
  const [open, setOpen] = useState(false)
  const current = items.find((item) => item.id === currentId)

  return (
    <aside className={open ? 'history open' : 'history'} aria-label="Chats">
      <div className="history-bar">
        <button
          type="button"
          onClick={() => {
            setOpen(false)
            onNew()
          }}
        >
          New chat
        </button>
        <button type="button" className="ghost fold" aria-expanded={open} onClick={() => setOpen(!open)}>
          Past chats ({items.length})
        </button>
      </div>
      <ul>
        {items.map((item) => (
          <li key={item.id}>
            <button
              type="button"
              className="title"
              aria-current={item.id === currentId || undefined}
              onClick={() => {
                setOpen(false)
                onSelect(item.id)
              }}
            >
              {busy === item.id && <span className="dot on" aria-label="Replying" />}
              {item.title}
            </button>
            <button
              type="button"
              className="ghost remove"
              aria-label={`Delete chat: ${item.title}`}
              onClick={() => {
                if (window.confirm(`Delete "${item.title}"? This cannot be undone.`)) onDelete(item.id)
              }}
            >
              ×
            </button>
          </li>
        ))}
      </ul>
      {current && (
        <button type="button" className="ghost export" onClick={() => download(current)}>
          Export this chat
        </button>
      )}
    </aside>
  )
}
