import {
  AgXToneMapping, Box3, BufferAttribute, BufferGeometry, Color, DoubleSide, FrontSide, Group, Mesh, MeshBasicMaterial,
  MeshStandardMaterial, PerspectiveCamera, PlaneGeometry, PMREMGenerator, Scene, ShaderChunk, SphereGeometry, SRGBColorSpace,
  Spherical, Texture, TextureLoader, Vector3, WebGLRenderer, BackSide, type Object3D,
} from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js'
import light0 from './light-0.webp'
import light1 from './light-1.webp'
import modelUrl from './office.glb?url'
import shadowUrl from './shadow.webp'
import { office, type Room } from './office'

// All light on the walls and the furniture is in the light maps. The surroundings only make reflections,
// and a dark corner of a room does not reflect a bright sky.
ShaderChunk.lights_fragment_maps = ShaderChunk.lights_fragment_maps
  .replace(/irradiance \+= getIBLIrradiance\( geometryNormal \);/, '#ifndef USE_LIGHTMAP\n$&\n#endif')
  .concat(`
#if defined( USE_LIGHTMAP ) && defined( RE_IndirectSpecular )
  radiance *= smoothstep( 0.0, 2.2, dot( lightMapIrradiance, vec3( 0.333 ) ) );
#endif`)

export type Viewer = {
  show: (room: Room) => void
  turn: (degrees: number) => void
  zoom: (factor: number) => void
  dispose: () => void
}

/** free: the part of the picture that no text covers, from its upper edge, in pixels. The office is shown there. */
type Options = { still: boolean; free: () => { top: number; height: number }; onReady: () => void; onError: (error: unknown) => void; onProgress: (part: number) => void }

const EXPOSURE = 1.0
const DAYLIGHT = new Color(1.0, 0.975, 0.93) // takes the blue of the sky out of the white walls
const STEEPEST = 0.12 // from straight above, in radians
const FLATTEST = 1.13

/** The surroundings that are seen in chrome and glass: a bright sky and a pale ground. */
function surroundings(renderer: WebGLRenderer) {
  const scene = new Scene()
  const sky = new SphereGeometry(10, 24, 12)
  const color = new Color()
  const colors: number[] = []
  const p = sky.getAttribute('position')
  for (let i = 0; i < p.count; i++) {
    const up = p.getY(i) / 10
    color.set(up > 0 ? '#dfeaf2' : '#8f938c').multiplyScalar(up > 0.55 ? 1.7 : up > 0 ? 0.9 : 0.5)
    colors.push(color.r, color.g, color.b)
  }
  sky.setAttribute('color', new BufferAttribute(new Float32Array(colors), 3))
  scene.add(new Mesh(sky, new MeshBasicMaterial({ vertexColors: true, side: BackSide })))
  const maker = new PMREMGenerator(renderer)
  const target = maker.fromScene(scene, 0.03)
  maker.dispose()
  sky.dispose()
  return target
}

/** One mesh for each material instead of one for each part of each chair, so a phone has little to do. */
function merge(root: Object3D, lights: Texture[]) {
  root.updateMatrixWorld(true)
  const parts = new Map<string, { material: MeshStandardMaterial; map: number; list: BufferGeometry[] }>()
  root.traverse((node) => {
    if (!(node instanceof Mesh)) return
    const place = (node.userData.light ?? node.parent?.userData.light) as [number, number, number, number] | undefined
    const material = node.material as MeshStandardMaterial
    const map = place?.[0] ?? -1
    const source = node.geometry as BufferGeometry
    const flat = new BufferGeometry()
    flat.setIndex(source.index && new BufferAttribute(new Uint32Array(source.index.array), 1))
    for (const name of ['position', 'normal', 'uv', 'uv1']) {
      const from = source.getAttribute(name)
      const size = name.startsWith('uv') ? 2 : 3
      const to = new Float32Array((source.getAttribute('position').count) * size)
      if (from) for (let i = 0; i < from.count; i++) for (let k = 0; k < size; k++) to[i * size + k] = from.getComponent(i, k)
      if (name === 'uv1' && place) {
        for (let i = 0; i < to.length; i += 2) {
          to[i] = place[1] + to[i] * place[3]
          to[i + 1] = place[2] + to[i + 1] * place[3]
        }
      }
      flat.setAttribute(name, new BufferAttribute(to, size))
    }
    flat.applyMatrix4(node.matrixWorld)
    const key = `${material.uuid} ${map}`
    if (!parts.has(key)) parts.set(key, { material, map, list: [] })
    parts.get(key)!.list.push(flat)
  })
  const group = new Group()
  for (const { material, map, list } of parts.values()) {
    const m = material.clone()
    if (map >= 0) {
      m.lightMap = lights[map]
      m.lightMapIntensity = Math.PI * office.light
    }
    m.color.multiply(DAYLIGHT)
    m.envMapIntensity = m.metalness > 0.5 ? 1 : 0.8
    m.side = m.transparent || /leaf/.test(m.name) ? DoubleSide : FrontSide
    if (m.map) m.map.anisotropy = 8
    if (/glass$/i.test(m.name) && m.transparent) m.depthWrite = false
    const mesh = new Mesh(mergeGeometries(list), m)
    mesh.renderOrder = m.transparent ? 2 : 0
    group.add(mesh)
    list.forEach((g) => g.dispose())
  }
  return group
}

