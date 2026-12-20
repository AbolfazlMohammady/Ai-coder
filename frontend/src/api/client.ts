import { parseSseBuffer, type ChatStreamEvent } from "./sse-parser.mjs";

export type Conversation = {
  id: string;
  title: string;
  created_at: string;
};

export type Message = {
  id: string;
  conversation_id?: string;
  role: "user" | "assistant";
  content: string;
  created_at?: string;
};

export type ActiveModel = {
  mode?: "mock" | "local";
  label?: string;
  ready?: boolean;
  backend?: string;
  model?: string;
  base_url?: string;
  healthy: boolean;
  deployment?: string;
};

export class ApiError extends Error {
  readonly status?: number;
  readonly networkError: boolean;

  constructor(message: string, options: { status?: number; networkError?: boolean } = {}) {
    super(message);
    this.name = "ApiError";
    this.status = options.status;
    this.networkError = options.networkError ?? false;
  }
}

const API_BASE_URL = import.meta.env.VITE_API_URL ?? "";

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, init);
  } catch (error) {
    throw new ApiError(
      error instanceof Error ? error.message : "The local API is unavailable.",
      { networkError: true }
    );
  }

  if (!response.ok) {
    const message = await readErrorMessage(response);
    throw new ApiError(message, { status: response.status });
  }

  try {
    return await response.json() as T;
  } catch {
    throw new ApiError("The API returned an invalid response.", { status: response.status });
  }
}

async function readErrorMessage(response: Response): Promise<string> {
  const fallback = `The request failed (${response.status}).`;
  const body = await response.text().catch(() => "");
  if (!body) return fallback;

  try {
    const payload = JSON.parse(body) as { detail?: unknown; message?: unknown };
    if (typeof payload.detail === "string") return payload.detail;
    if (typeof payload.message === "string") return payload.message;
  } catch {
    // FastAPI and proxies can also return plain-text error bodies.
  }
  return body.length > 500 ? `${body.slice(0, 500)}…` : body;
}

export function listConversations(): Promise<Conversation[]> {
  return requestJson<Conversation[]>("/api/conversations");
}

export function createConversation(title: string): Promise<Conversation> {
  return requestJson<Conversation>("/api/conversations", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title })
  });
}

export function listMessages(conversationId: string): Promise<Message[]> {
  return requestJson<Message[]>(`/api/conversations/${encodeURIComponent(conversationId)}/messages`);
}

export function getActiveModel(): Promise<ActiveModel> {
  return requestJson<ActiveModel>("/api/models/active");
}

export async function* streamChat(
  conversationId: string,
  content: string
): AsyncGenerator<ChatStreamEvent, void, void> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}/api/conversations/${encodeURIComponent(conversationId)}/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json", "Accept": "text/event-stream" },
      body: JSON.stringify({ content })
    });
  } catch (error) {
    throw new ApiError(
      error instanceof Error ? error.message : "Unable to connect to the local API.",
      { networkError: true }
    );
  }

  if (!response.ok) {
    throw new ApiError(await readErrorMessage(response), { status: response.status });
  }
  if (!response.body) {
    throw new ApiError("The API did not open a streaming response.", { status: response.status });
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let completed = false;

  try {
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const parsed = parseSseBuffer(buffer);
      buffer = parsed.remainder;
      for (const event of parsed.events) {
        if (event.type === "done") completed = true;
        yield event;
      }
    }

    buffer += decoder.decode();
    const finalEvents = parseSseBuffer(buffer, true);
    for (const event of finalEvents.events) {
      if (event.type === "done") completed = true;
      yield event;
    }
  } catch (error) {
    if (error instanceof ApiError) throw error;
    throw new ApiError(
      error instanceof Error ? error.message : "The streaming connection was interrupted.",
      { networkError: true }
    );
  } finally {
    reader.releaseLock();
  }

  if (!completed) {
    throw new ApiError("The stream ended before the API sent its completion event.", { networkError: true });
  }
}
