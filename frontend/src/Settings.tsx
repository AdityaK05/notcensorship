import { useState } from 'react'
import { About } from './About'
import type { Health, Model } from './api'
import { CATALOG, fullName } from './catalog'
import { Filtering } from './Filtering'
import { InstalledModels } from './InstalledModels'
import type { useModelInfo } from './useModelInfo'
import type { ModelUpdate } from './useModelUpdate'
import type { Pull } from './usePull'
import type { useRelease } from './useRelease'
import type { Settings as Values } from './store'

const INSTALLED = 'installed'
const OTHER = 'other'
const CONTEXT_LENGTHS = [4096, 8192, 16384, 32768, 65536, 131072]
const PULL_NAME =
  /^(?:(?:hf\.co|huggingface\.co)\/[\w.-]+\/[\w.-]+|(?:[\w-]+\/)?[\w.-]+)(?::[\w.-]+)?$/

const gigabytes = (bytes: number) => `${(bytes / 1e9).toFixed(1)} GB`
const sameModel = (a: string, b: string) =>
  a === b || `${a}:latest` === b || a === `${b}:latest`

function findInCatalog(name: string) {
  for (const type of CATALOG) {
    for (const family of type.families) {
      const size = family.sizes.find((s) => fullName(family.id, s.tag) === name)
      if (size) return { type, family, size }
    }
  }
}

type Props = {
  settings: Values
  update: (change: Partial<Values>) => void
  health?: Health
  models?: Model[]
  pull: Pull
  details: ReturnType<typeof useModelInfo>
  updating: ModelUpdate
  releases: ReturnType<typeof useRelease>
  refresh: () => void
}

