import { useEffect, useState } from 'react'
import { getHealth } from '../api/client'

type ApiStatus = 'checking' | 'connected' | 'offline'

const STATUS_TEXT: Record<ApiStatus, string> = {
  checking: 'Checking the server',
  connected: 'Server connected',
  offline: 'Server offline. Start it, then reload this page.',
}

export default function App() {
  const [status, setStatus] = useState<ApiStatus>('checking')

  useEffect(() => {
    let current = true
    getHealth().then(
      () => current && setStatus('connected'),
      () => current && setStatus('offline'),
    )
    return () => {
      current = false
    }
  }, [])

  return (
    <main>
      <h1>Shot Studio</h1>
      <p role="status">{STATUS_TEXT[status]}</p>
    </main>
  )
}
