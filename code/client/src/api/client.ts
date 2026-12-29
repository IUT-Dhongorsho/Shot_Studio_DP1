import type { components } from './schema'

export type Health = components['schemas']['Health']

export async function getHealth(): Promise<Health> {
  const response = await fetch('/api/v1/health')
  if (!response.ok) throw new Error(`The API answered ${response.status}`)
  return response.json() as Promise<Health>
}
