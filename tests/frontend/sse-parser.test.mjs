import test from "node:test";
import assert from "node:assert/strict";
import { parseSseBuffer } from "../../frontend/src/api/sse-parser.mjs";

test("parses a delta followed by a done event", () => {
  const parsed = parseSseBuffer('data: {"type":"delta","content":"hello"}\n\ndata: {"type":"done"}\n\n');
  assert.deepEqual(parsed.events, [
    { type: "delta", content: "hello" },
    { type: "done" }
  ]);
  assert.equal(parsed.remainder, "");
});

test("preserves incomplete event data between chunks", () => {
  const first = parseSseBuffer('data: {"type":"delta","content":"hel');
  assert.deepEqual(first.events, []);
  assert.equal(first.remainder, 'data: {"type":"delta","content":"hel');

  const second = parseSseBuffer(`${first.remainder}lo"}\r\n\r\n`);
  assert.deepEqual(second.events, [{ type: "delta", content: "hello" }]);
});

test("supports multi-line data fields and CR-only event delimiters", () => {
  const parsed = parseSseBuffer(
    'data: {\rdata: "type":"delta",\rdata: "content":"hello"\rdata: }\r\r'
  );
  assert.deepEqual(parsed.events, [{ type: "delta", content: "hello" }]);
});

test("flushes a final event without a trailing blank line", () => {
  const parsed = parseSseBuffer('data: {"type":"done"}', true);
  assert.deepEqual(parsed.events, [{ type: "done" }]);
  assert.equal(parsed.remainder, "");
});

test("ignores malformed and unsupported event payloads", () => {
  const parsed = parseSseBuffer([
    "data: not-json",
    "",
    'data: {"type":"progress","value":1}',
    "",
    'data: {"type":"delta","content":"ok"}',
    "",
    ""
  ].join("\n"));
  assert.deepEqual(parsed.events, [{ type: "delta", content: "ok" }]);
});

test("uses a safe fallback message for provider error events", () => {
  const parsed = parseSseBuffer('data: {"type":"error"}\n\n');
  assert.deepEqual(parsed.events, [{ type: "error", message: "The model provider request failed." }]);
});
