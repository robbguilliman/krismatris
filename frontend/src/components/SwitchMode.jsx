import ReasonButton from './ReasonButton.jsx'

// Byter omgången från grundläge till fullt läge. onSwitch(motivering) ger true om det gick bra.
function SwitchMode({ onSwitch }) {
  return (
    <ReasonButton
      label="Byt till fullt läge"
      confirmLabel="Ja, byt läge"
      note="Händelsekort, förmågekort, fakta, indikatorer och insikter kommer med i spelet. Allt som är spelat finns kvar. Det går bara att gå tillbaka genom att nollställa."
      initialReason="Gruppen är redo för fullt läge"
      onConfirm={onSwitch}
    />
  )
}

export default SwitchMode
