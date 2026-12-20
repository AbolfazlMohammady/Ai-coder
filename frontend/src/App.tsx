import { useEffect, useMemo, useRef, useState } from "react";
import {
  ArrowUp, Check, ChevronDown, ChevronLeft, ChevronRight, CircleHelp, Code2,
  Menu, MessageSquare, Monitor, Moon, Search, ShieldCheck, Sparkles,
  SquarePen, Sun, X, Zap
} from "lucide-react";
import { useChatWorkspace } from "./hooks/useChatWorkspace";
import { useThemePreference } from "./hooks/useThemePreference";

const THEME_OPTIONS = [
  { value: "light", label: "Light", Icon: Sun },
  { value: "dark", label: "Dark", Icon: Moon },
  { value: "system", label: "System", Icon: Monitor }
] as const;

function formatModelName(model?: string) {
  if (!model) return "Model unavailable";
  return model.split("/").pop()?.replace(/[-_]/g, " ") ?? model;
}

export default function App() {
  const workspace = useChatWorkspace();
  const {
    preference: themePreference,
    activeTheme,
    setPreference: setThemePreference
  } = useThemePreference();
  const {
    conversations, activeId, messages, model, apiState,
    isLoadingHistory, isOpeningConversation, isSending,
    historyError, modelError, chatError, streamState,
    setChatError, refreshModel, retryConnection,
    openConversation, createConversation, sendMessage
  } = workspace;

  const [prompt, setPrompt] = useState("");
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [showSearch, setShowSearch] = useState(false);
  const [search, setSearch] = useState("");
  const [showModelInfo, setShowModelInfo] = useState(false);
  const [showThemeMenu, setShowThemeMenu] = useState(false);
  const themeMenuRef = useRef<HTMLDivElement>(null);
  const bottomRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const filteredConversations = useMemo(() => {
    const query = search.trim().toLocaleLowerCase();
    if (!query) return conversations;
    return conversations.filter((conversation) => conversation.title.toLocaleLowerCase().includes(query));
  }, [conversations, search]);

  const modelLabel = model?.mode === "mock"
    ? "DEMO MOCK"
    : model?.model
      ? formatModelName(model.model)
      : model?.label ?? "Model unavailable";
  const apiStatusLabel = apiState === "checking"
    ? "Checking API"
    : apiState === "connected"
      ? "API connected"
      : "API unavailable";
  const shortcutLabel = navigator.platform.toLowerCase().includes("mac") ? "⌘ K" : "Ctrl K";

  async function handleCreateConversation() {
    try {
      await createConversation();
      setPrompt("");
      if (window.matchMedia("(max-width: 760px)").matches) setSidebarOpen(false);
      textareaRef.current?.focus();
    } catch (error) {
      setChatError(error instanceof Error ? error.message : "Could not create a conversation.");
    }
  }

  async function handleSendMessage() {
    const content = prompt.trim();
    if (!content || isSending || !model?.healthy || apiState !== "connected") return;
    setPrompt("");
    const succeeded = await sendMessage(content);
    if (!succeeded) textareaRef.current?.focus();
  }

  async function handleOpenConversation(id: string) {
    const succeeded = await openConversation(id);
    if (succeeded && window.matchMedia("(max-width: 760px)").matches) setSidebarOpen(false);
    setShowSearch(false);
  }

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages, streamState]);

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
        setShowThemeMenu(false);
      }
    }
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, []);

  useEffect(() => {
    if (!showThemeMenu) return;
    const handlePointerDown = (event: PointerEvent) => {
      if (!themeMenuRef.current?.contains(event.target as Node)) setShowThemeMenu(false);
    };
    document.addEventListener("pointerdown", handlePointerDown);
    return () => document.removeEventListener("pointerdown", handlePointerDown);
  }, [showThemeMenu]);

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

        <button className="new-chat" onClick={() => void handleCreateConversation()}>
          <SquarePen size={16} /><span>New chat</span><kbd>{shortcutLabel}</kbd>
        </button>
        <button className="search-trigger" onClick={() => setShowSearch(true)}>
          <Search size={15} /><span>Search conversations</span><kbd>{shortcutLabel}</kbd>
        </button>

        <div className="nav-section">
          <p className="nav-label">WORKSPACE</p>
          <div className="nav-item active" aria-current="page"><MessageSquare size={16} /><span>Chats</span></div>
        </div>

        <div className="history-section">
          <div className="history-heading"><p className="nav-label">RECENT</p><span>{conversations.length}</span></div>
          {isLoadingHistory && <p className="history-state">Loading conversations…</p>}
          {historyError && (
            <div className="history-error" role="alert">
              <span>{historyError}</span>
              <button onClick={() => void retryConnection()} aria-label="Retry loading conversations">Retry</button>
            </div>
          )}
          <div className="history-list">
            {filteredConversations.map((conversation) => (
              <button
                key={conversation.id}
                className={`history-item ${activeId === conversation.id ? "selected" : ""}`}
                onClick={() => void handleOpenConversation(conversation.id)}
              >
                <MessageSquare size={14} /><span>{conversation.title || "New conversation"}</span>
              </button>
            ))}
            {!isLoadingHistory && !historyError && filteredConversations.length === 0 && (
              <p className="history-empty">{search ? "No matching conversations" : "Your conversations will appear here"}</p>
            )}
          </div>
        </div>

        <div className="sidebar-bottom">
          <div className="sidebar-footnote"><ShieldCheck size={14} /><span>Self-hosted workspace</span></div>
          <div className="profile">
            <div className="avatar">A</div>
            <div className="profile-copy"><strong>AI-Coder</strong><small>Personal workspace</small></div>
          </div>
        </div>
      </aside>

      {showSearch && (
        <div className="modal-backdrop" role="presentation" onMouseDown={(event) => {
          if (event.target === event.currentTarget) setShowSearch(false);
        }}>
          <section className="search-dialog" role="dialog" aria-modal="true" aria-label="Search conversations">
            <div className="search-input-wrap">
              <Search size={17} />
              <input autoFocus value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search conversations..." />
              <kbd>ESC</kbd>
              <button className="icon-button" onClick={() => setShowSearch(false)} aria-label="Close search"><X size={16} /></button>
            </div>
            <div className="search-results">
              {filteredConversations.map((conversation) => (
                <button key={conversation.id} className="search-result" onClick={() => void handleOpenConversation(conversation.id)}>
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
              <button
                className="model-select"
                onClick={() => setShowModelInfo((value) => !value)}
                aria-expanded={showModelInfo}
                aria-label={`Active model: ${model?.label ?? modelLabel}`}
                title={model?.label ?? modelLabel}
              >
                <span>{modelLabel}</span><ChevronDown size={14} />
              </button>
              {showModelInfo && (
                <div className="model-popover">
                  <div className="model-popover-title">Active inference profile</div>
                  <strong>{model?.mode === "mock"
                    ? model.label ?? "DEMO MOCK — NOT AN AI MODEL"
                    : model?.model ?? model?.label ?? "No model reported"}</strong>
                  {model?.mode === "mock" && (
                    <p className="demo-model-notice" role="note">
                      Deterministic demo responses. This is not a real AI model.
                    </p>
                  )}
                  <div className="model-meta-row"><span>Engine</span><span>{model?.backend ?? "Unknown"}</span></div>
                  <div className="model-meta-row"><span>Deployment</span><span>{model?.deployment ?? "Unknown"}</span></div>
                  <div className="model-meta-row"><span>Endpoint health</span><span className={model?.healthy ? "health-good" : "health-bad"}>{model?.healthy ? "Healthy" : "Unavailable"}</span></div>
                  {modelError && <p role="alert">{modelError}</p>}
                  <p>Model switching is not exposed by the current API.</p>
                  <button className="text-action" onClick={() => void refreshModel()}>Refresh model status</button>
                </div>
              )}
            </div>
          </div>
          <div className="topbar-right">
            <div className="theme-control" ref={themeMenuRef}>
              <button
                type="button"
                className="icon-button theme-toggle"
                onClick={() => setShowThemeMenu((value) => !value)}
                aria-label={`Change appearance. Current setting: ${themePreference}`}
                aria-haspopup="true"
                aria-expanded={showThemeMenu}
                title={`Appearance: ${themePreference}`}
              >
                {themePreference === "system"
                  ? <Monitor size={16} />
                  : activeTheme === "dark" ? <Moon size={16} /> : <Sun size={16} />}
              </button>
              {showThemeMenu && (
                <div className="theme-popover" aria-label="Theme preference">
                  <p className="theme-popover-title">Appearance</p>
                  <div className="theme-options" role="group" aria-label="Choose theme">
                    {THEME_OPTIONS.map(({ value, label, Icon }) => (
                      <button
                        key={value}
                        type="button"
                        className="theme-option"
                        onClick={() => {
                          setThemePreference(value);
                          setShowThemeMenu(false);
                        }}
                        aria-pressed={themePreference === value}
                      >
                        <span><Icon size={15} />{label}</span>
                        {themePreference === value && <Check size={14} />}
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </div>
            <span className={`connection-status ${apiState === "connected" ? "online" : "offline"}`}>
              <i />{apiStatusLabel}
            </span>
            <span className="topbar-divider" />
            <span className="privacy-label"><ShieldCheck size={14} /> Private workspace</span>
          </div>
        </header>

        <section className={`conversation ${messages.length === 0 ? "empty-conversation" : ""}`}>
          {apiState === "disconnected" && (
            <div className="connection-banner" role="alert">
              <CircleHelp size={15} />
              <span>Cannot reach the local AI-Coder API. Check Docker Desktop and the web/API containers.</span>
              <button onClick={() => void retryConnection()}>Retry</button>
            </div>
          )}
          {modelError && apiState !== "disconnected" && (
            <div className="connection-banner" role="status">
              <CircleHelp size={15} /><span>Model status could not be loaded.</span>
              <button onClick={() => void refreshModel()}>Retry</button>
            </div>
          )}
          {isOpeningConversation ? (
            <div className="conversation-loading" role="status">Loading conversation…</div>
          ) : messages.length === 0 ? (
            <div className="welcome">
              <div className="welcome-mark"><Sparkles size={19} /></div>
              <p className="eyebrow">YOUR SELF-HOSTED AI WORKSPACE</p>
              <h1>What would you<br /><em>like to work on?</em></h1>
              <p className="welcome-copy">A thoughtful space to explore ideas, solve problems and build things.</p>
              <div className="suggestions">
                <button onClick={() => setPrompt("Help me understand this codebase and map its architecture.")}>
                  <span className="suggestion-icon"><Code2 size={17} /></span>
                  <span className="suggestion-copy"><b>Explore a codebase</b><small>Understand structure and architecture</small></span>
                  <ChevronRight size={15} className="suggestion-arrow" />
                </button>
                <button onClick={() => setPrompt("Help me design and implement a feature with tests.")}>
                  <span className="suggestion-icon"><Zap size={17} /></span>
                  <span className="suggestion-copy"><b>Build a feature</b><small>Plan, implement and verify changes</small></span>
                  <ChevronRight size={15} className="suggestion-arrow" />
                </button>
              </div>
            </div>
          ) : (
            <div className="message-list">
              {messages.map((message) => (
                <article key={message.id} className={`message ${message.role}`}>
                  <div className={`message-avatar ${message.role === "assistant" ? "assistant-avatar" : ""}`}>
                    {message.role === "assistant" ? <Sparkles size={15} /> : "A"}
                  </div>
                  <div className="message-body">
                    <div className="message-role">{message.role === "assistant" ? "AI-Coder" : "You"}</div>
                    <div className="message-content">
                      {message.content || (isSending && message.role === "assistant" ? <span className="thinking">Thinking<span>.</span><span>.</span><span>.</span></span> : "")}
                    </div>
                  </div>
                </article>
              ))}
              {streamState === "connecting" && <p className="stream-state" role="status">Connecting to the local model…</p>}
              {streamState === "streaming" && <p className="stream-state" role="status">Receiving response…</p>}
              {streamState === "empty" && <p className="empty-response" role="status">The model returned an empty response. Try sending your message again.</p>}
              <div ref={bottomRef} />
            </div>
          )}
        </section>

        <div className="composer-wrap">
          {chatError && (
            <div className="chat-error" role="alert">
              <CircleHelp size={15} /><span>{chatError}</span>
              <button onClick={() => setChatError(null)} aria-label="Dismiss error"><X size={14} /></button>
            </div>
          )}
          <div className="composer">
            <textarea
              ref={textareaRef}
              value={prompt}
              onChange={(event) => setPrompt(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
                  event.preventDefault();
                  void handleSendMessage();
                }
              }}
              placeholder="Message AI-Coder..."
              rows={2}
              aria-label="Message AI-Coder"
              disabled={isSending}
            />
            <div className="composer-footer">
              <div className="composer-tools">
                <span className="mode-indicator"><Sparkles size={13} /> Chat</span>
              </div>
              <div className="composer-actions">
                <span className="enter-hint">Enter to send · Shift + Enter for newline</span>
                <button
                  className="send-button"
                  onClick={() => void handleSendMessage()}
                  disabled={!prompt.trim() || isSending || !model?.healthy || apiState !== "connected"}
                  aria-label="Send message"
                  title={!model?.healthy ? "Local model endpoint is not healthy" : "Send message"}
                >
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
