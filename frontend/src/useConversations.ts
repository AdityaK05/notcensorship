import { useCallback, useEffect, useState } from 'react'
import { type Conversation, loadConversations, removeConversation, saveConversation, titleOf } from './db'
import type { Turn } from './store'

export function useConversations() {
  const [items, setItems] = useState<Conversation[]>([])
  const [loaded, setLoaded] = useState(false)
  const [currentId, setCurrentId] = useState(() => crypto.randomUUID() as string)
  const [failed, setFailed] = useState(false)

  useEffect(() => {
    loadConversations().then(
      (found) => {
        setItems(found)
        // Open where the user left off.
        if (found.length) setCurrentId(found[0].id)
        setLoaded(true)
      },
      () => {
        setFailed(true)
        setLoaded(true)
      },
    )
  }, [])

  /** Show new turns; with `persist` also write them to disk and move the chat to the top. */
  const change = useCallback((id: string, turns: Turn[], persist = false) => {
    const conversation = { id, title: titleOf(turns), updated: Date.now(), turns }
    setItems((previous) =>
      persist
        ? [conversation, ...previous.filter((item) => item.id !== id)]
        : // Only an existing chat: a late repaint must not bring back a deleted one.
          previous.map((item) => (item.id === id ? { ...item, turns } : item)),
    )
    if (persist) {
      saveConversation(conversation).then(
        () => setFailed(false),
        () => setFailed(true),
      )
    }
  }, [])

  const remove = useCallback((id: string) => {
    setItems((previous) => previous.filter((item) => item.id !== id))
    setCurrentId((current) => (current === id ? crypto.randomUUID() : current))
    removeConversation(id).catch(() => setFailed(true))
  }, [])

  const startNew = useCallback(() => setCurrentId(crypto.randomUUID()), [])
  const current = items.find((item) => item.id === currentId)

  return { items, loaded, current, currentId, select: setCurrentId, startNew, change, remove, failed }
}
