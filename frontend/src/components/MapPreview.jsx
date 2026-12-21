import MapBackdrop from './MapBackdrop.jsx'

// En liten bild av kartan, utan namn och markörer. zones är zonerna som scenariot använder.
function MapPreview({ mapTemplate, mapImageId = null, mapOverlay = 'none', zones = [] }) {
  return (
    <div className="border border-line" aria-hidden="true">
      <MapBackdrop
        mapTemplate={mapTemplate}
        mapImageId={mapImageId}
        mapOverlay={mapOverlay}
        zones={zones}
        hideNames
      />
    </div>
  )
}

export default MapPreview
