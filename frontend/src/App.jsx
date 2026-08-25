import React, { useEffect, useState } from "react";
import ChatPanel from "./components/ChatPanel.jsx";
import ArtifactViewer from "./components/ArtifactViewer.jsx";
import { api } from "./lib/api.js";

export default function App() {
  const [session, setSession] = useState(null);
  const [messages, setMessages] = useState([]);
  const [artifact, setArtifact] = useState(null);
  const [sending, setSending] = useState(false);
  const [providerBadge, setProviderBadge] = useState("connecting…");
  const [error, setError] = useState(null);

  useEffect(() => {
    (async () => {
      try {
        const cfg = await api.config();
        setProviderBadge(`${cfg.llm_provider} · ${cfg.llm_model}`);
      } catch {
        setProviderBadge("provider unknown");
      }
      try {
        const s = await api.createSession({ user_id: "demo-user" });
        setSession(s);
      } catch (e) {
        setError(e.message);
      }
    })();
  }, []);

  const handleSend = async (text, mode) => {
    if (!session) return;
    setSending(true);
    setError(null);
    const optimisticUser = { id: `tmp-${Date.now()}`, role: "user", content: text, citations: [] };
    setMessages((prev) => [...prev, optimisticUser]);
    try {
      const res = await api.chat({ session_id: session.id, message: text, mode });
      setMessages((prev) => [...prev, res.message]);
    } catch (e) {
      setError(e.message);
    } finally {
      setSending(false);
    }
  };

  const handleGenerateArtifact = async (type) => {
    if (!session) return;
    try {
      const art = await api.createArtifact({
        session_id: session.id,
        type,
        title: "Generated artifact",
        instructions: `Turn the conversation into a ${type} artifact.`,
      });
      setArtifact(art);
    } catch (e) {
      setError(e.message);
    }
  };

  return (
    <div className="app-layout">
      {error && <div className="app-error-banner">{error}</div>}
      <div className="app-layout__chat">
        <ChatPanel
          messages={messages}
          onSend={handleSend}
          sending={sending}
          providerBadge={providerBadge}
        />
        <div className="app-layout__artifact-actions">
          <button onClick={() => handleGenerateArtifact("markdown")}>Export as Markdown</button>
          <button onClick={() => handleGenerateArtifact("html")}>Export as HTML</button>
        </div>
      </div>
      <div className="app-layout__artifact">
        <ArtifactViewer artifact={artifact} />
      </div>
    </div>
  );
}
