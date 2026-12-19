import Button from './Button.jsx'

// Avslutar omgången, så att den flyttas från pågående på startsidan. Går att ångra.
function FinishRun({ finished, onChange }) {
  return (
    <div className="panel flex flex-wrap items-center gap-4 p-5">
      <Button
        secondary={finished}
        type="button"
        onClick={() => onChange(finished ? 'active' : 'finished')}
      >
        {finished ? 'Öppna omgången igen' : 'Avsluta omgång'}
      </Button>
      <p className="min-w-0 flex-1 basis-72 text-sm text-muted">
        {finished
          ? 'Omgången är avslutad och ligger under Avslutade omgångar på startsidan.'
          : 'När spelet är klart. Allt sparas, och omgången går att öppna igen.'}
      </p>
    </div>
  )
}

export default FinishRun
