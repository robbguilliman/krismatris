import BlankSvg from './BlankSvg.jsx'
import BorderSvg from './BorderSvg.jsx'
import CitySvg from './CitySvg.jsx'
import CoastSvg from './CoastSvg.jsx'
import GridSvg from './GridSvg.jsx'
import HexSvg from './HexSvg.jsx'
import IslandSvg from './IslandSvg.jsx'

// Ritningen till varje kartmall. Nycklarna är samma som i MAP_TEMPLATES i backend/zones.py,
// där också platsernas ytor finns.
export const MAP_DRAWINGS = {
  island: IslandSvg,
  coast: CoastSvg,
  city: CitySvg,
  border: BorderSvg,
  grid: GridSvg,
  blank: BlankSvg,
  hex: HexSvg,
}
