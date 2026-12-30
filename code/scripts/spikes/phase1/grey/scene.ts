/**
 * Draws the baked performance in Three.js and posts every frame to render.ts.
 * The clock is stepped frame by frame. Nothing is recorded in real time.
 */
import * as THREE from 'three'
import config from './shots.json'

type Vec = [number, number, number]
type ActorMeta = { vertices: number; eyeFront: number; parts: Record<string, number[]> }
type SceneMeta = { shotFrames: number; actors: Record<string, ActorMeta> }

const log = (text: string) => (document.getElementById('log')!.textContent = text)
const clay = (grey: number) =>
  new THREE.MeshStandardMaterial({ color: new THREE.Color().setHSL(0, 0, grey), roughness: 0.95 })

const scene = new THREE.Scene()
scene.background = new THREE.Color(0x8c8c8c)

function box(size: Vec, at: Vec, grey: number) {
  const mesh = new THREE.Mesh(new THREE.BoxGeometry(...size), clay(grey))
  mesh.position.set(...at)
  mesh.castShadow = mesh.receiveShadow = true
  scene.add(mesh)
}

function cylinder(top: number, bottom: number, height: number, at: Vec, grey: number) {
  const mesh = new THREE.Mesh(new THREE.CylinderGeometry(top, bottom, height, 40), clay(grey))
  mesh.position.set(...at)
  mesh.castShadow = mesh.receiveShadow = true
  scene.add(mesh)
}

function kitchen() {
  // Room. Walls run past every camera's view, so no frame has an empty background.
  box([7, 0.1, 8], [0.5, -0.05, 0], 0.42)
  box([0.1, 3, 8], [-1.75, 1.5, 0], 0.62)
  box([7, 3, 0.1], [0.5, 1.5, 2.6], 0.58)
  box([7, 3, 0.1], [0.5, 1.5, -2.6], 0.58)
  // Counter, wall cupboards, a window between them, and a fridge.
  box([0.6, 0.88, 3.2], [-1.4, 0.44, 0], 0.5)
  box([0.64, 0.04, 3.24], [-1.39, 0.9, 0], 0.68)
  for (const z of [-1.2, -0.4, 0.4, 1.2]) box([0.02, 0.7, 0.76], [-1.09, 0.45, z], 0.55)
  for (const z of [-1.25, 1.25]) box([0.35, 0.65, 0.8], [-1.52, 1.85, z], 0.52)
  box([0.04, 1.0, 1.3], [-1.69, 1.6, 0], 0.85)
  for (const z of [-0.65, 0, 0.65]) box([0.07, 1.06, 0.05], [-1.67, 1.6, z], 0.45)
  for (const y of [1.08, 2.12]) box([0.07, 0.05, 1.35], [-1.67, y, 0], 0.45)
  box([0.65, 1.8, 0.65], [-1.38, 0.9, 2.05], 0.7)
  // Shelf and a picture on the wall behind the daughter, for the close-ups.
  box([1.1, 0.04, 0.22], [-0.75, 1.5, 2.45], 0.45)
  cylinder(0.05, 0.06, 0.18, [-1.0, 1.61, 2.45], 0.68)
  cylinder(0.07, 0.05, 0.12, [-0.75, 1.58, 2.45], 0.5)
  box([0.16, 0.24, 0.05], [-0.45, 1.64, 2.45], 0.72)
  // Table, cups and chairs.
  box([0.78, 0.04, 0.86], [0, 0.72, 0], 0.55)
  for (const x of [-0.34, 0.34]) for (const z of [-0.38, 0.38]) box([0.05, 0.7, 0.05], [x, 0.35, z], 0.45)
  cylinder(0.04, 0.034, 0.09, [0.2, 0.785, -0.12], 0.8)
  cylinder(0.04, 0.034, 0.09, [-0.2, 0.785, 0.14], 0.8)
  for (const side of [1, -1]) {
    const z = 0.74 * side
    box([0.42, 0.04, 0.42], [0, 0.44, z], 0.4)
    box([0.4, 0.3, 0.03], [0, 0.78, z + 0.225 * side], 0.4)
    for (const x of [-0.18, 0.18]) {
      box([0.035, 0.44, 0.035], [x, 0.22, z - 0.18 * side], 0.36)
      box([0.035, 0.93, 0.035], [x, 0.465, z + 0.225 * side], 0.36)
    }
  }
}

function lights() {
  scene.add(new THREE.HemisphereLight(0xffffff, 0x8a8a8a, 1.45))
  const key = new THREE.DirectionalLight(0xffffff, 1.35)
  key.position.set(2.4, 2.3, -1.3)
  key.castShadow = true
  key.shadow.mapSize.set(2048, 2048)
  key.shadow.radius = 9
  key.shadow.blurSamples = 20
  key.shadow.normalBias = 0.02
  Object.assign(key.shadow.camera, { left: -3, right: 3, top: 3, bottom: -3, near: 0.1, far: 9 })
  scene.add(key)
}

