import { useEffect, useState } from 'react'
import { getInvites, getNetwork } from '../api.js'
import Button from './Button.jsx'
import QrCode from './QrCode.jsx'

// En länk per aktör, med datorns adress i nätverket så att den fungerar från en annan dator.
function InviteLinks({ scenarioId }) {
  const [invites, setInvites] = useState(null) // null = inte hämtat än
  const [addresses, setAddresses] = useState([])
  const [address, setAddress] = useState('')
  const [localOnly, setLocalOnly] = useState(false) // startad så att bara den här datorn når appen
  const [copiedId, setCopiedId] = useState(null)
  const [qrId, setQrId] = useState(null) // aktören vars QR-kod visas, en i taget så att rätt kod skannas
  const [error, setError] = useState(null)

  useEffect(() => {
    Promise.all([getInvites(scenarioId), getNetwork()])
      .then(([newInvites, network]) => {
        setInvites(newInvites)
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

  const { port } = window.location
  const origin = `http://${address}${port && `:${port}`}`

  return (
    <div className="mt-4 space-y-4">
      <p className="text-sm text-muted">
        Ge varje spelare sin egen länk eller QR-kod. Där lämnar de in sina handlingar. Spelarens
        dator eller mobil måste vara på samma nätverk.
        {/* agy: praktiskt tips på skol- och arbetsplatsnätverk */}
        {!localOnly &&
          ' Blockerar skol- eller jobbnätverket? Dela internet (hotspot) från en mobil och anslut datorn och spelarnas mobiler dit.'}
      </p>
      {localOnly && (
        <p className="border-l-2 border-accent pl-3">
          Appen är startad bara för den här datorn. Ska spelare ansluta med mobilen stänger du det svarta
          fönstret och dubbelklickar på starta-med-spelare. Spelet finns kvar.
        </p>
      )}
      {!localOnly && addresses.length === 0 && (
        <p>Datorn har inget nätverk, så länkarna fungerar bara här på datorn.</p>
      )}
      {addresses.length > 1 && (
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
          return (
            <li
              key={invite.actor_id}
              className="space-y-2 border-l-4 pl-3"
              style={{ borderColor: invite.color }}
            >
              <h3 className="font-mono font-bold">{invite.name}</h3>
              <p className="font-mono text-sm break-all select-all">{link}</p>
              <Button
                secondary
                type="button"
                aria-label={`Kopiera länk: ${invite.name}`}
                onClick={() => handleCopy(invite.actor_id, link)}
              >
                {copiedId === invite.actor_id ? 'Kopierad' : 'Kopiera länk'}
              </Button>{' '}
              {!localOnly && addresses.length > 0 && (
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
              {qrId === invite.actor_id && (
                <>
                  <QrCode text={link} label={`QR-kod med länken till ${invite.name}`} />
                  <p className="text-sm text-muted">
                    Skanna med mobilens kamera. Koden är personlig, så visa den inte på projektorn.
                  </p>
                </>
              )}
            </li>
          )
        })}
      </ul>
      {error && <p className="text-red-400">{error}</p>}
    </div>
  )
}

export default InviteLinks
