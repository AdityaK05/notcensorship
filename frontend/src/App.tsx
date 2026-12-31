import { useCallback, useEffect, useState } from 'react'
import { api, type Health, type Model } from './api'
import { Chat } from './Chat'
import { SettingsPage } from './Settings'
import { useSettings } from './store'
import { usePull } from './usePull'

const onSettings = () => window.location.hash.startsWith('#/settings')

export default function App() {
  const [settingsOpen, setSettingsOpen] = useState(onSettings)
  const [settings, update] = useSettings()
  const [health, setHealth] = useState<Health>()
  const [models, setModels] = useState<Model[]>()
  const [offline, setOffline] = useState(false)

  const refresh = useCallback(async () => {
    try {
      const next = await api.health()
      setHealth(next)
      setModels(next.ollama.reachable ? await api.models() : undefined)
      setOffline(false)
    } catch {
      setOffline(true)
    }
  }, [])

  const pull = usePull((name) => {
    update({ model: name.includes(':') ? name : `${name}:latest` })
    void refresh()
  })

  useEffect(() => {
    void refresh()
    const timer = window.setInterval(refresh, 5000)
    window.addEventListener('focus', refresh)
    return () => {
      window.clearInterval(timer)
      window.removeEventListener('focus', refresh)
    }
  }, [refresh])

  useEffect(() => {
    const change = () => setSettingsOpen(onSettings())
    window.addEventListener('hashchange', change)
    return () => window.removeEventListener('hashchange', change)
  }, [])

  useEffect(() => {
    document.title = settingsOpen ? 'Settings · !Censorship' : '!Censorship'
    if (settingsOpen) document.querySelector<HTMLElement>('.page h1')?.focus()
  }, [settingsOpen])

  // First visit: start with a model that is already installed and stays on this machine.
  useEffect(() => {
    if (settings.model || !models?.length) return
    update({ model: (models.find((m) => !m.remote) ?? models[0]).name })
  }, [models, settings.model, update])

  const connected = !offline && !!health?.ollama.reachable
  const installed = connected && !!models?.some((m) => m.name === settings.model)
  const percent = pull.total ? ` ${Math.floor((pull.completed / pull.total) * 100)}%` : ''

  return (
    <div className="app">
      <header className="top">
        <a className="brand" href="#/">
          <img src="/favicon.svg" alt="" width="26" height="26" />
          <span>!Censorship</span>
        </a>
        <nav aria-label="Main">
          <a href="#/" aria-current={settingsOpen ? undefined : 'page'}>
            Chat
          </a>
          <a href="#/settings" aria-current={settingsOpen ? 'page' : undefined}>
            Settings
          </a>
        </nav>
        <a className="status" href="#/settings">
          <span className={installed ? 'dot on' : 'dot'} aria-hidden="true" />
          <span className="name">
            {!connected ? 'Not connected' : installed ? settings.model : 'No model'}
          </span>
          {pull.name && !pull.done && !pull.error && <span>· downloading{percent}</span>}
        </a>
      </header>
      {/* Chat stays mounted so a reply keeps streaming while Settings is open. */}
      <Chat
        hidden={settingsOpen}
        settings={settings}
        health={health}
        offline={offline}
        models={models}
      />
      {settingsOpen && (
        <SettingsPage
          settings={settings}
          update={update}
          health={health}
          models={models}
          pull={pull}
        />
      )}
    </div>
  )
}
