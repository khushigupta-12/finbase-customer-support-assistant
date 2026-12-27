import { useEffect, useRef, useState } from 'react'
import { resetConversation, sendMessage } from './services/api.js'

const SUGGESTIONS = [
  { icon: '◷', label: 'Fixed deposits', question: 'What fixed-deposit tenures are available?' },
  { icon: '↗', label: 'UPI payments', question: 'What transaction limits apply to UPI payments?' },
  { icon: '▤', label: 'Credit cards', question: 'What fees or charges are listed for the credit card?' },
  { icon: '◉', label: 'Savings account', question: 'What minimum balance or account-related amount is required?' },
  { icon: '₹', label: 'Personal loans', question: 'What eligibility conditions must a personal-loan applicant meet?' },
  { icon: '⌑', label: 'Security & KYC', question: 'Which documents are accepted for KYC verification?' },
]

function makeConversationId() {
  return globalThis.crypto?.randomUUID?.() || `finbase-${Date.now()}-${Math.random().toString(36).slice(2)}`
}

function readConversationId() {
  try {
    const existing = sessionStorage.getItem('finbase-conversation-id')
    if (existing) return existing
    const id = makeConversationId()
    sessionStorage.setItem('finbase-conversation-id', id)
    return id
  } catch {
    return makeConversationId()
  }
}

function FinBaseMark({ small = false }) {
  return <span className={`brand-mark${small ? ' brand-mark--small' : ''}`} aria-hidden="true"><span>F</span></span>
}

