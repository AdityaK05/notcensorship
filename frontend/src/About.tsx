import type { Settings } from './store'
import type { useRelease } from './useRelease'

type Props = {
  version?: string
  settings: Settings
  update: (change: Partial<Settings>) => void
  releases: ReturnType<typeof useRelease>
}

export function About({ version, settings, update, releases }: Props) {
  const { release, checking, error, check } = releases

  return (
    <section className="panel" aria-labelledby="about-heading">
      <h2 id="about-heading">About</h2>
      <p>!Censorship {version}</p>
      <label className="check">
        <input
          type="checkbox"
          checked={settings.checkForUpdates}
          onChange={(e) => update({ checkForUpdates: e.target.checked })}
        />
        <span>Check for new versions of !Censorship</span>
      </label>
      <p className="hint">Asks github.com once a day. Nothing about you or your chats is sent.</p>
      <div className="actions">
        <button type="button" disabled={checking} onClick={check}>
          Check now
        </button>
        {release && !checking && (
          <span role="status">
            {release.newer ? (
              <a href={release.url} target="_blank" rel="noreferrer">
                Version {release.latest} is available. Download it
              </a>
            ) : (
              'You have the latest version.'
            )}
          </span>
        )}
      </div>
      {error && (
        <p role="alert" className="notice bad">
          {error}
        </p>
      )}
    </section>
  )
}
