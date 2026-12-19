import SectionTitle from './SectionTitle.jsx'
import ZoneList from './ZoneList.jsx'

// Visas i stället för kartan när gruppen spelar på en egen karta i rummet.
// Platserna finns kvar, eftersom de går att använda som argument.
function OwnMap({ zones }) {
  return (
    <section>
      <SectionTitle>Er egen karta</SectionTitle>
      <div className="panel">
        <p className="px-4 py-3">
          Omgången spelas utan karta i appen. Scenariots platser finns här om ni vill använda dem.
          Spelledaren skriver i berättelsen när något flyttas, så att det kommer med i
          efterhandsanalysen.
        </p>
        <ZoneList zones={zones} />
      </div>
    </section>
  )
}

export default OwnMap
