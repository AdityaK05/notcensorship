import { useEffect, useState } from 'react'
import { api, ApiError, type Builtin } from './api'
import type { Settings } from './store'

type Props = {
  /** The installed model in use, or empty when there is none to inspect. */
  model: string
  settings: Settings
  update: (change: Partial<Settings>) => void
}

export function Filtering({ model, settings, update }: Props) {
  const [found, setFound] = useState<{ model: string; builtin?: Builtin; error?: string }>()

  useEffect(() => {
    if (!model) return
    let current = true
    api.builtin(model).then(
      (builtin) => current && setFound({ model, builtin }),
      (caught) =>
        current &&
        setFound({
          model,
          error: caught instanceof ApiError ? caught.message : 'Something went wrong.',
        }),
    )
    return () => {
      current = false
    }
  }, [model])

  const shown = found?.model === model ? found : undefined
  const builtin = shown?.builtin
  const replaced = !!settings.instructions.trim()

  return (
    <section className="panel" aria-labelledby="filtering-heading">
      <h2 id="filtering-heading">Filtering</h2>
      <p>!Censorship has no content filter and writes no prompt of its own.</p>
      <label className="check">
        <input
          type="checkbox"
          checked={settings.modelPrompt}
          disabled={replaced}
          onChange={(e) => update({ modelPrompt: e.target.checked })}
        />
        <span>Use the model's built-in prompt</span>
      </label>
      <p className="hint">
        {replaced
          ? 'Your instructions above replace it.'
          : settings.modelPrompt
            ? 'On: Ollama adds the text the model was published with.'
            : 'Off: the text the model was published with is left out.'}
      </p>

      {shown?.error && (
        <p role="alert" className="notice bad">
          Could not read the model's built-in prompt: {shown.error}
        </p>
      )}
      {builtin &&
        (builtin.system ? (
          <>
            <p className="hint">Built-in prompt of {model}:</p>
            <blockquote className="builtin">{builtin.system}</blockquote>
          </>
        ) : (
          <p className="hint">{model} has no built-in prompt.</p>
        ))}
      {!!builtin?.messages.length && (
        <>
          <p className="notice warn">
            Ollama always adds these example messages from the model. No setting turns them off.
          </p>
          <blockquote className="builtin">
            {builtin.messages.map((m) => `${m.role}: ${m.content}`).join('\n')}
          </blockquote>
        </>
      )}

      <p className="hint">No setting here can change:</p>
      <ul className="limits">
        <li>Training. A model may still refuse, because that behaviour is in its weights.</li>
        <li>Text fixed inside a model's chat template.</li>
        <li>Rules applied by the provider of a remote or cloud model.</li>
      </ul>
    </section>
  )
}
