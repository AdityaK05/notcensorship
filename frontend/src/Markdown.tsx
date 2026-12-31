import { memo, type ReactNode, useState } from 'react'

// Model output is untrusted: everything becomes React text nodes, never HTML, links or images.

export function CopyButton({ text, label = 'Copy' }: { text: string; label?: string }) {
  const [done, setDone] = useState(false)
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(text)
      setDone(true)
      window.setTimeout(() => setDone(false), 1500)
    } catch {
      setDone(false)
    }
  }
  return (
    <button type="button" className="ghost" onClick={copy}>
      {done ? 'Copied' : label}
    </button>
  )
}

const INLINE = /(`[^`\n]+`|\*\*[^*\n]+\*\*|\*[^*\s](?:[^*\n]*[^*\s])?\*)/g

function inline(text: string): ReactNode[] {
  return text.split(INLINE).map((part, index) => {
    if (index % 2 === 0) return part
    if (part.startsWith('`')) return <code key={index}>{part.slice(1, -1)}</code>
    if (part.startsWith('**')) return <strong key={index}>{part.slice(2, -2)}</strong>
    return <em key={index}>{part.slice(1, -1)}</em>
  })
}

const BULLET = /^\s*[-*+]\s+/
const NUMBER = /^\s*\d+[.)]\s+/
const HEADING = /^(#{1,6})\s+/

function blocks(text: string): ReactNode[] {
  const lines = text.split('\n')
  const out: ReactNode[] = []
  let index = 0
  const take = (test: (line: string) => boolean) => {
    const taken: string[] = []
    while (index < lines.length && test(lines[index])) taken.push(lines[index++])
    return taken
  }
  const plain = (line: string) =>
    !!line.trim() && !BULLET.test(line) && !NUMBER.test(line) && !HEADING.test(line) &&
    !line.startsWith('>') && !line.startsWith('|')

  while (index < lines.length) {
    const line = lines[index]
    const key = index
    if (!line.trim()) {
      index++
    } else if (HEADING.test(line)) {
      index++
      out.push(<h3 key={key}>{inline(line.replace(HEADING, ''))}</h3>)
    } else if (BULLET.test(line) || NUMBER.test(line)) {
      const marker = BULLET.test(line) ? BULLET : NUMBER
      const items = take((l) => marker.test(l)).map((l, i) => (
        <li key={i}>{inline(l.replace(marker, ''))}</li>
      ))
      const start = marker === NUMBER ? parseInt(line, 10) : undefined
      out.push(marker === NUMBER ? <ol key={key} start={start}>{items}</ol> : <ul key={key}>{items}</ul>)
    } else if (line.startsWith('>')) {
      const quote = take((l) => l.startsWith('>')).map((l) => l.replace(/^>\s?/, ''))
      out.push(<blockquote key={key}>{inline(quote.join('\n'))}</blockquote>)
    } else if (line.startsWith('|')) {
      const table = take((l) => l.startsWith('|'))
      out.push(<pre key={key} className="table">{table.join('\n')}</pre>)
    } else {
      out.push(<p key={key}>{inline(take(plain).join('\n'))}</p>)
    }
  }
  return out
}

export const Markdown = memo(function Markdown({ text }: { text: string }) {
  // Odd parts are fenced code; an unclosed fence (still streaming) is code too.
  return (
    <>
      {text.split(/^\s*```/m).map((part, index) => {
        if (index % 2 === 0) return <div key={index}>{blocks(part)}</div>
        const newline = part.indexOf('\n')
        const language = newline < 0 ? part.trim() : part.slice(0, newline).trim()
        const code = newline < 0 ? '' : part.slice(newline + 1).replace(/\n$/, '')
        return (
          <figure key={index} className="code">
            <figcaption>
              <span>{language || 'code'}</span>
              <CopyButton text={code} label="Copy code" />
            </figcaption>
            <pre tabIndex={0}>
              <code>{code}</code>
            </pre>
          </figure>
        )
      })}
    </>
  )
})
