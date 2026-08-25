import React, { useState } from "react";

export default function ChatPanel({ messages, onSend, sending, providerBadge }) {
  const [input, setInput] = useState("");
  const [mode, setMode] = useState("chat");

  const submit = (e) => {
    e.preventDefault();
    if (!input.trim() || sending) return;
    onSend(input.trim(), mode);
    setInput("");
  };

  return (
    <div className="chat-panel">
      <div className="chat-panel__header">
        <h2>Lenny Growth Assistant</h2>
        <span className="chat-panel__provider-badge" title="Active LLM provider/model">
          {providerBadge}
        </span>
      </div>

      <div className="chat-panel__thread" aria-live="polite">
        {messages.length === 0 && (
          <div className="chat-panel__empty">
            <p>Ask a product or growth question grounded in Lenny's transcripts.</p>
            <ul>
              <li>"What does Lenny's guests say about pricing experiments?"</li>
              <li>"Draft a Ship 30/30 essay on onboarding activation."</li>
            </ul>
          </div>
        )}
        {messages.map((m) => (
          <div key={m.id} className={`chat-message chat-message--${m.role}`}>
            <div className="chat-message__content">{m.content}</div>
            {m.role === "assistant" && m.citations?.length > 0 && (
              <div className="chat-message__citations">
                {m.citations.map((c, i) => (
                  <span key={i} className="citation-chip" title={`similarity ${c.similarity}`}>
                    {c.episode_title}
                  </span>
                ))}
              </div>
            )}
            {m.role === "assistant" && (!m.citations || m.citations.length === 0) && (
              <div className="chat-message__ungrounded">
                Not directly supported by the available transcripts.
              </div>
            )}
          </div>
        ))}
        {sending && <div className="chat-message chat-message--assistant chat-message--loading">Thinking…</div>}
      </div>

      <form className="chat-panel__composer" onSubmit={submit}>
        <select value={mode} onChange={(e) => setMode(e.target.value)} aria-label="Response mode">
          <option value="chat">Chat</option>
          <option value="ship_30_30">Ship 30/30 essay</option>
        </select>
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about product & growth from Lenny's transcripts…"
          aria-label="Message"
        />
        <button type="submit" disabled={sending}>
          Send
        </button>
      </form>
    </div>
  );
}
