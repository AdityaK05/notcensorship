import { useEffect, useRef, useState } from 'react'
import { api, ApiError, type Health, type Model } from './api'
import type { Pending } from './attachments'
import { Composer } from './Composer'
import { History } from './History'
import { CopyButton, Markdown } from './Markdown'
import { toMessages } from './messages'
import { Signal } from './Signal'
import type { Settings, Turn } from './store'
import type { useConversations } from './useConversations'

const IDEAS = [
  'Explain how black holes form, simply.',
  'Write a short poem about a lighthouse keeper.',
  'Plan five quick dinners for this week.',
  'Show me a Python function that finds duplicates.',
]

type Props = {
  hidden: boolean
  settings: Settings
  health?: Health
  offline: boolean
  models?: Model[]
  vision: boolean
  chats: ReturnType<typeof useConversations>
}

export function Chat({ hidden, settings, health, offline, models, vision, chats }: Props) {
  const { currentId, change } = chats
  const turns = chats.current?.turns ?? []
  const [busy, setBusy] = useState('')
  const [rate, setRate] = useState(0)
  const controller = useRef<AbortController>(null)
  const energy = useRef(0)
  const log = useRef<HTMLDivElement>(null)
  const follow = useRef(true)

  const model = models?.find((m) => m.name === settings.model)
  const ready = chats.loaded && !offline && !!health?.ollama.reachable && !!model
  const leaves = model?.remote || health?.ollama.loopback === false
  const live = busy === currentId

  useEffect(() => {
    follow.current = true
  }, [currentId])

  useEffect(() => {
    if (follow.current && log.current) log.current.scrollTop = log.current.scrollHeight
  }, [turns, hidden, currentId])

  async function generate(id: string, history: Turn[]) {
    const abort = new AbortController()
    controller.current = abort
    follow.current = true
    const reply: Turn = { id: crypto.randomUUID(), role: 'assistant', content: '', thinking: '' }
    // Stored as stopped, so a reload mid-reply still offers "Try again".
    change(id, [...history, { ...reply, stopped: true }], true)
    change(id, [...history, reply])
    setBusy(id)
    setRate(0)

    let frame = 0
    let count = 0
    let started = 0
    const paint = () => {
      frame = 0
      const seconds = (performance.now() - started) / 1000
      if (seconds > 0.3) setRate(count / seconds)
      change(id, [...history, { ...reply }])
    }
    try {
      await api.chat(
        {
          model: settings.model,
          messages: toMessages(history, settings.instructions, vision),
          temperature: settings.temperature,
          builtin_prompt: settings.modelPrompt,
          context_length: settings.contextLength || undefined,
        },
        abort.signal,
        (event) => {
          if (event.type === 'done') {
            reply.stats = event
            reply.truncated = event.truncated
            return
          }
          started ||= performance.now()
          count++
          energy.current = Math.min(1, energy.current + 0.3)
          reply.content += event.content
          reply.thinking += event.thinking
          frame ||= requestAnimationFrame(paint)
        },
      )
    } catch (caught) {
      if (abort.signal.aborted) reply.stopped = true
      else reply.error = caught instanceof ApiError ? caught.message : 'Something went wrong.'
    } finally {
      cancelAnimationFrame(frame)
      // A deleted chat must not come back.
      if (abort.signal.reason !== 'deleted') change(id, [...history, { ...reply }], true)
      if (controller.current === abort) setBusy('')
    }
  }

  const send = (text: string, pending: Pending) => {
    const turn: Turn = { id: crypto.randomUUID(), role: 'user', content: text.trim() }
    if (pending.images.length) turn.images = pending.images
    if (pending.files.length) turn.files = pending.files
    void generate(currentId, [...turns, turn])
  }

  const remove = (id: string) => {
    if (busy === id) controller.current?.abort('deleted')
    chats.remove(id)
  }

  return (
    <main className="chat" hidden={hidden}>
      <h1 className="sr-only">Chat</h1>
      <History
        items={chats.items}
        currentId={currentId}
        busy={busy}
        onSelect={chats.select}
        onNew={chats.startNew}
        onDelete={remove}
      />
      <div className="conversation">
        <div
          className="thread"
          ref={log}
          tabIndex={0}
          role="log"
          aria-label="Conversation"
          aria-live="off"
          onScroll={(event) => {
            const box = event.currentTarget
            follow.current = box.scrollHeight - box.scrollTop - box.clientHeight < 80
          }}
        >
          <div className="column">
            {chats.loaded && turns.length === 0 && (
              <div className="hero">
                {!hidden && <Signal energy={energy} className="signal tall" />}
                <p className="headline">
                  Ask anything<span>.</span>
                </p>
                {ready ? (
                  <>
                    <p className="lede">
                      <strong>{model.name}</strong>{' '}
                      {leaves ? 'is ready.' : 'is running on this computer.'} This app adds no filter
                      and no hidden prompt.
                    </p>
                    <ul className="ideas">
                      {IDEAS.map((idea) => (
                        <li key={idea}>
                          <button
                            type="button"
                            disabled={!!busy}
                            onClick={() => send(idea, { images: [], files: [] })}
                          >
                            {idea}
                          </button>
                        </li>
                      ))}
                    </ul>
                  </>
                ) : (
                  <Setup offline={offline} health={health} models={models} wanted={settings.model} />
                )}
              </div>
            )}
            {turns.map((turn, index) => {
              const last = index === turns.length - 1
              const replying = live && last
              if (turn.role === 'user') {
                return (
                  <article key={turn.id} className="turn you" aria-label="You">
                    {turn.images?.map((data, i) => (
                      <img key={i} src={`data:image/jpeg;base64,${data}`} alt={`Attached image ${i + 1}`} />
                    ))}
                    {turn.files?.map((file, i) => (
                      <span key={i} className="chip">
                        {file.name}
                      </span>
                    ))}
                    {turn.content && <div className="bubble">{turn.content}</div>}
                  </article>
                )
              }
              return (
                <article
                  key={turn.id}
                  className={replying ? 'turn model live' : 'turn model'}
                  aria-label="Model"
                  aria-busy={replying}
                >
                  {turn.thinking && (
                    <details className="thinking" open={replying && !turn.content ? true : undefined}>
                      <summary>{replying && !turn.content ? 'Thinking…' : 'Thinking'}</summary>
                      <div>{turn.thinking}</div>
                    </details>
                  )}
                  <div className="answer">
                    <Markdown text={turn.content} />
                  </div>
                  {replying && !turn.content && !turn.thinking && (
                    <p className="waiting">Waking the model…</p>
                  )}
                  {turn.error && (
                    <p role="alert" className="notice bad">
                      {turn.error}
                    </p>
                  )}
                  {!replying && turn.truncated && (
                    <p className="notice warn">
                      <strong>Older messages were left out.</strong> This chat is longer than the
                      model can read at once. <a href="#/settings">Raise Context length</a>.
                    </p>
                  )}
                  {!replying && (
                    <footer>
                      {turn.stopped && <span>Stopped</span>}
                      {turn.stats?.reason === 'length' && <span>Cut off at the length limit</span>}
                      {turn.stats?.tokens != null && <span>{turn.stats.tokens} tokens</span>}
                      {!!turn.stats?.seconds && turn.stats.tokens != null && (
                        <span>{Math.round(turn.stats.tokens / turn.stats.seconds)} tokens/s</span>
                      )}
                      {turn.content && <CopyButton text={turn.content} />}
                      {last && (
                        <button
                          type="button"
                          className="ghost"
                          disabled={!ready || !!busy}
                          onClick={() => generate(currentId, turns.slice(0, -1))}
                        >
                          Try again
                        </button>
                      )}
                    </footer>
                  )}
                </article>
              )
            })}
          </div>
        </div>

        <div className="dock column">
          <div className={live ? 'pulse on' : 'pulse'}>
            {live && !hidden && turns.length > 0 && <Signal energy={energy} className="signal" />}
            <span role="status" className={live ? undefined : 'sr-only'}>
              {live ? 'Replying' : rate > 0 ? 'Reply finished' : ''}
            </span>
            {live && rate > 0 && <span aria-hidden="true">{Math.round(rate)} tokens/s</span>}
          </div>
          {chats.failed && (
            <p role="alert" className="notice bad">
              Your chats could not be saved on this computer. Export this chat to keep it.
            </p>
          )}
          {leaves && (
            <p className="notice warn">
              <strong>Not private.</strong> Your messages are sent to another computer to be
              answered.
            </p>
          )}
          {!ready && turns.length > 0 && (
            <Setup offline={offline} health={health} models={models} wanted={settings.model} />
          )}
          <Composer
            hidden={hidden}
            ready={ready}
            busy={live}
            waiting={!!busy && !live}
            model={model?.name ?? settings.model}
            vision={vision}
            onSend={send}
            onStop={() => controller.current?.abort()}
          />
          <div className="under">
            <span>Models can be wrong. Check anything that matters.</span>
          </div>
        </div>
      </div>
    </main>
  )
}

function Setup({
  offline,
  health,
  models,
  wanted,
}: {
  offline: boolean
  health?: Health
  models?: Model[]
  wanted: string
}) {
  if (offline) {
    return <p className="notice bad">!Censorship is not responding. Restart it.</p>
  }
  if (!health) return <p className="notice">Connecting…</p>
  if (!health.ollama.reachable) {
    return (
      <p className="notice warn">
        <strong>Ollama is not running.</strong> Install it from{' '}
        <a href="https://ollama.com/download" target="_blank" rel="noreferrer">
          ollama.com/download
        </a>{' '}
        and open it. !Censorship connects by itself.
      </p>
    )
  }
  if (!models) return <p className="notice">Looking for models…</p>
  return (
    <p className="notice">
      <strong>{wanted ? `${wanted} is not installed.` : 'No model yet.'}</strong>{' '}
      <a href="#/settings">Choose and download one in Settings</a>.
    </p>
  )
}
