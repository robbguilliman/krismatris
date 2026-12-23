// Kör mallar genom utkastet i Nytt scenario och tillbaka: paket -> fromPackage -> toPackage.
// Läser { maps, packages } som JSON på stdin och skriver paketen som JSON på stdout.
// Används av test_draft_roundtrip.py, som jämför resultatet med originalet.
import { readFileSync } from 'node:fs'
import { fromPackage, toPackage } from '../../frontend/src/components/setupDraft.js'

const { maps, packages } = JSON.parse(readFileSync(0, 'utf8'))
const result = packages.map((pkg) => toPackage(fromPackage(pkg, maps, { keepTitle: true })))
process.stdout.write(JSON.stringify(result))
