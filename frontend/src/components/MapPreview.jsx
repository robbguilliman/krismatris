import { MAP_DRAWINGS } from './mapDrawings.js'

// En liten bild av kartan, utan namn och markörer. zones är zonerna som scenariot använder.
function MapPreview({ mapTemplate, zones }) {
  const Drawing = MAP_DRAWINGS[mapTemplate]
  return (
    <div className="border border-line" aria-hidden="true">
      <Drawing zones={zones} hideNames />
    </div>
  )
}

export default MapPreview
