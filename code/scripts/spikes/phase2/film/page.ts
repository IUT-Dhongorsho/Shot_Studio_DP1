/**
 * Plays the grey film with its voices, and exports the clip of each shot when serve.ts asks for it.
 * The sound is the clock: the picture always shows the frame that belongs to what you hear.
 */
import {
  actor, type ActorMeta, cameraAt, freeCamera, kitchen, lights, makeRenderer, type Move, scene,
} from '../../phase1/grey/stage'

type Shot = {
  id: string; label: string; start: number; frames: number; renderFrames: number
  verticalFov: number; from: Move; to: Move
}
type Beat = { id: string; who: string; text: string | null; action: string | null; start: number; end: number }
type Meta = {
  title: string; fps: number; filmFrames: number; shots: Shot[]; script: Beat[]; actors: Record<string, ActorMeta>
}

const [WIDTH, HEIGHT] = [1152, 672] // the same shape as the 768x448 clips
const at = <T extends HTMLElement>(id: string) => document.getElementById(id) as T

/** The camera move runs over the whole rendered clip, so the page and the export show the same picture. */
const shotCamera = (shot: Shot, frame: number, aspect: number) =>
  cameraAt(shot.from, shot.to, shot.verticalFov, aspect, (frame - shot.start) / (shot.renderFrames - 1))

async function load() {
  const meta: Meta = await (await fetch('/data/scene.json')).json()
  kitchen()
  lights(0.7)
  const actors = await Promise.all(Object.entries(meta.actors).map(([n, m]) => actor(n, m)))
  return { meta, pose: (frame: number) => actors.forEach((show) => show(frame)), renderer: makeRenderer() }
}

async function play() {
  const { meta, pose, renderer } = await load()
  renderer.setSize(WIDTH, HEIGHT)
  at('picture').append(renderer.domElement)
  at('title').textContent = meta.title
  const sound = new Audio('/voice/film.wav')
  const free = freeCamera(renderer.domElement, WIDTH / HEIGHT)
  free.controls.enabled = false
  const seek = at<HTMLInputElement>('seek')
  seek.max = String(meta.filmFrames - 1)
  let freely = false
  let shown = -1

  // Half a frame later, so rounding never shows the frame before the chosen one.
  const go = (frame: number) => (sound.currentTime = (frame + 0.5) / meta.fps)
  const blocks = meta.shots.map((shot) => {
    const block = document.createElement('button')
    block.textContent = shot.label
    block.style.flex = `${shot.frames} 0 0`
    block.onclick = () => go(shot.start)
    at('shots').append(block)
    return block
  })
  const lines = meta.script.map((beat) => {
    const row = document.createElement('button')
    const who = document.createElement('b')
    who.textContent = beat.who
    row.append(who, beat.text ?? `(${beat.action?.replaceAll('_', ' ')})`)
    row.onclick = () => go(beat.start)
    const item = document.createElement('li')
    item.append(row)
    at('script').append(item)
    return row
  })
  const choose = (value: boolean) => {
    freely = value
    free.controls.enabled = value
    at('film').setAttribute('aria-pressed', String(!value))
    at('free').setAttribute('aria-pressed', String(value))
    shown = -1
  }
  at('film').onclick = () => choose(false)
  at('free').onclick = () => choose(true)
  const button = at<HTMLButtonElement>('play')
  button.onclick = () => (sound.paused ? sound.play() : sound.pause())
  sound.onplay = () => (button.textContent = 'Pause')
  sound.onpause = () => (button.textContent = 'Play')
  sound.onerror = () => fail(new Error('The voices could not be loaded.'))
  seek.oninput = () => go(Number(seek.value))
  button.disabled = false

  const draw = () => {
    const frame = Math.min(meta.filmFrames - 1, Math.floor(sound.currentTime * meta.fps))
    if (frame !== shown) {
      pose(frame)
      seek.value = String(frame)
      at('time').textContent = `${(frame / meta.fps).toFixed(1)} s`
      meta.shots.forEach((s, i) => blocks[i].classList.toggle('now', frame >= s.start && frame < s.start + s.frames))
      meta.script.forEach((b, i) => lines[i].classList.toggle('now', frame >= b.start && frame < b.end))
    }
    if (freely) {
      free.controls.update()
      renderer.render(scene, free.camera)
    } else if (frame !== shown) {
      const shot = meta.shots.findLast((s) => frame >= s.start)!
      renderer.render(scene, shotCamera(shot, frame, WIDTH / HEIGHT))
    }
    shown = frame
    requestAnimationFrame(draw)
  }
  draw()
}

async function exportClips(width: number, height: number, only?: number[]) {
  const { meta, pose, renderer } = await load()
  renderer.setSize(width, height)
  for (const shot of meta.shots)
    for (const f of only ?? Array.from({ length: shot.renderFrames }, (_, i) => i)) {
      pose(shot.start + f)
      renderer.render(scene, shotCamera(shot, shot.start + f, width / height))
      const blob = await new Promise<Blob | null>((done) => renderer.domElement.toBlob(done, 'image/png'))
      const response = await fetch(`/frame/${shot.id}/${f}`, { method: 'POST', body: blob })
      if (!response.ok) throw new Error(await response.text())
    }
  await fetch('/done', { method: 'POST' })
}

const query = new URLSearchParams(location.search)
const size = query.get('export')?.split('x').map(Number)
const fail = (error: Error) => {
  if (size) return void fetch('/done', { method: 'POST', body: String(error.stack ?? error) })
  at('problem').textContent = `The film could not be shown. ${error.message}`
  at('problem').hidden = false
}
const start = size ? exportClips(size[0], size[1], query.get('frames')?.split(',').map(Number)) : play()
start.catch(fail)