const GREYS: Record<string, Record<string, number>> = {
  daughter: { skin: 0.66, clothes: 0.52, hair: 0.24, eyes: 0.9, teeth: 0.6, mouth: 0.1 },
  father: { skin: 0.6, clothes: 0.38, hair: 0.6, eyes: 0.9, teeth: 0.6, mouth: 0.1 },
}

async function actor(name: string, meta: ActorMeta) {
  const load = async (file: string) => new Float32Array(await (await fetch(`/data/${file}`)).arrayBuffer())
  const positions = await load(`${name}.positions.f32`)
  const eyes = await load(`${name}.eyes.f32`)
  const stride = meta.vertices * 3
  const parts = Object.entries(meta.parts).map(([part, index]) => {
    const geometry = new THREE.BufferGeometry()
    geometry.setAttribute('position', new THREE.BufferAttribute(new Float32Array(stride), 3))
    geometry.setIndex(index)
    const material = clay(GREYS[name][part])
    material.side = THREE.DoubleSide
    const mesh = new THREE.Mesh(geometry, material)
    mesh.castShadow = mesh.receiveShadow = true
    mesh.frustumCulled = false
    scene.add(mesh)
    return geometry
  })
  // Dark irises, so the clip says where each actor looks.
  const irises = [0, 1].map(() => {
    const cap = new THREE.SphereGeometry(meta.eyeFront + 0.0002, 32, 16, 0, Math.PI * 2, 0, 0.42)
    const material = clay(0.13)
    // Always in front of the eyeball, still behind the lids.
    Object.assign(material, { polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -40 })
    const mesh = new THREE.Mesh(cap.rotateX(Math.PI / 2), material)
    mesh.matrixAutoUpdate = false
    scene.add(mesh)
    return mesh
  })
  return (frame: number) => {
    for (const geometry of parts) {
      const attribute = geometry.getAttribute('position') as THREE.BufferAttribute
      attribute.copyArray(positions.subarray(frame * stride, (frame + 1) * stride))
      attribute.needsUpdate = true
      geometry.computeVertexNormals()
    }
    irises.forEach((iris, i) => {
      const e = eyes.subarray((frame * 2 + i) * 12, (frame * 2 + i + 1) * 12)
      iris.matrix.set(e[3], e[6], e[9], e[0], e[4], e[7], e[10], e[1], e[5], e[8], e[11], e[2], 0, 0, 0, 1)
    })
  }
}

async function main() {
  const query = new URLSearchParams(location.search)
  const only = query.get('frames')?.split(',').map(Number)
  const meta: SceneMeta = await (await fetch('/data/scene.json')).json()
  kitchen()
  lights()
  const actors = await Promise.all(Object.entries(meta.actors).map(([n, m]) => actor(n, m)))
  const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true })
  renderer.shadowMap.enabled = true
  renderer.shadowMap.type = THREE.VSMShadowMap
  renderer.toneMapping = THREE.NoToneMapping
  document.body.append(renderer.domElement)

  const frames = only ?? Array.from({ length: meta.shotFrames }, (_, i) => i)
  const shots = config.shots.filter((s) => !query.has('shot') || s.id === query.get('shot'))
  const sizes = config.sizes.filter(([w]) => !query.has('width') || w === Number(query.get('width')))
  for (const shot of shots) {
    for (const f of frames) {
      actors.forEach((show) => show(shot.startFrame + f))
      const t = f / (meta.shotFrames - 1)
      const e = t * t * (3 - 2 * t)
      const mix = (a: number[], b: number[]) =>
        new THREE.Vector3().fromArray(a).lerp(new THREE.Vector3().fromArray(b), e)
      for (const [width, height] of sizes) {
        renderer.setSize(width, height)
        const camera = new THREE.PerspectiveCamera(shot.verticalFov, width / height, 0.05, 30)
        camera.position.copy(mix(shot.from.position, shot.to.position))
        camera.lookAt(mix(shot.from.target, shot.to.target))
        renderer.render(scene, camera)
        const blob = await new Promise<Blob | null>((done) => renderer.domElement.toBlob(done, 'image/png'))
        const response = await fetch(`/frame/${shot.id}/${width}x${height}/${f}`, { method: 'POST', body: blob })
        if (!response.ok) throw new Error(await response.text())
      }
      log(`${shot.id} ${f + 1}`)
    }
  }
  await fetch('/done', { method: 'POST' })
}

main().catch((error) => fetch('/done', { method: 'POST', body: String(error.stack ?? error) }))