function Message({ message }) {
  const isAssistant = message.role === 'assistant'
  return (
    <article className={`message-row ${isAssistant ? 'message-row--assistant' : 'message-row--user'}`}>
      {isAssistant && <div className="avatar"><FinBaseMark small /></div>}
      <div className="message-content">
        <div className="message-meta">
          <span>{isAssistant ? 'FinBase assistant' : 'You'}</span>
          {isAssistant && !message.error && message.grounded && <span className="grounded-badge"><i /> Grounded answer</span>}
        </div>
        <div className={`message-bubble${message.error ? ' message-bubble--error' : ''}`}>
          <p>{message.text}</p>
        </div>
        {!!message.sources?.length && (
          <div className="source-list" aria-label="Answer sources">
            <span className="source-label">Sources</span>
            {message.sources.map((source, index) => (
              <div className="source-card" key={`${source.document}-${source.page}-${index}`}>
                <span className="source-file-icon" aria-hidden="true">▤</span>
                <span className="source-details">
                  <strong>{source.section || 'Product information'}</strong>
                  <small>{source.document} · Page {source.page}</small>
                </span>
                <span className="source-arrow" aria-hidden="true">↗</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </article>
  )
}

export default function App() {
  const [conversationId, setConversationId] = useState(readConversationId)
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      text: 'Hi, I’m your FinBase support assistant. Ask me about our products and services — I’ll keep answers clear and grounded in our official documents.',
      sources: [],
      grounded: true,
    },
  ])
  const [question, setQuestion] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [errorNotice, setErrorNotice] = useState('')
  const endRef = useRef(null)
  const inputRef = useRef(null)

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' })
  }, [messages, isLoading])

  async function submitQuestion(value = question) {
    const text = value.trim()
    if (!text || isLoading) return
    setQuestion('')
    setErrorNotice('')
    setMessages((current) => [...current, { role: 'user', text }])
    setIsLoading(true)
    try {
      const result = await sendMessage(text, conversationId)
      setMessages((current) => [
        ...current,
        {
          role: 'assistant',
          text: result.answer,
          sources: result.sources || [],
          grounded: Boolean(result.grounded),
        },
      ])
    } catch (error) {
      const friendly = error.message || 'Something went wrong. Please try again.'
      setErrorNotice(friendly)
      setMessages((current) => [...current, { role: 'assistant', text: friendly, sources: [], error: true }])
    } finally {
      setIsLoading(false)
      inputRef.current?.focus()
    }
  }

  async function startNewChat() {
    const nextId = makeConversationId()
    try { await resetConversation(conversationId) } catch { /* A fresh ID still isolates the next chat. */ }
    try { sessionStorage.setItem('finbase-conversation-id', nextId) } catch { /* Session storage may be unavailable. */ }
    setConversationId(nextId)
    setMessages([
      {
        role: 'assistant',
        text: 'A fresh conversation is ready. What can I help you with?',
        sources: [],
        grounded: true,
      },
    ])
    setQuestion('')
    setErrorNotice('')
    inputRef.current?.focus()
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <a className="brand" href="#home" aria-label="FinBase home">
          <FinBaseMark />
          <span>finbase<span className="brand-period">.</span></span>
        </a>
        <div className="sidebar-rule" />
        <div className="workspace-label">YOUR ASSISTANT</div>
        <button className="new-chat-button" type="button" onClick={startNewChat}>
          <span>＋</span> New conversation
        </button>
        <div className="sidebar-section-label">EXPLORE TOPICS</div>
        <nav className="topic-nav" aria-label="Product topics">
          {SUGGESTIONS.map((item) => (
            <button key={item.label} type="button" onClick={() => submitQuestion(item.question)}>
              <span className="topic-icon">{item.icon}</span>
              {item.label}
            </button>
          ))}
        </nav>
        <div className="sidebar-spacer" />
        <div className="privacy-card">
          <span className="privacy-icon">✳</span>
          <strong>Answers with context</strong>
          <p>Responses are grounded in FinBase product documents, with sources shown when available.</p>
        </div>
        <div className="profile-row">
          <div className="profile-avatar">F</div>
          <div>
            <strong>FinBase Support</strong>
            <small>Digital assistant</small>
          </div>
          <span className="profile-dot" aria-label="Online" />
        </div>
      </aside>

      <main className="main-panel" id="home">
        <header className="topbar">
          <div className="breadcrumb">
            <span>Support</span>
            <span className="crumb-slash">/</span>
            <strong>AI assistant</strong>
          </div>
          <div className="topbar-right">
            <span className="secure-label"><span>◇</span> Secure session</span>
            <button className="reset-button" type="button" onClick={startNewChat}>
              <span>↻</span> Reset chat
            </button>
          </div>
        </header>

        <section className="chat-layout" aria-label="Customer support chat">
          <div className="chat-heading">
            <div className="eyebrow"><span className="status-dot" /> FINBASE CUSTOMER CARE</div>
            <h1>Support, made <em>clear.</em></h1>
            <p>Ask a question about your FinBase products. Get a clear answer, with the source to back it up.</p>
          </div>

          {messages.length === 1 && (
            <div className="suggestion-section">
              <div className="suggestion-heading">
                <span>Popular topics</span>
                <span className="suggestion-hint">Choose one to get started</span>
              </div>
              <div className="suggestion-grid">
                {SUGGESTIONS.map((item) => (
                  <button className="suggestion-card" key={item.label} type="button" onClick={() => submitQuestion(item.question)}>
                    <span className="suggestion-icon">{item.icon}</span>
                    <span className="suggestion-title">{item.label}</span>
                    <span className="suggestion-arrow">↗</span>
                  </button>
                ))}
              </div>
            </div>
          )}

          <div className="messages" aria-live="polite" aria-relevant="additions text">
            {messages.map((message, index) => (
              <Message key={`${index}-${message.role}`} message={message} />
            ))}
            {isLoading && (
              <div className="message-row message-row--assistant">
                <div className="avatar"><FinBaseMark small /></div>
                <div className="message-content">
                  <div className="message-meta">
                    <span>FinBase assistant</span>
                    <span className="thinking-label">Checking product documents</span>
                  </div>
                  <div className="typing-bubble"><span /><span /><span /></div>
                </div>
              </div>
            )}
            <div ref={endRef} />
          </div>

          <form
            className="composer"
            onSubmit={(event) => {
              event.preventDefault()
              submitQuestion()
            }}
          >
            <label className="sr-only" htmlFor="question-input">Ask FinBase a question</label>
            <textarea
              id="question-input"
              ref={inputRef}
              rows="1"
              maxLength="4000"
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === 'Enter' && !event.shiftKey) {
                  event.preventDefault()
                  submitQuestion()
                }
              }}
              placeholder="Ask anything about FinBase..."
              disabled={isLoading}
            />
            <div className="composer-footer">
              <span className="composer-note">Answers are based on available product documents.</span>
              <button className="send-button" type="submit" disabled={!question.trim() || isLoading} aria-label="Send message">
                {isLoading ? <span className="send-spinner" /> : <span>↑</span>}
              </button>
            </div>
          </form>
          <div className="legal-note"><span>◈</span> FinBase assistant can make mistakes. This is not financial advice.</div>
          {errorNotice && <div className="sr-only" role="status">{errorNotice}</div>}
        </section>
        <footer className="main-footer">
          <span>© 2026 FinBase Financial</span>
          <span><i /> Your session is private</span>
          <a href="mailto:support@finbase.example">Need more help?</a>
        </footer>
      </main>
    </div>
  )
}