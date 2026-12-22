import { useEffect, useState } from 'react'
import { getInvites, getNetwork, getScribeInvite } from '../api.js'
import Button from './Button.jsx'
import QrCode from './QrCode.jsx'

// En länk per aktör, samt en valfri sekreterarlänk, med datorns adress i nätverket.
function InviteLinks({ scenarioId }) {
  const [invites, setInvites] = useState(null) // null = inte hämtat än
  const [scribePath, setScribePath] = useState(null)
  const [addresses, setAddresses] = useState([])
  const [address, setAddress] = useState('')
  const [localOnly, setLocalOnly] = useState(false) // startad så att bara den här datorn når appen
  const [copiedId, setCopiedId] = useState(null)
  const [qrId, setQrId] = useState(null) // aktören vars QR-kod visas, en i taget så att rätt kod skannas
  const [error, setError] = useState(null)

  useEffect(() => {
    Promise.all([getInvites(scenarioId), getNetwork(), getScribeInvite(scenarioId)])
      .then(([newInvites, network, scribe]) => {
        setInvites(newInvites)
        setScribePath(scribe?.path ?? null)
        setLocalOnly(network.local_only)
        const usable = network.local_only ? [] : network.addresses
        setAddresses(usable)
        setAddress(usable[0] ?? window.location.hostname)
      })
      .catch((err) => setError(err.message))
  }, [scenarioId])

  async function handleCopy(id, link) {
    setError(null)
    try {
      await navigator.clipboard.writeText(link)
      setCopiedId(id)
    } catch {
      // Webbläsaren tillåter bara kopiering på localhost och https.
      setCopiedId(null)
      setError('Det gick inte att kopiera. Markera länken och kopiera den själv.')
    }
  }

  if (!invites) {
    return (
      <p className={`mt-4 ${error ? 'text-red-400' : 'text-muted'}`}>{error ?? 'Hämtar länkar'}</p>
    )
  }

  const isLocalHost = ['localhost', '127.0.0.1', '::1', '[::1]'].includes(window.location.hostname)
  const hosted = window.location.protocol === 'https:' || !isLocalHost
  const { port } = window.location
  const origin = hosted
    ? window.location.origin
    : `http://${address}${port && `:${port}`}`
  const canShowQr = !localOnly && (hosted || addresses.length > 0)

  return (
    <div className="mt-4 space-y-4">
      <p className="text-sm text-muted">
        Ge varje spelare sin egen länk eller QR-kod. Där lämnar de in sina handlingar.
        {!hosted && ' Spelarens dator eller mobil måste vara på samma nätverk.'}
        {/* agy: praktiskt tips på skol- och arbetsplatsnätverk vid lokal körning */}
        {!hosted &&
          !localOnly &&
          ' Blockerar skol- eller jobbnätverket? Dela internet (hotspot) från en mobil och anslut datorn och spelarnas mobiler dit.'}
      </p>
      {localOnly && (
        <p className="border-l-2 border-accent pl-3">
          Appen är startad bara för den här datorn. Ska spelare ansluta med mobilen stänger du det svarta
          fönstret och dubbelklickar på starta-med-spelare. Spelet finns kvar.
        </p>
      )}
      {!hosted && !localOnly && addresses.length === 0 && (
        <p>Datorn har inget nätverk, så länkarna fungerar bara här på datorn.</p>
      )}
      {!hosted && addresses.length > 1 && (
        <label className="block">
          <span className="text-sm text-muted">
            Datorns adress. Byt om länkarna inte fungerar.
          </span>
          <select
            value={address}
            onChange={(event) => {
              setAddress(event.target.value)
              setCopiedId(null)
            }}
            className="mt-1 block border border-line bg-night px-3 py-2"
          >
            {addresses.map((ip) => (
              <option key={ip}>{ip}</option>
            ))}
          </select>
        </label>
      )}
      {invites.length === 0 && <p className="text-muted">Inga aktörer än.</p>}
      <ul className="space-y-3">
        {invites.map((invite) => {
          const link = origin + invite.path
          const viewKey = `view-${invite.actor_id}`
          const viewLink = invite.view_path ? origin + invite.view_path : ''
          return (
            <li
              key={invite.actor_id}
              className="space-y-2 border-l-4 pl-3"
              style={{ borderColor: invite.color }}
            >
              <h3 className="font-mono font-bold">{invite.name}</h3>
              <p className="font-mono text-sm break-all select-all">{link}</p>
              <div className="flex flex-wrap gap-2">
                <Button
                  secondary
                  type="button"
                  aria-label={`Kopiera länk: ${invite.name}`}
                  onClick={() => handleCopy(invite.actor_id, link)}
                >
                  {copiedId === invite.actor_id ? 'Kopierad' : 'Kopiera länk'}
                </Button>
                {canShowQr && (
                  <Button
                    secondary
                    type="button"
                    aria-expanded={qrId === invite.actor_id}
                    aria-label={`QR-kod: ${invite.name}`}
                    onClick={() => setQrId(qrId === invite.actor_id ? null : invite.actor_id)}
                  >
                    {qrId === invite.actor_id ? 'Dölj QR-kod' : 'Visa QR-kod'}
                  </Button>
                )}
              </div>
              {qrId === invite.actor_id && (
                <>
                  <QrCode text={link} label={`QR-kod med länken till ${invite.name}`} />
                  <p className="text-sm text-muted">
                    Skanna med mobilens kamera. Koden är personlig, så visa den inte på projektorn.
                  </p>
                </>
              )}
              {viewLink && (
                <details className="pt-1">
                  <summary className="cursor-pointer text-sm text-muted hover:text-ink">
                    Flera i laget? Visa läslänk
                  </summary>
                  <div className="mt-2 space-y-2 border-l border-line pl-3">
                    <p className="text-sm text-muted">
                      För övriga i laget som vill se karta, dolda mål, kort och handlingar på egen
                      skärm utan att kunna skriva in eller ändra något.
                    </p>
                    <p className="font-mono text-sm break-all select-all">{viewLink}</p>
                    <div className="flex flex-wrap gap-2">
                      <Button
                        secondary
                        type="button"
                        aria-label={`Kopiera läslänk: ${invite.name}`}
                        onClick={() => handleCopy(viewKey, viewLink)}
                      >
                        {copiedId === viewKey ? 'Kopierad' : 'Kopiera läslänk'}
                      </Button>
                      {canShowQr && (
                        <Button
                          secondary
                          type="button"
                          aria-expanded={qrId === viewKey}
                          aria-label={`QR-kod för läslänk: ${invite.name}`}
                          onClick={() => setQrId(qrId === viewKey ? null : viewKey)}
                        >
                          {qrId === viewKey ? 'Dölj QR-kod' : 'Visa QR-kod'}
                        </Button>
                      )}
                    </div>
                    {qrId === viewKey && (
                      <>
                        <QrCode
                          text={viewLink}
                          label={`QR-kod med läslänk till ${invite.name}`}
                        />
                        <p className="text-sm text-muted">
                          Visar lagets dolda mål och markörer, bara läsning. Visa den inte på
                          projektorn.
                        </p>
                      </>
                    )}
                  </div>
                </details>
              )}
            </li>
          )
        })}
      </ul>
      {scribePath && (
        <div className="space-y-2 border-t border-line pt-4">
          <h3 className="font-mono font-bold text-accent">Sekreterare (valfritt)</h3>
          <p className="text-sm text-muted">
            Om ni är två som leder övningen kan en sekreterare skriva in handlingar, motargument,
            berättelser, fakta, indikatorer, insikter, anteckningar samt flytta och rita på kartan.
            Sekreteraren kan inte byta steg, avslöja handlingar eller slå tärning. Hoppa över om du
            leder spelet ensam.
          </p>
          <p className="font-mono text-sm break-all select-all">{origin + scribePath}</p>
          <div className="flex flex-wrap gap-2">
            <Button
              secondary
              type="button"
              aria-label="Kopiera länk: Sekreterare"
              onClick={() => handleCopy('scribe', origin + scribePath)}
            >
              {copiedId === 'scribe' ? 'Kopierad' : 'Kopiera länk'}
            </Button>
            {canShowQr && (
              <Button
                secondary
                type="button"
                aria-expanded={qrId === 'scribe'}
                aria-label="QR-kod: Sekreterare"
                onClick={() => setQrId(qrId === 'scribe' ? null : 'scribe')}
              >
                {qrId === 'scribe' ? 'Dölj QR-kod' : 'Visa QR-kod'}
              </Button>
            )}
          </div>
          {qrId === 'scribe' && (
            <>
              <QrCode text={origin + scribePath} label="QR-kod med länken till sekreteraren" />
              <p className="text-sm text-muted">
                Länken ger full insyn i omgångens dolda mål och anteckningar. Visa den inte för
                spelarna.
              </p>
            </>
          )}
        </div>
      )}
      {error && <p className="text-red-400">{error}</p>}
    </div>
  )
}

export default InviteLinks
