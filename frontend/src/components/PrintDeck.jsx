import { useEffect } from 'react'
import { createPortal } from 'react-dom'
import DeckSlide from './DeckSlide.jsx'

// Alla bilder, en per liggande A4-sida, se print-deck i index.css. De syns bara i utskriften.
// Öppnar webbläsarens utskrift och anropar onDone när den är stängd.
function PrintDeck({ deck, onDone }) {
  useEffect(() => {
    const oldTitle = document.title
    document.title = `${deck.title}, efterhandsanalys` // blir PDF-filens namn
    window.addEventListener('afterprint', onDone)
    // Avbryts om komponenten tas bort direkt. React monterar den två gånger under utveckling.
    const timer = setTimeout(() => window.print())
    return () => {
      clearTimeout(timer)
      window.removeEventListener('afterprint', onDone)
      document.title = oldTitle
    }
  }, [deck, onDone])

  return createPortal(
    <div className="print-deck">
      {deck.slides.map((slide, index) => (
        <div key={index} className="print-page">
          <DeckSlide slide={slide} number={index + 1} count={deck.slides.length} />
        </div>
      ))}
    </div>,
    document.body,
  )
}

export default PrintDeck
