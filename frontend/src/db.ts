import type { Attachment, Turn } from './store'

/** Conversations live in IndexedDB: unlike localStorage it has room for images. */
export type Conversation = { id: string; title: string; updated: number; turns: Turn[] }

const STORE = 'conversations'
// The single conversation that versions before 0.3 kept in localStorage.
const OLD_KEY = 'notcensorship.chat'

let opening: Promise<IDBDatabase> | undefined

function database() {
  opening ??= new Promise((resolve, reject) => {
    const request = indexedDB.open('notcensorship', 1)
    request.onupgradeneeded = () => request.result.createObjectStore(STORE, { keyPath: 'id' })
    request.onsuccess = () => resolve(request.result)
    request.onerror = () => reject(request.error)
  })
  return opening
}

async function run<T>(mode: IDBTransactionMode, work: (store: IDBObjectStore) => IDBRequest<T>) {
  const db = await database()
  return new Promise<T>((resolve, reject) => {
    const transaction = db.transaction(STORE, mode)
    const request = work(transaction.objectStore(STORE))
    transaction.oncomplete = () => resolve(request.result)
    transaction.onabort = () => reject(transaction.error)
  })
}

export function titleOf(turns: Turn[]) {
  const first = turns.find((turn) => turn.role === 'user')
  const names = (first?.files ?? []).map((file: Attachment) => file.name).join(', ')
  const text = first?.content.trim() || names || (first?.images?.length ? 'Image' : 'New chat')
  return text.replace(/\s+/g, ' ').slice(0, 60)
}

export const saveConversation = (conversation: Conversation) =>
  run('readwrite', (store) => store.put(conversation))

export const removeConversation = (id: string) => run('readwrite', (store) => store.delete(id))

async function migrate() {
  const old = localStorage.getItem(OLD_KEY)
  if (old === null) return
  let turns: Turn[] = []
  try {
    const found: unknown = JSON.parse(old)
    if (Array.isArray(found)) turns = found.filter((turn) => typeof turn?.content === 'string')
  } catch {
    // Unreadable: there is nothing to carry over.
  }
  if (turns.length) {
    const id = crypto.randomUUID()
    await saveConversation({ id, title: titleOf(turns), updated: Date.now(), turns })
  }
  // Only after the copy is safely stored.
  localStorage.removeItem(OLD_KEY)
}

let loading: Promise<Conversation[]> | undefined

/** Newest first. Runs once per visit, so the old chat cannot be copied twice. */
export function loadConversations() {
  loading ??= migrate()
    .catch(() => {})
    .then(() => run<Conversation[]>('readonly', (store) => store.getAll()))
    .then((found) => found.sort((a, b) => b.updated - a.updated))
  return loading
}