export function SettingsPage({
  settings,
  update,
  health,
  models,
  pull,
  details,
  updating,
  releases,
  refresh,
}: Props) {
  const current = findInCatalog(settings.model)
  // Empty until the user picks, so the dropdowns follow the model in use even if it loads late.
  const [picked, setPicked] = useState<{
    type?: string
    family?: string
    tag?: string
    installed?: string
  }>({})
  const [custom, setCustom] = useState('')

  const typeId = picked.type ?? current?.type.id ?? (settings.model ? INSTALLED : CATALOG[0].id)
  const type = CATALOG.find((t) => t.id === typeId)
  const family =
    type?.families.find((f) => f.id === (picked.family ?? current?.family.id)) ?? type?.families[0]
  const size =
    family?.sizes.find((s) => s.tag === (picked.tag ?? current?.size.tag)) ?? family?.sizes[0]
  const installedName = picked.installed ?? settings.model

  let name = ''
  if (family && size) name = fullName(family.id, size.tag)
  else if (typeId === INSTALLED) {
    name = models?.find((m) => m.name === installedName)?.name ?? models?.[0]?.name ?? ''
  } else name = custom.trim()

  const installed = models?.find((m) => sameModel(m.name, name))
  const active = !!installed && sameModel(installed.name, settings.model)
  const downloading = pull.name !== '' && !pull.done && !pull.error
  const valid = PULL_NAME.test(name) && name.length <= 200
  const reachable = !!health?.ollama.reachable
  const longest = details.info?.context_length
  const contextLengths = CONTEXT_LENGTHS.filter((n) => !longest || n <= longest)
  if (settings.contextLength && !contextLengths.includes(settings.contextLength)) {
    contextLengths.push(settings.contextLength)
  }
  return (
    <main className="page">
      <div className="column">
        <h1 tabIndex={-1}>Settings</h1>
        <p className="lede">Pick the model that answers you. It is saved on this computer.</p>

        <section className="panel" aria-labelledby="model-heading">
          <h2 id="model-heading">Model</h2>
          <div className="fields">
            <label>
              Model type
              <select value={typeId} onChange={(e) => setPicked({ type: e.target.value })}>
                {CATALOG.map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.label}
                  </option>
                ))}
                <option value={INSTALLED}>Already on this computer</option>
                <option value={OTHER}>Any other model (type its name)</option>
              </select>
            </label>

            {type && family && size && (
              <>
                <label>
                  Model name
                  <select
                    value={family.id}
                    onChange={(e) => setPicked({ type: typeId, family: e.target.value })}
                  >
                    {type.families.map((f) => (
                      <option key={f.id} value={f.id}>
                        {f.name} ({f.maker})
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  Size
                  <select
                    value={size.tag}
                    onChange={(e) =>
                      setPicked({ type: typeId, family: family.id, tag: e.target.value })
                    }
                  >
                    {family.sizes.map((s) => (
                      <option key={s.tag} value={s.tag}>
                        {s.tag} · {s.gb} GB
                        {models?.some((m) => m.name === fullName(family.id, s.tag))
                          ? ' · installed'
                          : ''}
                      </option>
                    ))}
                  </select>
                </label>
              </>
            )}

            {typeId === INSTALLED && (
              <label>
                Model name
                <select
                  value={name}
                  onChange={(e) => setPicked({ type: typeId, installed: e.target.value })}
                >
                  {!models?.length && <option value="">No models installed</option>}
                  {models?.map((m) => (
                    <option key={m.name} value={m.name}>
                      {m.name}
                      {m.size && !m.remote ? ` · ${gigabytes(m.size)}` : ''}
                      {m.remote ? ' · remote' : ''}
                    </option>
                  ))}
                </select>
              </label>
            )}

            {typeId === OTHER && (
              <label className="wide">
                Model name
                <input
                  value={custom}
                  maxLength={200}
                  spellCheck={false}
                  autoCapitalize="off"
                  placeholder="name:tag or hf.co/user/repo:Q4_K_M"
                  aria-invalid={custom.trim() !== '' && !valid}
                  onChange={(e) => setCustom(e.target.value)}
                />
                <span className="hint">
                  Any name from the{' '}
                  <a href="https://ollama.com/library" target="_blank" rel="noreferrer">
                    Ollama library
                  </a>
                  , or a GGUF repository on Hugging Face.
                </span>
              </label>
            )}
          </div>

          {type && <p className={typeId === 'fewer-refusals' ? 'notice warn' : 'hint'}>{type.about}</p>}

          {family && size && (
            <dl className="facts">
              <div>
                <dt>Full name</dt>
                <dd>
                  <code>{name}</code>
                </dd>
              </div>
              <div>
                <dt>Download</dt>
                <dd>{size.gb} GB, and at least as much free memory</dd>
              </div>
              <div>
                <dt>License</dt>
                <dd>{size.licence ?? family.licence}</dd>
              </div>
              <div>
                <dt>About</dt>
                <dd>{family.about}</dd>
              </div>
            </dl>
          )}

          {installed?.remote && (
            <p className="notice warn">
              <strong>Remote model.</strong> Your messages are sent to another computer.
            </p>
          )}

          <div className="actions">
            {installed ? (
              <button
                type="button"
                className="primary"
                disabled={active}
                onClick={() => update({ model: installed.name })}
              >
                {active ? 'In use' : 'Use this model'}
              </button>
            ) : (
              <button
                type="button"
                className="primary"
                disabled={!reachable || !valid || downloading}
                onClick={() => pull.start(name)}
              >
                Download and use
              </button>
            )}
            {active && <a href="#/">Start chatting</a>}
          </div>

          {pull.name && (
            <div className="download">
              {downloading && (
                <>
                  <p>
                    <strong>{pull.name}</strong>: {pull.status}
                    {pull.total ? ` · ${Math.floor((pull.completed / pull.total) * 100)}% of ${gigabytes(pull.total)}` : ''}
                  </p>
                  <progress
                    aria-label={`Downloading ${pull.name}`}
                    max={pull.total || undefined}
                    value={pull.total ? pull.completed : undefined}
                  />
                  <button type="button" onClick={pull.cancel}>
                    Cancel download
                  </button>
                  <p className="hint">Keep !Censorship open. You can keep chatting meanwhile.</p>
                </>
              )}
              {pull.done && (
                <p role="status" className="notice good">
                  {pull.name} is ready.
                </p>
              )}
              {pull.error && (
                <p role="alert" className="notice bad">
                  Could not download {pull.name}: {pull.error}
                </p>
              )}
            </div>
          )}
        </section>

        <section className="panel" aria-labelledby="style-heading">
          <h2 id="style-heading">Replies</h2>
          <label>
            Creativity: {settings.temperature.toFixed(1)}
            <input
              type="range"
              min={0}
              max={2}
              step={0.1}
              value={settings.temperature}
              onChange={(e) => update({ temperature: Number(e.target.value) })}
            />
            <span className="hint">Low is focused and repeatable. High is varied and looser.</span>
          </label>
          <label>
            Context length
            <select
              value={settings.contextLength}
              onChange={(e) => update({ contextLength: Number(e.target.value) })}
            >
              <option value={0}>Automatic (Ollama decides)</option>
              {contextLengths.map((n) => (
                <option key={n} value={n}>
                  {n.toLocaleString()} tokens
                </option>
              ))}
            </select>
            <span className="hint">
              How much of a chat the model reads at once. A larger value remembers more of long chats
              and files, and needs more memory.
              {longest ? ` This model supports up to ${longest.toLocaleString()}.` : ''}
            </span>
          </label>
          <label>
            Instructions (optional)
            <textarea
              rows={4}
              maxLength={8000}
              value={settings.instructions}
              placeholder="Example: Answer in simple English and keep it short."
              onChange={(e) => update({ instructions: e.target.value })}
            />
            <span className="hint">
              Sent to the model before your messages, in place of its built-in prompt. Leave empty
              to send nothing extra.
            </span>
          </label>
        </section>

        <Filtering
          model={details.model}
          info={details.info}
          error={details.error}
          settings={settings}
          update={update}
        />

        <InstalledModels
          models={models}
          settings={settings}
          update={update}
          updating={updating}
          onDeleted={refresh}
        />

        <section className="panel" aria-labelledby="connection-heading">
          <h2 id="connection-heading">Connection</h2>
          <p>
            {reachable
              ? `Ollama ${health.ollama.version} at ${health.ollama.url}`
              : (health?.ollama.error ?? 'Checking…')}
          </p>
          {!reachable && health && (
            <p>
              <a href="https://ollama.com/download" target="_blank" rel="noreferrer">
                Get Ollama
              </a>{' '}
              for Windows, macOS or Linux.
            </p>
          )}
        </section>

        <About version={health?.version} settings={settings} update={update} releases={releases} />
      </div>
    </main>
  )
}
