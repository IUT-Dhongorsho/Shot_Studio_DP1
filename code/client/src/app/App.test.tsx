import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import App from './App'

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

test('says the server is connected when the health route answers', async () => {
  vi.stubGlobal('fetch', async () => Response.json({ status: 'ok' }))
  render(<App />)
  expect(await screen.findByText('Server connected')).toBeTruthy()
})

test('says the server is offline when the request fails', async () => {
  vi.stubGlobal('fetch', async () => {
    throw new TypeError('network error')
  })
  render(<App />)
  expect(await screen.findByText(/Server offline/)).toBeTruthy()
})
