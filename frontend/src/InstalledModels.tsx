import { useState } from 'react'
import { api, ApiError, type Model } from './api'
import type { Settings } from './store'
import type { ModelUpdate } from './useModelUpdate'

type Props = {
  models?: Model[]
  settings: Settings
  update: (change: Partial<Settings>) => void
  updating: ModelUpdate
  onDeleted: () => void
}

export function InstalledModels({ models, settings, update, updating, onDeleted }: Props) {
  const [error, setError] = useState('')
  const local = models?.filter((model) => !model.remote) ?? []

  const remove = async (name: string) => {
    if (!window.confirm(`Delete ${name} from this computer? You can download it again.`)) return
    setError('')
    try {
      await api.remove(name)
      if (settings.model === name) update({ model: '' })
      onDeleted()
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : 'Something went wrong.')
    }
  }

  const { summary } = updating

  return (
    <section className="panel" aria-labelledby="installed-heading">
      <h2 id="installed-heading">Installed models</h2>
      {!models?.length && <p className="hint">None yet.</p>}
      <ul className="models">
        {models?.map((model) => (
          <li key={model.name}>
            <code>{model.name}</code>
            <span className="hint">
              {model.remote ? 'remote' : model.size ? `${(model.size / 1e9).toFixed(1)} GB` : ''}
            </span>
            <button
              type="button"
              className="ghost"
              aria-label={`Delete ${model.name}`}
              disabled={updating.running}
              onClick={() => remove(model.name)}
            >
              Delete
            </button>
          </li>
        ))}
      </ul>
      {error && (
        <p role="alert" className="notice bad">
          {error}
        </p>
      )}

      <div className="actions">
        <button type="button" disabled={!local.length || updating.running} onClick={updating.start}>
          Update models now
        </button>
        {updating.running && (
          <button type="button" className="ghost" onClick={updating.cancel}>
            Cancel
          </button>
        )}
      </div>
      {updating.running && (
        <div className="download">
          <p>
            {updating.model ? (
              <>
                <strong>{updating.model}</strong>: {updating.status}
              </>
            ) : (
              'Checking…'
            )}
          </p>
          <progress
            aria-label="Updating models"
            max={updating.total || undefined}
            value={updating.total ? updating.completed : undefined}
          />
        </div>
      )}
      {summary && (
        <p role="status" className={summary.failed.length ? 'notice warn' : 'notice good'}>
          Checked {summary.checked}.{' '}
          {summary.updated.length
            ? `Updated: ${summary.updated.join(', ')}.`
            : 'No newer versions were found.'}
          {summary.failed.length > 0 &&
            ` Could not check: ${summary.failed.map((f) => f.model).join(', ')} (custom or removed models cannot be updated).`}
        </p>
      )}
      {updating.error && (
        <p role="alert" className="notice bad">
          {updating.error}
        </p>
      )}

      <label className="check">
        <input
          type="checkbox"
          checked={settings.updateModels}
          onChange={(e) => update({ updateModels: e.target.checked })}
        />
        <span>Update models automatically once a week</span>
      </label>
      <p className="hint">
        An update fetches the newest version the publisher has released under the same name. It does
        not train the model: a model knows nothing newer than its publisher gave it. For current
        facts, attach a file to your message.
      </p>
    </section>
  )
}
