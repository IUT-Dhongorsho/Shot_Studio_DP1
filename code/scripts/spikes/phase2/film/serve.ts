/**
 * Shows the grey film in the browser, or exports its clips. Run prepare.py first.
 *   bun film/serve.ts                               play it at http://127.0.0.1:5180
 *   bun film/serve.ts --export 768x448              one mp4 for each shot, without sound
 *   bun film/serve.ts --export 768x448 --frames 0,60   only these frames of each shot, as PNG files
 */
import { mkdir, rm } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join, resolve } from 'node:path'
import { $ } from 'bun'
import page from './index.html'

const CHROME = process.env.CHROME ?? '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
const DATA = join(process.env.FILM_DATA ?? resolve(import.meta.dir, '../../../../data/phase2'), 'film')
const option = (name: string) => {
  const at = process.argv.indexOf(name)
  return at > 0 ? process.argv[at + 1] : undefined
}
const size = option('--export')
const only = option('--frames')
const work = join(tmpdir(), `shot-studio-film-${process.pid}`)
const finished = Promise.withResolvers<void>()

const server = Bun.serve({
  hostname: '127.0.0.1',
  port: size ? 0 : 5180,
  routes: {
    '/': page,
    '/data/:file': (request) => new Response(Bun.file(join(DATA, 'scene', request.params.file))),
    '/voice/:file': (request) => sound(request, join(DATA, 'voice', request.params.file)),
    '/frame/:shot/:frame': {
      POST: async (request) => {
        const { shot, frame } = request.params
        await Bun.write(join(work, shot, `${frame.padStart(4, '0')}.png`), await request.arrayBuffer())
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

/** Browsers can only jump inside a sound when the server answers range requests. */
function sound(request: Request, path: string) {
  const file = Bun.file(path)
  const range = request.headers.get('range')?.match(/^bytes=(\d+)-(\d*)$/)
  if (!range) return new Response(file, { headers: { 'accept-ranges': 'bytes' } })
  const from = Number(range[1])
  const to = Math.min(range[2] ? Number(range[2]) : file.size - 1, file.size - 1)
  if (from > to) return new Response(null, { status: 416, headers: { 'content-range': `bytes */${file.size}` } })
  const headers = { 'accept-ranges': 'bytes', 'content-range': `bytes ${from}-${to}/${file.size}` }
  return new Response(file.slice(from, to + 1), { status: 206, headers })
}

async function exportClips(size: string) {
  if (!/^\d+x\d+$/.test(size)) throw new Error('Give the size as 768x448')
  const query = new URLSearchParams({ export: size, ...(only ? { frames: only } : {}) })
  const chrome = Bun.spawn(
    [CHROME, '--headless=new', '--use-angle=metal', '--no-first-run', `--user-data-dir=${join(work, 'chrome')}`,
      `${server.url}?${query}`],
    { stdout: 'ignore', stderr: 'ignore' },
  )
  const timer = setTimeout(() => finished.reject(new Error('Timed out')), 280_000)
  try {
    await finished.promise
    const { shots } = await Bun.file(join(DATA, 'scene/scene.json')).json()
    for (const { id, renderFrames } of shots) {
      const out = join(DATA, only ? 'check' : `clips/${id}/${size}`)
      await mkdir(out, { recursive: true })
      if (only) {
        for (const f of only.split(','))
          await Bun.write(join(out, `${id}_${f}.png`), Bun.file(join(work, id, `${f.padStart(4, '0')}.png`)))
        continue
      }
      await $`ffmpeg -y -loglevel error -framerate 24 -i ${join(work, id)}/%04d.png -c:v libx264 -crf 10 -preset slow -pix_fmt yuv420p ${out}/grey.mp4`
      await Bun.write(join(out, 'first.png'), Bun.file(join(work, id, '0000.png')))
      console.log(`${id}: ${renderFrames} frames`)
    }
  } finally {
    clearTimeout(timer)
    chrome.kill()
    await chrome.exited
    server.stop(true)
    await rm(work, { recursive: true, force: true })
  }
}

if (size) await exportClips(size)
else console.log(`The grey film is at ${server.url}`)
