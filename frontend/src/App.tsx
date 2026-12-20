import { useEffect, useRef, useState } from "react";
import { ArrowUp, ChevronDown, Code2, FilePlus2, Menu, MessageSquare, Plus, Settings2, Sparkles, Wrench } from "lucide-react";

type Conversation = { id: string; title: string; created_at: string };
type Message = { id: string; role: "user" | "assistant"; content: string };

const API = import.meta.env.VITE_API_URL ?? "";

export default function App() {
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [activeId, setActiveId] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [prompt, setPrompt] = useState("");
  const [busy, setBusy] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const bottomRef = useRef<HTMLDivElement>(null);

  async function loadConversations() {
    const response = await fetch(`${API}/api/conversations`);
    if (response.ok) setConversations(await response.json());
  }

  async function openConversation(id: string) {
    setActiveId(id);
    const response = await fetch(`${API}/api/conversations/${id}/messages`);
    if (response.ok) setMessages(await response.json());
  }

  async function createConversation() {
    const response = await fetch(`${API}/api/conversations`, {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ title: "New conversation" })
    });
    if (!response.ok) return;
    const conversation: Conversation = await response.json();
    setConversations((items) => [conversation, ...items]);
    setActiveId(conversation.id);
    setMessages([]);
  }

  async function sendMessage() {
    const content = prompt.trim();
    if (!content || busy) return;
    let id = activeId;
    if (!id) {
      const response = await fetch(`${API}/api/conversations`, {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ title: content.slice(0, 60) })
      });
      if (!response.ok) return;
      const conversation: Conversation = await response.json();
      id = conversation.id;
      setActiveId(id);
      setConversations((items) => [conversation, ...items]);
    }
    setPrompt("");
    setBusy(true);
    setMessages((items) => [...items, { id: crypto.randomUUID(), role: "user", content }, { id: "streaming", role: "assistant", content: "" }]);
    try {
      const response = await fetch(`${API}/api/conversations/${id}/chat`, {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ content })
      });
      if (!response.ok || !response.body) throw new Error("Unable to reach the AI service.");
      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const events = buffer.split("\n\n");
        buffer = events.pop() ?? "";
        for (const event of events) {
          const line = event.split("\n").find((part) => part.startsWith("data: "));
          if (!line) continue;
          const data = JSON.parse(line.slice(6));
          if (data.type === "delta") setMessages((items) => items.map((message) => message.id === "streaming" ? { ...message, content: message.content + data.content } : message));
          if (data.type === "error") setMessages((items) => items.map((message) => message.id === "streaming" ? { ...message, content: data.message } : message));
        }
      }
      await loadConversations();
    } catch (error) {
      setMessages((items) => items.map((message) => message.id === "streaming" ? { ...message, content: error instanceof Error ? error.message : "Something went wrong." } : message));
    } finally {
      setBusy(false);
      bottomRef.current?.scrollIntoView({ behavior: "smooth" });
    }
  }

  useEffect(() => { void loadConversations(); }, []);
  useEffect(() => { bottomRef.current?.scrollIntoView({ behavior: "smooth" }); }, [messages]);

  return <div className="app-shell">
    <aside className={`sidebar ${sidebarOpen ? "open" : "closed"}`}>
      <div className="brand"><div className="brand-mark"><Sparkles size={18}/></div><span>ai-coder</span><button className="icon-button mobile-only" onClick={() => setSidebarOpen(false)}><Menu size={18}/></button></div>
      <button className="new-chat" onClick={() => void createConversation()}><Plus size={17}/> New chat <span>⌘ K</span></button>
      <div className="nav-label">WORKSPACE</div>
      <button className="nav-item active"><MessageSquare size={16}/> Chats</button>
      <button className="nav-item"><Code2 size={16}/> Projects <span className="soon">Soon</span></button>
      <button className="nav-item"><Wrench size={16}/> Tools & skills <span className="soon">Soon</span></button>
      <div className="nav-label history-label">RECENT</div>
      <div className="history-list">{conversations.map((conversation) => <button key={conversation.id} className={`history-item ${activeId === conversation.id ? "selected" : ""}`} onClick={() => void openConversation(conversation.id)}><MessageSquare size={14}/><span>{conversation.title}</span></button>)}</div>
      <div className="sidebar-bottom"><button className="nav-item"><Settings2 size={16}/> Settings</button><div className="profile"><div className="avatar">A</div><div><strong>AI-Coder</strong><small>Personal workspace</small></div><ChevronDown size={15}/></div></div>
    </aside>
    <main className="main-panel">
      <header className="topbar"><button className="icon-button" onClick={() => setSidebarOpen(!sidebarOpen)}><Menu size={18}/></button><div className="model-select">AI-Coder <ChevronDown size={14}/></div><div className="topbar-spacer"/><span className="status-dot"/> <span className="topbar-status">Prototype</span></header>
      <section className="conversation">
        {messages.length === 0 ? <div className="welcome"><div className="welcome-icon"><Sparkles size={23}/></div><p className="eyebrow">YOUR AI WORKSPACE</p><h1>What are we<br/><em>building today?</em></h1><p className="welcome-copy">Think it through. Build it right. Ship with confidence.</p><div className="suggestions"><button onClick={() => setPrompt("Help me understand this codebase and map its architecture.")}><Code2 size={17}/><span><b>Explore a codebase</b><small>Understand structure and architecture</small></span></button><button onClick={() => setPrompt("Help me design and implement a feature with tests.")}><FilePlus2 size={17}/><span><b>Build a feature</b><small>Plan, implement, and verify</small></span></button></div></div> : <div className="message-list">{messages.map((message) => <article key={message.id} className={`message ${message.role}`}><div className="message-avatar">{message.role === "assistant" ? <Sparkles size={16}/> : "A"}</div><div className="message-body"><div className="message-role">{message.role === "assistant" ? "AI-Coder" : "You"}</div><div className="message-content">{message.content || (busy ? <span className="thinking">Thinking<span>.</span><span>.</span><span>.</span></span> : "")}</div></div></article>)}<div ref={bottomRef}/></div>}
      </section>
      <div className="composer-wrap"><div className="composer"><textarea value={prompt} onChange={(event) => setPrompt(event.target.value)} onKeyDown={(event) => { if (event.key === "Enter" && !event.shiftKey) { event.preventDefault(); void sendMessage(); } }} placeholder="Message AI-Coder..." rows={2}/><div className="composer-footer"><div className="composer-tools"><button title="Attachments (coming soon)"><Plus size={17}/></button><span className="tool-divider"/><span className="mode-label"> <Sparkles size={13}/> Standard</span></div><button className="send-button" onClick={() => void sendMessage()} disabled={!prompt.trim() || busy} aria-label="Send message"><ArrowUp size={18}/></button></div></div><p className="disclaimer">AI-Coder can make mistakes. Verify important changes before shipping.</p></div>
    </main>
  </div>;
}
