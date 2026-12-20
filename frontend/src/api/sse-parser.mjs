/**
 * Parse complete Server-Sent Event blocks from a possibly partial buffer.
 * Supports LF, CRLF and CR line endings, multi-line data fields, and a final
 * unterminated event when `flush` is true.
 *
 * @param {string} buffer
 * @param {boolean} [flush]
 * @returns {{events: Array<{type: 'delta', content: string} | {type: 'error', message: string} | {type: 'done'}>, remainder: string}}
 */
export function parseSseBuffer(buffer, flush = false) {
  const blocks = buffer.split(/(?:\r\n|\r|\n){2}/);
  let remainder = blocks.pop() ?? "";
  if (flush && remainder.trim()) {
    blocks.push(remainder);
    remainder = "";
  }

  /** @type {Array<{type: 'delta', content: string} | {type: 'error', message: string} | {type: 'done'}>} */
  const events = [];

  for (const block of blocks) {
    const data = block
      .split(/\r\n|\r|\n/)
      .filter((line) => line.startsWith("data:"))
      .map((line) => line.slice(5).replace(/^ /, ""))
      .join("\n");

    if (!data) continue;
    if (data === "[DONE]") {
      events.push({ type: "done" });
      continue;
    }

    let payload;
    try {
      payload = JSON.parse(data);
    } catch {
      // Ignore malformed/keep-alive frames; they must not break later events.
      continue;
    }

    if (payload?.type === "delta" && typeof payload.content === "string") {
      events.push({ type: "delta", content: payload.content });
    } else if (payload?.type === "error") {
      events.push({
        type: "error",
        message: typeof payload.message === "string" && payload.message.trim()
          ? payload.message
          : "The model provider request failed."
      });
    } else if (payload?.type === "done") {
      events.push({ type: "done" });
    }
  }

  return { events, remainder };
}
