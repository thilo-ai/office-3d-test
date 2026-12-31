// Packs the model: small numbers instead of long ones, and compressed. Usage: node pack.mjs <raw.glb> <office.glb>
import { NodeIO } from '@gltf-transform/core'
import { ALL_EXTENSIONS } from '@gltf-transform/extensions'
import { dedup, meshopt, prune, weld } from '@gltf-transform/functions'
import { MeshoptEncoder } from 'meshoptimizer'
import { statSync } from 'node:fs'

const [from, to] = process.argv.slice(2)
await MeshoptEncoder.ready
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder })
const file = await io.read(from)
await file.transform(
  dedup(),
  prune({ keepAttributes: true, keepExtras: true }),
  weld(),
  // TEXCOORD_1 is the place in the light map, it needs all its digits
  meshopt({ encoder: MeshoptEncoder, level: 'medium', quantizePosition: 14, quantizeTexcoord: 14 }),
)
await io.write(to, file)
console.log(`${to}: ${(statSync(to).size / 1e6).toFixed(2)} MB`)
for (const t of file.getRoot().listTextures()) console.log(`  ${t.getName()} ${t.getSize()} ${(t.getImage().byteLength / 1e3).toFixed(0)} kB`)
