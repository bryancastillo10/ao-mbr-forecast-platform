import { apiRequest } from '@/lib/api/client'

export type ConnectionResponse = {
  connection_id: string
  engine: 'sqlserver' | 'sqlite'
  status: 'connected'
  checks: { database_access: 'passed'; source_read: 'passed' }
}

export function decodeConnection(data: unknown): ConnectionResponse {
  if (typeof data !== 'object' || data === null ||
    !('connection_id' in data) || typeof data.connection_id !== 'string' ||
    !('engine' in data) || (data.engine !== 'sqlserver' && data.engine !== 'sqlite') ||
    !('status' in data) || data.status !== 'connected' ||
    !('checks' in data) || typeof data.checks !== 'object' || data.checks === null ||
    !('database_access' in data.checks) || data.checks.database_access !== 'passed' ||
    !('source_read' in data.checks) || data.checks.source_read !== 'passed') {
    throw new Error('Invalid connection response')
  }
  return {
    connection_id: data.connection_id,
    engine: data.engine,
    status: data.status,
    checks: { database_access: data.checks.database_access, source_read: data.checks.source_read },
  }
}

export function testConnection(connectionId: string) {
  return apiRequest('/api/v1/connections', decodeConnection, {
    method: 'POST',
    json: connectionId ? { connection_id: connectionId } : {},
  })
}
