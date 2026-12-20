export type ChatStreamEvent =
  | { type: "delta"; content: string }
  | { type: "error"; message: string }
  | { type: "done" };

export function parseSseBuffer(
  buffer: string,
  flush?: boolean
): { events: ChatStreamEvent[]; remainder: string };
