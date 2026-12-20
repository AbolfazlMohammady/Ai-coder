import { useCallback, useEffect, useState } from "react";
import {
  ApiError,
  createConversation as createConversationRequest,
  getActiveModel,
  listConversations,
  listMessages,
  streamChat,
  type ActiveModel,
  type Conversation,
  type Message
} from "../api/client";

export type ApiConnectionState = "checking" | "connected" | "disconnected";
export type StreamState = "idle" | "connecting" | "streaming" | "completed" | "empty" | "failed";

function getErrorMessage(error: unknown, fallback: string): string {
  return error instanceof Error && error.message ? error.message : fallback;
}

export function useChatWorkspace() {
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [activeId, setActiveId] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [model, setModel] = useState<ActiveModel | null>(null);
  const [apiState, setApiState] = useState<ApiConnectionState>("checking");
  const [isLoadingHistory, setIsLoadingHistory] = useState(true);
  const [isOpeningConversation, setIsOpeningConversation] = useState(false);
  const [isSending, setIsSending] = useState(false);
  const [historyError, setHistoryError] = useState<string | null>(null);
  const [modelError, setModelError] = useState<string | null>(null);
  const [chatError, setChatError] = useState<string | null>(null);
  const [streamState, setStreamState] = useState<StreamState>("idle");

  const refreshConversations = useCallback(async () => {
    setIsLoadingHistory(true);
    try {
      const result = await listConversations();
      setConversations(result);
      setHistoryError(null);
      setApiState("connected");
    } catch (error) {
      setHistoryError(getErrorMessage(error, "Could not load conversation history."));
      if (error instanceof ApiError && error.networkError) setApiState("disconnected");
    } finally {
      setIsLoadingHistory(false);
    }
  }, []);

  const refreshModel = useCallback(async () => {
    try {
      const activeModel = await getActiveModel();
      setModel(activeModel);
      setModelError(null);
      setApiState("connected");
    } catch (error) {
      setModel(null);
      setModelError(getErrorMessage(error, "Model status is unavailable."));
      if (error instanceof ApiError && error.networkError) setApiState("disconnected");
    }
  }, []);

  const retryConnection = useCallback(async () => {
    setApiState("checking");
    await Promise.all([refreshConversations(), refreshModel()]);
  }, [refreshConversations, refreshModel]);

  const openConversation = useCallback(async (id: string) => {
    setActiveId(id);
    setIsOpeningConversation(true);
    setChatError(null);
    setStreamState("idle");
    try {
      const result = await listMessages(id);
      setMessages(result);
      return true;
    } catch (error) {
      setChatError(getErrorMessage(error, "Could not open this conversation."));
      setMessages([]);
      return false;
    } finally {
      setIsOpeningConversation(false);
    }
  }, []);

  const createConversation = useCallback(async (title = "New conversation") => {
    const conversation = await createConversationRequest(title);
    setConversations((items) => [conversation, ...items.filter((item) => item.id !== conversation.id)]);
    setActiveId(conversation.id);
    setMessages([]);
    setChatError(null);
    setStreamState("idle");
    return conversation;
  }, []);

  const sendMessage = useCallback(async (rawContent: string) => {
    const content = rawContent.trim();
    if (!content || isSending || !model?.healthy) return false;

    setIsSending(true);
    setStreamState("connecting");
    setChatError(null);
    let conversationId = activeId;
    let assistantContent = "";
    const assistantId = crypto.randomUUID();

    try {
      if (!conversationId) {
        const created = await createConversationRequest(content.slice(0, 60));
        conversationId = created.id;
        setActiveId(created.id);
        setConversations((items) => [created, ...items.filter((item) => item.id !== created.id)]);
      }

      setMessages((items) => [
        ...items,
        { id: crypto.randomUUID(), role: "user", content },
        { id: assistantId, role: "assistant", content: "" }
      ]);

      for await (const event of streamChat(conversationId, content)) {
        if (event.type === "error") throw new Error(event.message);
        if (event.type === "delta") {
          assistantContent += event.content;
          setStreamState("streaming");
          setMessages((items) => items.map((message) =>
            message.id === assistantId ? { ...message, content: assistantContent } : message
          ));
        }
      }

      if (assistantContent.trim()) {
        setStreamState("completed");
      } else {
        setStreamState("empty");
        setMessages((items) => items.filter((message) => message.id !== assistantId));
      }

      await refreshConversations();
      return true;
    } catch (error) {
      const message = getErrorMessage(error, "The model request failed.");
      setChatError(message);
      setStreamState("failed");
      if (!assistantContent) {
        setMessages((items) => items.filter((item) => item.id !== assistantId));
      }
      if (error instanceof ApiError && error.networkError) setApiState("disconnected");
      return false;
    } finally {
      setIsSending(false);
    }
  }, [activeId, isSending, model?.healthy, refreshConversations]);

  useEffect(() => {
    void retryConnection();
  }, [retryConnection]);

  return {
    conversations,
    activeId,
    messages,
    model,
    apiState,
    isLoadingHistory,
    isOpeningConversation,
    isSending,
    historyError,
    modelError,
    chatError,
    streamState,
    setChatError,
    refreshModel,
    retryConnection,
    openConversation,
    createConversation,
    sendMessage
  };
}
