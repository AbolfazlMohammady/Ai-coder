import { useCallback, useEffect, useRef, useState } from "react";
import {
  ArrowDown, ArrowUp, Check, ChevronDown, ChevronLeft, ChevronRight, CircleHelp,
  Code2, Command, FileText, FolderKanban, Menu, MessageSquare, MoreHorizontal,
  Paperclip, Plus, Search, Settings2, ShieldCheck, Sparkles, SquarePen, WandSparkles,
  X, Zap
} from "lucide-react";

type Conversation = { id: string; title: string; created_at: string };
type Message = { id: string; role: "user" | "assistant"; content: string };
type ActiveModel = {
  backend?: string;
  model?: string;
  base_url?: string;
  healthy?: boolean;
  deployment?: string;
};

const API = import.meta.env.VITE_API_URL ?? "";

function formatModelName(model?: string) {
  if (!model) return "Model not configured";
  return model.split("/").pop()?.replace(/[-_]/g, " ") ?? model;
}

export default function App() {
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [activeId, setActiveId] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [prompt, setPrompt] = useState("");
  const [busy, setBusy] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [model, setModel] = useState<ActiveModel | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [chatError, setChatError] = useState<string | null>(null);
  const [showSearch, setShowSearch] = useState(false);
  const [search, setSearch] = useState("");
  const [showModelInfo, setShowModelInfo] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const loadConversations = useCallback(async () => {
    try {
      const response = await fetch(`${API}/api/conversations`);
      if (!response.ok) throw new Error("Could not load conversation history.");
      setConversations(await response.json() as Conversation[]);
      setLoadError(null);
    } catch (error) {
      setLoadError(error instanceof Error ? error.message : "The API is unavailable.");
    }
  }, []);

  const loadModel = useCallback(async () => {
    try {
      const response = await fetch(`${API}/api/models/active`);
      if (!response.ok) throw new Error("Model status is unavailable.");
      setModel(await response.json() as ActiveModel);
    } catch {
      setModel(null);
    }
  }, []);

  async function openConversation(id: string) {
    setActiveId(id);
    setChatError(null);
    try {
      const response = await fetch(`${API}/api/conversations/${id}/messages`);
      if (!response.ok) throw new Error("Could not open this conversation.");
      setMessages(await response.json() as Message[]);
      if (window.matchMedia("(max-width: 760px)").matches) setSidebarOpen(false);
    } catch (error) {
      setChatError(error instanceof Error ? error.message : "Could not load messages.");
    }
  }

  async function createConversation() {
    try {
      const response = await fetch(`${API}/api/conversations`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title: "New conversation" })
      });
      if (!response.ok) throw new Error("Could not create a conversation.");
      const conversation = await response.json() as Conversation;
      setConversations((items) => [conversation, ...items]);
      setActiveId(conversation.id);
      setMessages([]);
      setChatError(null);
      setPrompt("");
      setSidebarOpen(false);
      textareaRef.current?.focus();
    } catch (error) {
      setChatError(error instanceof Error ? error.message : "Could not create a conversation.");
    }
  }

  async function sendMessage() {
    const content = prompt.trim();
    if (!content || busy) return;

    let id = activeId;
    if (!id) {
      try {
        const response = await fetch(`${API}/api/conversations`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ title: content.slice(0, 60) })
        });
        if (!response.ok) throw new Error("Could not create a conversation.");
        const conversation = await response.json() as Conversation;
        id = conversation.id;
        setActiveId(id);
        setConversations((items) => [conversation, ...items]);
      } catch (error) {
        setChatError(error instanceof Error ? error.message : "Could not start a conversation.");
        return;
      }
    }

    setPrompt("");
    setBusy(true);
    setChatError(null);
    const streamingId = crypto.randomUUID();
    setMessages((items) => [
      ...items,
      { id: crypto.randomUUID(), role: "user", content },
      { id: streamingId, role: "assistant", content: "" }
    ]);

    try {
      const response = await fetch(`${API}/api/conversations/${id}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ content })
      });
      if (!response.ok || !response.body) {
        const detail = await response.text().catch(() => "");
        throw new Error(detail || "Unable to reach the AI service.");
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      let streamFailure: string | null = null;

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const events = buffer.split("\n\n");
        buffer = events.pop() ?? "";

        for (const event of events) {
          const line = event.split("\n").find((part) => part.startsWith("data: "));
          if (!line) continue;
          let data: { type?: string; content?: string; message?: string };
          try {
            data = JSON.parse(line.slice(6)) as typeof data;
          } catch {
            continue;
          }

          if (data.type === "delta" && typeof data.content === "string") {
            setMessages((items) => items.map((message) =>
              message.id === streamingId
                ? { ...message, content: message.content + data.content }
                : message
            ));
          } else if (data.type === "error") {
            streamFailure = data.message ?? "The model provider request failed.";
          }
        }
      }

      if (streamFailure) {
        setChatError(streamFailure);
        setMessages((items) => items.filter((message) => message.id !== streamingId || message.content.length > 0));
      }
      await loadConversations();
    } catch (error) {
      setChatError(error instanceof Error ? error.message : "Something went wrong.");
      setMessages((items) => items.filter((message) => message.id !== streamingId || message.content.length > 0));
    } finally {
      setBusy(false);
      requestAnimationFrame(() => bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "end" }));
    }
  }

  useEffect(() => {
    void loadConversations();
    void loadModel();
  }, [loadConversations, loadModel]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages]);

  useEffect(() => {
    function handleKeyDown(event: KeyboardEvent) {
      const isMac = navigator.platform.toLowerCase().includes("mac");
      if ((isMac ? event.metaKey : event.ctrlKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        setShowSearch(true);
      }
      if (event.key === "Escape") {
        setShowSearch(false);
        setShowModelInfo(false);
      }
    }
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, []);

  const filteredConversations = conversations.filter((conversation) =>
    conversation.title.toLowerCase().includes(search.toLowerCase())
  );
  const modelLabel = model?.model ? formatModelName(model.model) : "Model unavailable";

  return (
    <div className="app-shell">
      {sidebarOpen && <button className="sidebar-backdrop" aria-label="Close navigation" onClick={() => setSidebarOpen(false)} />}
      <aside className={`sidebar ${sidebarOpen ? "open" : "closed"}`} aria-label="Main navigation">
        <div className="sidebar-top">
          <a className="brand" href="/" aria-label="AI-Coder home">
            <span className="brand-mark"><Sparkles size={17} strokeWidth={2.2} /></span>
            <span className="brand-name">ai-coder</span>
          </a>
          <button className="icon-button sidebar-collapse" onClick={() => setSidebarOpen(false)} aria-label="Collapse sidebar">
            <PanelCollapseIcon />
          </button>
        </div>

        <button className="new-chat" onClick={() => void createConversation()}>
          <SquarePen size={16} />
          <span>New chat</span>
          <kbd>⌘ K</kbd>
        </button>

        <button className={`search-trigger ${showSearch ? "active" : ""}`} onClick={() => setShowSearch(true)}>
          <Search size={15} /><span>Search conversations</span><kbd>⌘ K</kbd>
        </button>

        <div className="nav-section">
          <p className="nav-label">WORKSPACE</p>
          <button className="nav-item active" aria-current="page"><MessageSquare size={16} /><span>Chats</span></button>
          <button className="nav-item disabled-nav" disabled title="Projects are not available yet">
            <FolderKanban size={16} /><span>Projects</span><span className="soon">Planned</span>
          </button>
          <button className="nav-item disabled-nav" disabled title="Skills and tools registry is not available yet">
            <WandSparkles size={16} /><span>Skills & tools</span><span className="soon">Planned</span>
          </button>
        </div>

        <div className="history-section">
          <div className="history-heading"><p className="nav-label">RECENT</p><span>{conversations.length}</span></div>
          {loadError && <p className="inline-error">{loadError}</p>}
          <div className="history-list">
            {filteredConversations.map((conversation) => (
              <button key={conversation.id} className={`history-item ${activeId === conversation.id ? "selected" : ""}`} onClick={() => void openConversation(conversation.id)}>
                <MessageSquare size={14} /><span>{conversation.title || "New conversation"}</span>
              </button>
            ))}
            {!loadError && filteredConversations.length === 0 && (
              <p className="history-empty">{search ? "No matching conversations" : "Your conversations will appear here"}</p>
            )}
          </div>
        </div>

        <div className="sidebar-bottom">
          <div className="sidebar-footnote"><ShieldCheck size={14} /><span>Self-hosted workspace</span></div>
          <button className="nav-item disabled-nav" disabled title="Settings are not implemented yet"><Settings2 size={16} /><span>Settings</span><span className="soon">Planned</span></button>
          <div className="profile">
            <div className="avatar">A</div>
            <div className="profile-copy"><strong>AI-Coder</strong><small>Personal workspace</small></div>
            <MoreHorizontal size={17} className="profile-more" />
          </div>
        </div>
      </aside>

      {showSearch && (
        <div className="modal-backdrop" role="presentation" onMouseDown={(event) => {
          if (event.target === event.currentTarget) setShowSearch(false);
        }}>
          <section className="search-dialog" role="dialog" aria-modal="true" aria-label="Search conversations">
            <div className="search-input-wrap"><Search size={17} /><input autoFocus value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search conversations..." /><kbd>ESC</kbd><button className="icon-button" onClick={() => setShowSearch(false)} aria-label="Close search"><X size={16} /></button></div>
            <div className="search-results">
              {filteredConversations.map((conversation) => (
                <button key={conversation.id} className="search-result" onClick={() => { void openConversation(conversation.id); setShowSearch(false); }}>
                  <MessageSquare size={15} /><span>{conversation.title}</span><ChevronRight size={14} />
                </button>
              ))}
              {filteredConversations.length === 0 && <p className="search-empty">No conversations found.</p>}
            </div>
          </section>
        </div>
      )}

      <main className="main-panel">
        <header className="topbar">
          <div className="topbar-left">
            <button className="icon-button mobile-menu" onClick={() => setSidebarOpen(true)} aria-label="Open navigation"><Menu size={18} /></button>
            {!sidebarOpen && <button className="icon-button desktop-menu" onClick={() => setSidebarOpen(true)} aria-label="Open sidebar"><Menu size={18} /></button>}
            <div className="model-control-wrap">
              <button className="model-select" onClick={() => setShowModelInfo((value) => !value)} aria-expanded={showModelInfo}>
                <span>{modelLabel}</span><ChevronDown size={14} />
              </button>
              {showModelInfo && (
                <div className="model-popover">
                  <div className="model-popover-title">Active inference profile</div>
                  <strong>{model?.model ?? "No model reported"}</strong>
                  <div className="model-meta-row"><span>Engine</span><span>{model?.backend ?? "Unknown"}</span></div>
                  <div className="model-meta-row"><span>Deployment</span><span>{model?.deployment ?? "Unknown"}</span></div>
                  <div className="model-meta-row"><span>Endpoint health</span><span className={model?.healthy ? "health-good" : "health-bad"}>{model?.healthy ? "Connected" : "Unavailable"}</span></div>
                  <p>Model switching is not exposed by the current API.</p>
                </div>
              )}
            </div>
          </div>
          <div className="topbar-right">
            <span className={`connection-status ${model?.healthy ? "online" : "offline"}`}><i />{model?.healthy ? "Connected" : "Not connected"}</span>
            <span className="topbar-divider" />
            <span className="privacy-label"><ShieldCheck size={14} /> Private workspace</span>
          </div>
        </header>

        <section className={`conversation ${messages.length === 0 ? "empty-conversation" : ""}`}>
          {messages.length === 0 ? (
            <div className="welcome">
              <div className="welcome-mark"><Sparkles size={19} /></div>
              <p className="eyebrow">YOUR SELF-HOSTED AI WORKSPACE</p>
              <h1>What would you<br /><em>like to work on?</em></h1>
              <p className="welcome-copy">A thoughtful space to explore ideas, solve problems and build things.</p>
              <div className="suggestions">
                <button onClick={() => setPrompt("Help me understand this codebase and map its architecture.")}>
                  <span className="suggestion-icon"><Code2 size={17} /></span>
                  <span className="suggestion-copy"><b>Explore a codebase</b><small>Understand structure and architecture</small></span><ChevronRight size={15} className="suggestion-arrow" />
                </button>
                <button onClick={() => setPrompt("Help me design and implement a feature with tests.")}>
                  <span className="suggestion-icon"><Zap size={17} /></span>
                  <span className="suggestion-copy"><b>Build a feature</b><small>Plan, implement and verify changes</small></span><ChevronRight size={15} className="suggestion-arrow" />
                </button>
              </div>
            </div>
          ) : (
            <div className="message-list">
              {messages.map((message) => (
                <article key={message.id} className={`message ${message.role}`}>
                  <div className={`message-avatar ${message.role === "assistant" ? "assistant-avatar" : ""}`}>{message.role === "assistant" ? <Sparkles size={15} /> : "A"}</div>
                  <div className="message-body">
                    <div className="message-role">{message.role === "assistant" ? "AI-Coder" : "You"}</div>
                    <div className="message-content">{message.content || (busy && message.role === "assistant" ? <span className="thinking">Thinking<span>.</span><span>.</span><span>.</span></span> : "")}</div>
                  </div>
                </article>
              ))}
              <div ref={bottomRef} />
            </div>
          )}
        </section>

        <div className="composer-wrap">
          {chatError && <div className="chat-error" role="alert"><CircleHelp size={15} /><span>{chatError}</span><button onClick={() => setChatError(null)} aria-label="Dismiss error"><X size={14} /></button></div>}
          <div className="composer">
            <textarea
              ref={textareaRef}
              value={prompt}
              onChange={(event) => setPrompt(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
                  event.preventDefault();
                  void sendMessage();
                }
              }}
              placeholder="Message AI-Coder..."
              rows={2}
              aria-label="Message AI-Coder"
            />
            <div className="composer-footer">
              <div className="composer-tools">
                <button className="attachment-button" disabled title="File uploads are not implemented yet"><Plus size={17} /><span>Attach</span></button>
                <span className="tool-divider" />
                <span className="mode-indicator"><Sparkles size={13} /> Chat <span className="mode-note">· Agent mode planned</span></span>
              </div>
              <div className="composer-actions">
                <span className="enter-hint">Enter to send · Shift + Enter for newline</span>
                <button className="send-button" onClick={() => void sendMessage()} disabled={!prompt.trim() || busy || !model?.healthy} aria-label="Send message" title={!model?.healthy ? "Model endpoint is not healthy" : "Send message"}>
                  <ArrowUp size={17} />
                </button>
              </div>
            </div>
          </div>
          <p className="disclaimer">AI responses can be inaccurate. Review important output before using it.</p>
        </div>
      </main>
    </div>
  );
}

function PanelCollapseIcon() {
  return <ChevronLeft size={17} />;
}
