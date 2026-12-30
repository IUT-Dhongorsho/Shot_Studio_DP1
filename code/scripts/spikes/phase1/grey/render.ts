/**
 * Renders the grey clips: serves scene.ts to headless Chrome, receives PNG frames, runs ffmpeg.
 *   bun run clips                 all frames, then mp4 files
 *   bun run clips --frames 0,60   only these frames, as PNG files, to check the look
 *   bun run clips --shot sh3_speaking --width 768   only this shot, at this size
 * GREY_DATA is the folder with scene/ (read) and grey/ (written).
 */
import { mkdir, rm } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join, resolve } from 'node:path'
import { $ } from 'bun'
import page from './index.html'
import config from './shots.json'

const CHROME = process.env.CHROME ?? '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
const DATA = process.env.GREY_DATA ?? resolve(import.meta.dir, '../../../../data/phase1')
const OUT = join(DATA, 'grey')
const option = (name: string) => {
  const at = process.argv.indexOf(name)
  return at > 0 ? process.argv[at + 1] : undefined
}
const only = option('--frames')
const shot = option('--shot')
const width = option('--width')
const shots = config.shots.filter((s) => !shot || s.id === shot)
const sizes = config.sizes.filter(([w]) => !width || w === Number(width))
if (!shots.length || !sizes.length) throw new Error('No such shot or width')
const query = new URLSearchParams(Object.entries({ frames: only, shot, width }).filter(([, v]) => v) as [string, string][])
const work = join(tmpdir(), `shot-studio-grey-${process.pid}`)

const finished = Promise.withResolvers<void>()
let received = 0

const server = Bun.serve({
  hostname: '127.0.0.1',
  port: 0,
  routes: {
    '/': page,
    '/data/:file': (request) => new Response(Bun.file(join(DATA, 'scene', request.params.file))),
    '/frame/:shot/:size/:frame': {
      POST: async (request) => {
        const { shot, size, frame } = request.params
        const name = `${frame.padStart(4, '0')}.png`
        await Bun.write(join(work, shot, size, name), await request.arrayBuffer())
        received += 1
        return new Response('ok')
      },
    },
    '/done': {
      POST: async (request) => {
        const problem = await request.text()
        if (problem) finished.reject(new Error(problem))
        else finished.resolve()
        return new Response('ok')
      },
    },
  },
})

const chrome = Bun.spawn(
  [CHROME, '--headless=new', '--use-angle=metal', '--no-first-run', `--user-data-dir=${join(work, 'chrome')}`,
    `${server.url}?${query}`],
  { stdout: 'ignore', stderr: 'ignore' },
)
const timer = setTimeout(() => finished.reject(new Error(`Timed out after ${received} frames`)), 280_000)
try {
  await finished.promise
  if (only) {
    await mkdir(join(DATA, 'check'), { recursive: true })
    for (const { id } of shots)
      for (const f of only.split(','))
        for (const [w, h] of sizes)
          await Bun.write(join(DATA, 'check', `${id}_${w}x${h}_${f}.png`), Bun.file(join(work, id, `${w}x${h}`, `${f.padStart(4, '0')}.png`)))
  } else {
    for (const { id } of shots)
      for (const [w, h] of sizes) {
        const frames = join(work, id, `${w}x${h}`)
        const out = join(OUT, id, `${w}x${h}`)
        await mkdir(out, { recursive: true })
        await $`ffmpeg -y -loglevel error -framerate 24 -i ${frames}/%04d.png -c:v libx264 -crf 10 -preset slow -pix_fmt yuv420p ${out}/grey.mp4`
        await Bun.write(join(out, 'first.png'), Bun.file(join(frames, '0000.png')))
      }
  }
  console.log(`${received} frames rendered`)
} finally {
  clearTimeout(timer)
  chrome.kill()
  await chrome.exited
  server.stop(true)
  await rm(work, { recursive: true, force: true })
}
