import NoteItem from './NoteItem.jsx'

// Sparade anteckningar eller insikter, den nyaste först. empty visas när listan är tom.
// headingOf(note) ger raden ovanför texten. onSave(id, fields) returnerar true om det sparades.
function NoteList({ label, notes, empty, headingOf, onSave, onDelete }) {
  if (notes.length === 0) return <p className="text-muted">{empty}</p>

  return (
    <ul aria-label={label} className="space-y-3">
      {notes.toReversed().map((note) => (
        <NoteItem
          key={note.id}
          note={note}
          heading={headingOf(note)}
          onSave={(fields) => onSave(note.id, fields)}
          onDelete={() => onDelete(note.id)}
        />
      ))}
    </ul>
  )
}

export default NoteList
