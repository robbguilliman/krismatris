import { useFeature } from '../features.js'

// Visar innehållet bara om funktionen är på i omgångens läge, se features.js.
function Feature({ name, children }) {
  return useFeature(name) ? children : null
}

export default Feature
