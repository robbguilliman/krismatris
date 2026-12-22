const MAX_REASON = 200 // samma gräns som i backend

// Motiveringen till ett ingrepp.
function ReasonField({ value, onChange, autoFocus = false }) {
  return (
    <label className="block">
      <span className="text-sm text-muted">
        Motivering. Syns för alla i efterhandsanalysen.
      </span>
      <textarea
        rows="2"
        required
        autoFocus={autoFocus}
        maxLength={MAX_REASON}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        placeholder="1 kort mening"
        className="mt-1 block w-full border border-line bg-night px-3 py-2 placeholder:text-muted/55"
      />
    </label>
  )
}

export default ReasonField
