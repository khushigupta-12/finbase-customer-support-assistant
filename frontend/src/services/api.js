const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000').replace(/\/$/, '')

export async function sendMessage(question, conversationId) {
  const controller = new AbortController()
  const timeout = window.setTimeout(() => controller.abort(), 120_000)
  try {
    const response = await fetch(`${API_BASE_URL}/api/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question, conversation_id: conversationId }),
      signal: controller.signal,
    })
    const body = await response.json().catch(() => ({}))
    if (!response.ok) {
      const detail = typeof body.detail === 'string' ? body.detail : 'The assistant is unavailable right now.'
      throw new Error(detail)
    }
    return body
  } catch (error) {
    if (error.name === 'AbortError') throw new Error('The request took too long. Please try again.')
    if (error instanceof TypeError) throw new Error('Could not reach FinBase support. Check the API URL and your connection.')
    throw error
  } finally {
    window.clearTimeout(timeout)
  }
}

export async function resetConversation(conversationId) {
  const response = await fetch(`${API_BASE_URL}/api/chat/${encodeURIComponent(conversationId)}`, { method: 'DELETE' })
  if (!response.ok) throw new Error('Could not reset the conversation on the server.')
}
