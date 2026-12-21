import { useEffect, useState } from 'react'
import { getAiSettings, updateAiSettings } from '../api.js'
import Button from './Button.jsx'
import ConfirmButton from './ConfirmButton.jsx'

// AI:n i hela appen: brytaren och API-nyckeln. Nyckeln skickas till servern men aldrig tillbaka.
// onChanged anropas när något har sparats.
function AiSettings({ onChanged }) {
  const [settings, setSettings] = useState(null) // null = inte hämtat än
  const [key, setKey] = useState('')
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState(null)

  useEffect(() => {
    getAiSettings()
      .then(setSettings)
      .catch((err) => setError(err.message))
  }, [])

  async function save(changes) {
    setSaving(true)
    setError(null)
    try {
      setSettings(await updateAiSettings(changes))
      setKey('')
      onChanged?.()
    } catch (err) {
      setError(err.message)
    }
    setSaving(false)
  }

  if (!settings) {
    return <p className={error ? 'text-red-400' : 'text-muted'}>{error ?? 'Hämtar inställningen'}</p>
  }

  return (
    <div className="space-y-4">
      <p role="status">
        {settings.off_reason ? `${settings.off_reason}. Resten av spelet fungerar som vanligt.` : 'AI:n är på.'}
      </p>
      {!settings.locked && (
        <>
          <label className="flex items-start gap-3">
            <input
              type="checkbox"
              checked={settings.enabled}
              disabled={saving}
              onChange={(event) => save({ enabled: event.target.checked })}
              className="mt-1 size-4 accent-accent"
            />
            <span>
              Tillåt AI i appen
              <span className="block text-sm text-muted">
                Gäller alla omgångar. När den är av skickas inget till Anthropic.
              </span>
            </span>
          </label>
          {!settings.can_save_key && (
            <p className="text-sm text-muted">
              {settings.has_key ? 'En API-nyckel finns. ' : ''}
              Nyckeln kan bara bytas på datorn som kör appen, för nätverket är inte krypterat.
            </p>
          )}
          {settings.can_save_key && (
            <form
              onSubmit={(event) => {
                event.preventDefault()
                save({ api_key: key })
              }}
              className="max-w-xl space-y-2"
            >
              <label className="block">
                <span className="text-sm text-muted">
                  {settings.has_key ? 'En API-nyckel finns. Klistra in en ny för att byta' : 'API-nyckel från Claude Console'}
                </span>
                <input
                  type="password"
                  autoComplete="off"
                  value={key}
                  onChange={(event) => setKey(event.target.value)}
                  required
                  className="mt-1 block w-full border border-line bg-night px-3 py-2"
                />
              </label>
              <div className="flex flex-wrap items-center gap-4">
                <Button secondary disabled={saving}>
                  Spara nyckeln
                </Button>
                {settings.has_key && (
                  <ConfirmButton
                    label="Ta bort nyckeln"
                    confirmLabel="Ja, ta bort"
                    onConfirm={() => save({ api_key: '' })}
                  />
                )}
              </div>
              <p className="text-sm text-muted">
                AI-hjälpen är valfri — hela spelet fungerar utan den. En nyckel hämtas under API
                Keys på console.anthropic.com (kräver eget konto). Nyckeln sparas på den här datorn,
                i filen backend/.env, och visas aldrig igen. Med AI:n på kostar varje klick på en
                AI-knapp pengar.
              </p>
            </form>
          )}
        </>
      )}
      {error && (
        <p role="alert" className="text-sm text-red-400">
          {error}
        </p>
      )}
    </div>
  )
}

export default AiSettings
