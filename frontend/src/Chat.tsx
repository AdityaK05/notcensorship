import { type FormEvent, type KeyboardEvent, useEffect, useRef, useState } from 'react'
import { api, ApiError, type ChatMessage, type Health, type Model } from './api'
import { CopyButton, Markdown } from './Markdown'
import { Signal } from './Signal'
import { loadChat, saveChat, type Settings, type Turn } from './store'

const IDEAS = [
  'Explain how black holes form, simply.',
  'Write a short poem about a lighthouse keeper.',
  'Plan five quick dinners for this week.',
  'Show me a Python function that finds duplicates.',
]

function toMessages(turns: Turn[], instructions: string): ChatMessage[] {
  const messages: ChatMessage[] = turns
    .filter((turn) => turn.content)
    .map(({ role, content }) => ({ role, content }))
  if (instructions.trim()) messages.unshift({ role: 'system', content: instructions })
  const fixed = instructions.trim() ? 1 : 0
  const bytes = () => new TextEncoder().encode(JSON.stringify(messages)).length
  // The server takes 200 messages and 1 MB; the oldest turns go first.
  while (messages.length > fixed + 1 && (messages.length > 200 || bytes() > 900_000)) {
    messages.splice(fixed, 1)
  }
  return messages
}

type Props = {
  hidden: boolean
  settings: Settings
  health?: Health
  offline: boolean
  models?: Model[]
}

export function Chat({ hidden, settings, health, offline, models }: Props) {
  const [turns, setTurns] = useState<Turn[]>(loadChat)
  const [draft, setDraft] = useState('')
  const [busy, setBusy] = useState(false)
  const [rate, setRate] = useState(0)
  const controller = useRef<AbortController>(null)
  const energy = useRef(0)
  const log = useRef<HTMLDivElement>(null)
  const input = useRef<HTMLTextAreaElement>(null)
  const follow = useRef(true)

  const model = models?.find((m) => m.name === settings.model)
  const ready = !offline && !!health?.ollama.reachable && !!model
  const leaves = model?.remote || health?.ollama.loopback === false

  useEffect(() => {
    if (!busy) saveChat(turns)
  }, [turns, busy])

  useEffect(() => {
    if (follow.current && log.current) log.current.scrollTop = log.current.scrollHeight
  }, [turns, hidden])

  useEffect(() => {
    const box = input.current
    if (!box || hidden) return
    box.style.height = 'auto'
    box.style.height = `${Math.min(box.scrollHeight + 2, 200)}px`
  }, [draft, hidden])

  async function generate(history: Turn[]) {
    const id = crypto.randomUUID()
    const abort = new AbortController()
    controller.current = abort
    follow.current = true
    const reply: Turn = { id, role: 'assistant', content: '', thinking: '' }
    setTurns([...history, reply])
    // A reload mid-reply then still offers "Try again".
    saveChat([...history, { ...reply, stopped: true }])
    setBusy(true)
    setRate(0)

    let frame = 0
    let count = 0
    let started = 0
    const paint = () => {
      frame = 0
      const seconds = (performance.now() - started) / 1000
      if (seconds > 0.3) setRate(count / seconds)
      setTurns([...history, { ...reply }])
    }
    try {
      await api.chat(
        {
          model: settings.model,
          messages: toMessages(history, settings.instructions),
          temperature: settings.temperature,
          builtin_prompt: settings.modelPrompt,
        },
        abort.signal,
        (event) => {
          if (event.type === 'done') {
            reply.stats = event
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
      // A cleared chat must not get the old reply back.
      if (controller.current === abort) {
        setTurns([...history, { ...reply }])
        setBusy(false)
      }
    }
  }

  const send = (text: string) => {
    if (!ready || busy || !text.trim()) return
    setDraft('')
    void generate([...turns, { id: crypto.randomUUID(), role: 'user', content: text.trim() }])
    input.current?.focus()
  }

  const submit = (event: FormEvent) => {
    event.preventDefault()
    send(draft)
  }

  const keys = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault()
      send(draft)
    } else if (event.key === 'Escape') {
      controller.current?.abort()
    }
  }

  const clear = () => {
    if (!window.confirm('Start a new chat? This conversation will be erased.')) return
    controller.current?.abort()
    controller.current = null
    setBusy(false)
    setTurns([])
    input.current?.focus()
  }

  return (
    <main className="chat" hidden={hidden}>
      <h1 className="sr-only">Chat</h1>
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
          {turns.length === 0 && (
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
                        <button type="button" onClick={() => send(idea)}>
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
            const live = busy && last
            if (turn.role === 'user') {
              return (
                <article key={turn.id} className="turn you" aria-label="You">
                  <div className="bubble">{turn.content}</div>
                </article>
              )
            }
            return (
              <article
                key={turn.id}
                className={live ? 'turn model live' : 'turn model'}
                aria-label="Model"
                aria-busy={live}
              >
                {turn.thinking && (
                  <details className="thinking" open={live && !turn.content ? true : undefined}>
                    <summary>{live && !turn.content ? 'Thinking…' : 'Thinking'}</summary>
                    <div>{turn.thinking}</div>
                  </details>
                )}
                <div className="answer">
                  <Markdown text={turn.content} />
                </div>
                {live && !turn.content && !turn.thinking && (
                  <p className="waiting">Waking the model…</p>
                )}
                {turn.error && (
                  <p role="alert" className="notice bad">
                    {turn.error}
                  </p>
                )}
                {!live && (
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
                        disabled={!ready}
                        onClick={() => generate(turns.slice(0, -1))}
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
        <div className={busy ? 'pulse on' : 'pulse'}>
          {busy && !hidden && turns.length > 0 && <Signal energy={energy} className="signal" />}
          <span role="status" className={busy ? undefined : 'sr-only'}>
            {busy ? 'Replying' : rate > 0 ? 'Reply finished' : ''}
          </span>
          {busy && rate > 0 && <span aria-hidden="true">{Math.round(rate)} tokens/s</span>}
        </div>
        {leaves && (
          <p className="notice warn">
            <strong>Not private.</strong> Your messages are sent to another computer to be answered.
          </p>
        )}
        {!ready && turns.length > 0 && (
          <Setup offline={offline} health={health} models={models} wanted={settings.model} />
        )}
        <form className="composer" onSubmit={submit}>
          <textarea
            ref={input}
            rows={1}
            maxLength={100_000}
            value={draft}
            aria-label="Message"
            placeholder={ready ? `Message ${model.name}` : 'Set up a model to start chatting'}
            onChange={(event) => setDraft(event.target.value)}
            onKeyDown={keys}
          />
          {busy ? (
            <button type="button" className="round stop" onClick={() => controller.current?.abort()}>
              <span className="sr-only">Stop</span>
              <svg viewBox="0 0 24 24" aria-hidden="true">
                <rect x="7" y="7" width="10" height="10" rx="2" />
              </svg>
            </button>
          ) : (
            <button type="submit" className="round" disabled={!ready || !draft.trim()}>
              <span className="sr-only">Send</span>
              <svg viewBox="0 0 24 24" aria-hidden="true">
                <path d="M12 19V6M6 11l6-6 6 6" />
              </svg>
            </button>
          )}
        </form>
        <div className="under">
          <span>Models can be wrong. Check anything that matters.</span>
          {turns.length > 0 && (
            <button type="button" className="ghost" onClick={clear}>
              New chat
            </button>
          )}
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
