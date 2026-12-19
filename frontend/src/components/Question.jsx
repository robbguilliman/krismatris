import SectionTitle from './SectionTitle.jsx'

// Analysfrågan i en egen ruta. children är valfritt innehåll under frågan.
function Question({ text, children }) {
  return (
    <section aria-label="Analysfrågan">
      <SectionTitle>Analysfrågan</SectionTitle>
      <div className="panel space-y-3 px-6 py-5">
        <p className="max-w-5xl text-2xl leading-snug wrap-anywhere">{text}</p>
        {children}
      </div>
    </section>
  )
}

export default Question
