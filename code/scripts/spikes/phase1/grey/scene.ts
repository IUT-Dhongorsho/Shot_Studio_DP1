/**
 * Draws the baked performance and posts every frame to render.ts.
 * The clock is stepped frame by frame. Nothing is recorded in real time.
 */
import config from './shots.json'
import { actor, type ActorMeta, cameraAt, kitchen, lights, makeRenderer, type Move, scene } from './stage'

type SceneMeta = { shotFrames: number; actors: Record<string, ActorMeta> }

const log = (text: string) => (document.getElementById('log')!.textContent = text)

async function main() {
  const query = new URLSearchParams(location.search)
  const only = query.get('frames')?.split(',').map(Number)
  const meta: SceneMeta = await (await fetch('/data/scene.json')).json()
  kitchen()
  lights()
  const actors = await Promise.all(Object.entries(meta.actors).map(([n, m]) => actor(n, m)))
  const renderer = makeRenderer()
  document.body.append(renderer.domElement)

  const frames = only ?? Array.from({ length: meta.shotFrames }, (_, i) => i)
  const shots = config.shots.filter((s) => !query.has('shot') || s.id === query.get('shot'))
  const sizes = config.sizes.filter(([w]) => !query.has('width') || w === Number(query.get('width')))
  for (const shot of shots) {
    for (const f of frames) {
      actors.forEach((show) => show(shot.startFrame + f))
      const t = f / (meta.shotFrames - 1)
      for (const [width, height] of sizes) {
        renderer.setSize(width, height)
        const camera = cameraAt(shot.from as Move, shot.to as Move, shot.verticalFov, width / height, t)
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