export function createViewer(host: HTMLElement, first: Room, options: Options): Viewer {
  const renderer = new WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'low-power' })
  renderer.toneMapping = AgXToneMapping
  renderer.toneMappingExposure = EXPOSURE
  host.append(renderer.domElement)
  const scene = new Scene()
  const around = surroundings(renderer)
  scene.environment = around.texture
  const camera = new PerspectiveCamera(24, 1, 1, 200)
  const controls = new OrbitControls(camera, renderer.domElement)
  controls.enableDamping = !options.still
  controls.dampingFactor = 0.08
  controls.minPolarAngle = STEEPEST
  controls.maxPolarAngle = FLATTEST
  controls.enablePan = false
  controls.rotateSpeed = 0.7
  renderer.domElement.style.touchAction = 'pan-y' // a finger that moves up or down scrolls the page
  // the wheel scrolls the page too; with Ctrl, or two fingers on a trackpad, it zooms
  const wheel = (e: WheelEvent) => { if (!e.ctrlKey && !e.metaKey) e.stopPropagation() }
  host.addEventListener('wheel', wheel, { capture: true })

  let frame = 0
  let alive = true
  let room = first
  let flight: { start: number; from: Spherical; to: Spherical; at: Vector3; target: Vector3 } | null = null
  const offset = new Vector3()

  const draw = () => {
    frame = 0
    if (!alive) return
    let more = false
    if (flight) {
      const k = Math.min(1, (performance.now() - flight.start) / 1400)
      const e = k * k * k * (k * (6 * k - 15) + 10)
      const s = new Spherical(
        Math.exp(Math.log(flight.from.radius) + (Math.log(flight.to.radius) - Math.log(flight.from.radius)) * e),
        flight.from.phi + (flight.to.phi - flight.from.phi) * e,
        flight.from.theta + (flight.to.theta - flight.from.theta) * e,
      )
      controls.target.lerpVectors(flight.at, flight.target, e)
      camera.position.setFromSpherical(s).add(controls.target)
      if (k === 1) flight = null
      more = true
    }
    more = controls.update() || more
    renderer.render(scene, camera)
    if (more) redraw()
  }
  const redraw = () => { if (!frame && alive) frame = requestAnimationFrame(draw) }
  controls.addEventListener('change', redraw)
  controls.addEventListener('start', () => { flight = null; redraw() })

  /** Where the camera has to stand so that the whole room fits into the picture. */
  function place(r: Room) {
    const [w, e, n, s] = r.box
    const target = new Vector3((w + e) / 2, r.key === 'whole' ? 0.6 : 0.7, (n + s) / 2)
    const from = new Spherical().setFromVector3(new Vector3(r.from[0], r.from[2], -r.from[1]))
    const upright = host.clientWidth < options.free().height * 1.1
    if (upright && r.key === 'whole') { // the long office stands upright on a phone
      from.theta = -Math.PI / 2 + 0.32
      from.phi = 0.5
    }
    const probe = camera.clone()
    const tall = host.clientHeight
    const { top, height } = options.free()
    const corners = [w, e].flatMap((x) => [n, s].flatMap((z) => [0, office.ceiling].map((y) => new Vector3(x, y, z))))
    let near = 2
    let far = 90
    for (let i = 0; i < 24; i++) {
      from.radius = (near + far) / 2
      probe.position.setFromSpherical(from).add(target)
      probe.lookAt(target)
      probe.updateMatrixWorld()
      const fits = corners.every((c) => { const q = c.clone().project(probe); const y = ((1 - q.y) / 2) * tall; return Math.abs(q.x) < 0.93 && y > top + 46 && y < top + height - 24 })
      if (fits) far = from.radius
      else near = from.radius
    }
    from.radius = far
    return { from, target }
  }

  function show(r: Room, jump = false) {
    room = r
    const { from, target } = place(r)
    controls.minDistance = 4
    controls.maxDistance = place(office.rooms[0]).from.radius * 1.25
    if (jump || options.still) {
      controls.target.copy(target)
      camera.position.setFromSpherical(from).add(target)
      flight = null
    } else {
      const now = new Spherical().setFromVector3(offset.copy(camera.position).sub(controls.target))
      from.theta = now.theta + ((((from.theta - now.theta + Math.PI) % (2 * Math.PI)) + 2 * Math.PI) % (2 * Math.PI)) - Math.PI
      flight = { start: performance.now(), from: now, to: from, at: controls.target.clone(), target }
    }
    redraw()
  }

  let shape = 0
  const resize = () => {
    const { clientWidth: w, clientHeight: h } = host
    if (!w || !h) return
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2))
    renderer.setSize(w, h, false)
    camera.aspect = w / h
    const { top, height } = options.free()
    // the model fades out behind the words above it and the rooms below it
    renderer.domElement.style.maskImage = `linear-gradient(transparent ${top - 6}px, #000 ${top + 48}px, #000 ${top + height - 36}px, transparent ${top + height + 10}px)`
    camera.setViewOffset(w, h, 0, h / 2 - top - height / 2, w, h)
    if (Math.abs(shape - w / h) > 0.02) show(room, true) // not when only the address bar of a phone goes away
    shape = w / h
    redraw()
  }
  const watch = new ResizeObserver(resize)
  watch.observe(host)

  const pictures = new TextureLoader()
  const lightMap = async (url: string) => {
    const t = await pictures.loadAsync(url)
    t.flipY = false
    t.colorSpace = SRGBColorSpace
    t.channel = 1
    return t
  }
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder)
  Promise.all([
    loader.loadAsync(modelUrl, (e) => e.total && options.onProgress(e.loaded / e.total)),
    lightMap(light0),
    lightMap(light1),
    pictures.loadAsync(shadowUrl),
  ]).then(([file, a, b, shadow]) => {
    if (!alive) return
    const model = merge(file.scene, [a, b])
    shadow.colorSpace = SRGBColorSpace
    const ground = new Mesh(new PlaneGeometry(44, 32), new MeshBasicMaterial({ map: shadow, transparent: true, depthWrite: false, toneMapped: false }))
    ground.rotation.x = -Math.PI / 2
    ground.position.set(7, new Box3().setFromObject(model).min.y - 0.01, 3)
    ground.renderOrder = -1
    scene.add(ground, model)
    renderer.compile(scene, camera)
    draw()
    options.onReady()
  }).catch(options.onError)

  return {
    show,
    turn(degrees) {
      const now = new Spherical().setFromVector3(offset.copy(camera.position).sub(controls.target))
      const to = now.clone()
      to.theta += (degrees * Math.PI) / 180
      flight = { start: performance.now() - (options.still ? 2000 : 700), from: now, to, at: controls.target.clone(), target: controls.target.clone() }
      redraw()
    },
    zoom(factor) {
      const now = new Spherical().setFromVector3(offset.copy(camera.position).sub(controls.target))
      const to = now.clone()
      to.radius = Math.min(controls.maxDistance, Math.max(controls.minDistance, to.radius * factor))
      flight = { start: performance.now() - (options.still ? 2000 : 700), from: now, to, at: controls.target.clone(), target: controls.target.clone() }
      redraw()
    },
    dispose() {
      alive = false
      cancelAnimationFrame(frame)
      watch.disconnect()
      host.removeEventListener('wheel', wheel, { capture: true })
      controls.dispose()
      scene.traverse((o) => {
        if (!(o instanceof Mesh)) return
        o.geometry.dispose()
        for (const v of Object.values(o.material)) if (v instanceof Texture) v.dispose()
        o.material.dispose()
      })
      around.dispose()
      renderer.dispose()
      renderer.domElement.remove()
    },
  }
}
