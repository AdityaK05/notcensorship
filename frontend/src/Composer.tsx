import { type ClipboardEvent, type DragEvent, type KeyboardEvent, useEffect, useRef, useState } from 'react'
import { ACCEPT, attach, NOTHING, type Pending } from './attachments'

type Props = {
  hidden: boolean
  ready: boolean
  /** The open chat is being answered. */
  busy: boolean
  /** Another chat is being answered. */
  waiting: boolean
  model: string
  vision: boolean
  onSend: (text: string, pending: Pending) => void
  onStop: () => void
}

export function Composer({ hidden, ready, busy, waiting, model, vision, onSend, onStop }: Props) {
  const [draft, setDraft] = useState('')
  const [pending, setPending] = useState(NOTHING)
  const [problem, setProblem] = useState('')
  const input = useRef<HTMLTextAreaElement>(null)
  const picker = useRef<HTMLInputElement>(null)
  const latest = useRef(NOTHING)
  // Files are read one batch at a time, so a paste cannot overwrite a pick.
  const reading = useRef(Promise.resolve())

  const keep = (next: Pending) => {
    latest.current = next
    setPending(next)
  }
  const add = (files: File[]) => {
    reading.current = reading.current.then(async () => {
      const result = await attach(latest.current, files)
      keep(result.pending)
      setProblem(result.problem)
    })
  }

  const attached = pending.images.length + pending.files.length
  const blind = pending.images.length > 0 && !vision
  const empty = !draft.trim() && !attached

  useEffect(() => {
    const box = input.current
    if (!box || hidden) return
    box.style.height = 'auto'
    box.style.height = `${Math.min(box.scrollHeight + 2, 200)}px`
  }, [draft, hidden])

  const send = () => {
    if (!ready || busy || waiting || blind || empty) return
    onSend(draft, latest.current)
    setDraft('')
    setProblem('')
    keep(NOTHING)
    input.current?.focus()
  }

  const keys = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault()
      send()
    } else if (event.key === 'Escape' && busy) onStop()
  }

  const paste = (event: ClipboardEvent) => {
    if (!event.clipboardData.files.length) return
    event.preventDefault()
    add([...event.clipboardData.files])
  }

  const drop = (event: DragEvent) => {
    event.preventDefault()
    add([...event.dataTransfer.files])
  }

  return (
    <>
      {problem && (
        <p role="alert" className="notice bad">
          {problem}
        </p>
      )}
      {blind && (
        <p role="alert" className="notice warn">
          <strong>{model} cannot see images.</strong>{' '}
          <a href="#/settings">Choose a vision model</a> or remove the image.
        </p>
      )}
      <form
        className="composer"
        onSubmit={(event) => {
          event.preventDefault()
          send()
        }}
        onDragOver={(event) => event.preventDefault()}
        onDrop={drop}
      >
        {attached > 0 && (
          <ul className="attached" aria-label="Attachments">
            {pending.images.map((data, index) => (
              <li key={index}>
                <img src={`data:image/jpeg;base64,${data}`} alt={`Attached image ${index + 1}`} />
                <button
                  type="button"
                  className="ghost"
                  aria-label={`Remove image ${index + 1}`}
                  onClick={() => keep({ ...pending, images: pending.images.filter((_, i) => i !== index) })}
                >
                  ×
                </button>
              </li>
            ))}
            {pending.files.map((file, index) => (
              <li key={`${index}-${file.name}`} className="file">
                <span>{file.name}</span>
                <button
                  type="button"
                  className="ghost"
                  aria-label={`Remove ${file.name}`}
                  onClick={() => keep({ ...pending, files: pending.files.filter((_, i) => i !== index) })}
                >
                  ×
                </button>
              </li>
            ))}
          </ul>
        )}
        <div className="row">
          <input
            ref={picker}
            type="file"
            hidden
            multiple
            accept={ACCEPT}
            aria-label="Files to attach"
            onChange={(event) => {
              add([...(event.target.files ?? [])])
              event.target.value = ''
            }}
          />
          <button type="button" className="round plain" onClick={() => picker.current?.click()}>
            <span className="sr-only">Attach images or text files</span>
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path d="M20 11.5 12 19.5a5 5 0 0 1-7-7l8.5-8.5a3.5 3.5 0 0 1 5 5L10 17.5a2 2 0 0 1-3-3L14.5 7" />
            </svg>
          </button>
          <textarea
            ref={input}
            rows={1}
            maxLength={100_000}
            value={draft}
            aria-label="Message"
            placeholder={
              waiting
                ? 'Replying in another chat…'
                : ready
                  ? `Message ${model}`
                  : 'Set up a model to start chatting'
            }
            onChange={(event) => setDraft(event.target.value)}
            onKeyDown={keys}
            onPaste={paste}
          />
          {busy ? (
            <button type="button" className="round stop" onClick={onStop}>
              <span className="sr-only">Stop</span>
              <svg viewBox="0 0 24 24" aria-hidden="true">
                <rect x="7" y="7" width="10" height="10" rx="2" />
              </svg>
            </button>
          ) : (
            <button type="submit" className="round" disabled={!ready || waiting || blind || empty}>
              <span className="sr-only">Send</span>
              <svg viewBox="0 0 24 24" aria-hidden="true">
                <path d="M12 19V6M6 11l6-6 6 6" />
              </svg>
            </button>
          )}
        </div>
      </form>
    </>
  )
}
