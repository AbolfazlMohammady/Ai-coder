# File Ingestion Pipeline

**Status:** Bounded extraction primitives and scoped persistence exist. A local-development endpoint accepts extracted text or base64-encoded file bytes and schedules extraction/chunking through the durable background-job runtime. Production object storage and malware scanning remain unimplemented.

## Supported parsers

| Format | Parser | Notes |
|---|---|---|
| PDF | pypdf | Text-based PDFs only; encrypted PDFs rejected; scanned pages need OCR which is not implemented. |
| DOCX | defusedxml + bounded ZIP read | Extracts document XML text; macros are not executed. |
| XLSX | openpyxl read-only/data-only | Uses cached formula values where available. |
| CSV | Python csv | Supports UTF-8, UTF-16 and Windows-1252 decoding. |
| TXT / Markdown | bounded text decoder | Supports UTF-8, UTF-16 and Windows-1252. |
| JSON | Python json | Validates and pretty-prints JSON. |
| Source code | extension allowlist | Content is parsed as text only and never executed. |
| Images | VisionAdapter contract | A real configured vision model is mandatory; no vision model is wired by default. |

Optional parser libraries are imported only at the relevant boundary. Missing dependencies produce an explicit `FileProcessingError`.

## Safety limits and limitations

- Upload payload ceiling: 25 MiB.
- Extracted text ceiling: 5,000,000 characters.
- Office archive ceiling: 2,000 entries and 100 MiB uncompressed.
- Filename is reduced to a basename; content is never executed.
- Image MIME is allowlisted, but MIME supplied by the caller is not a content signature.
- Production still requires magic-byte/signature inspection, malware scanning, parser CPU/time limits, server-generated storage keys, object ACLs and partial-upload cleanup.

## Processing contract

`receive → validate → detect → parse → chunk → attach scope/provenance → optional adapter validation → persist → lexical retrieve`

The parser returns SHA-256, safe basename, normalized media type, byte size, optional page count and warnings. Chunk records preserve exact source character offsets. The persistence service validates scope/input, enforces scope+digest idempotency, stages source/chunks and flushes atomically under the caller-owned transaction. It does not commit.

The synchronous extraction primitive returns typed errors before persistence. In the background path, permanent file-extraction/chunking failures are recorded as sanitized `failed` source states. Durable text/file indexing runs as `knowledge.ingest` after extracted text or original file bytes are staged in PostgreSQL. The worker uses short transactions, rechecks the source under a row lock before writing chunks, persists `indexed` / `empty` / sanitized `failed` states and clears staged text/bytes after terminal parser outcomes. Retryable infrastructure failures leave staged input available for redelivery.

## Data lifecycle

Source and chunk list/get/delete operations require an exact ScopeRef filter. Pagination is bounded. Source deletion removes derived chunks in the same caller transaction. Scope filtering is not user authorization; public upload APIs must wait for A3 identity and ACL integration.

`POST /api/v1/knowledge/sources` accepts either extracted text or a base64-encoded file in JSON. For files, original bytes are temporarily staged in PostgreSQL and the worker invokes the existing `extract_file` allowlisted parser before chunking; the task broker carries only source/scope identifiers. This is a local-development JSON ingestion endpoint, not a production object-storage/multipart upload workflow. The scope fields are not authenticated, so this endpoint and the generic job APIs are local-development only. Object storage, antivirus/signature validation and retention scheduling are not implemented. Do not upload untrusted binary content to a publicly reachable endpoint.

## Verification

New extraction edge tests live under root `tests/files/`; database-backed service tests live under `tests/memory/`. Their source status is **IMPLEMENTED_UNVERIFIED** because this review environment has no local checkout or functioning DNS to fetch the repository and execute pytest.
