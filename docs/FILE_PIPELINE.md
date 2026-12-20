# File Ingestion Pipeline

**Status:** Parser and chunking primitives implemented; upload/storage/index API integration pending.

## Supported formats

| Format | Parser | Notes |
|---|---|---|
| PDF | pypdf | Text-based PDF; encrypted PDF rejected; scanned pages need future OCR. |
| DOCX | defusedxml + bounded ZIP read | Extracts document XML text; does not execute embedded macros. |
| XLSX | openpyxl read-only/data-only | Uses cached formula values where present. |
| CSV | Python csv | Decodes UTF-8, UTF-16 or Windows-1252. |
| TXT / Markdown | bounded text decoder | UTF-8, UTF-16 or Windows-1252. |
| JSON | Python json | Validates and pretty-prints JSON. |
| Source code | text allowlist | No code execution. Common language/config extensions included. |
| Images | VisionAdapter contract | A real configured vision model is mandatory. |

Optional parser dependencies are loaded only at the relevant parser boundary. Install pypdf, defusedxml and openpyxl to enable those file types. Missing dependencies produce an explicit parser error.

## Safety limits

- Upload payload ceiling: 25 MiB.
- Extracted text ceiling: 5,000,000 characters.
- Office archive ceiling: 2,000 entries and 100 MiB uncompressed.
- Filename is reduced to a basename; uploaded content is never executed.
- Image MIME is allowlisted; production must add file-signature detection and malware scanning.
- ZIP decompression is bounded before parsing office documents.

## Processing stages

`receive → validate → detect → parse → chunk → attach scope/provenance → optional embed → persist → retrieve`

Each extracted source includes SHA-256, filename, media type, byte size and optional page count/warnings. Chunks preserve character offsets. Duplicate detection is constrained by unique `(scope_type, scope_id, sha256)`.

## Deletion and re-index

The service deletes chunks and the source only when source ID, scope type and scope ID all match. Re-index by replacing derived chunks and rerunning a parser/chunker after a parser or model version change. Object storage, upload API, background parser jobs, antivirus, signature validation, periodic expiry cleanup and a re-index scheduler are not implemented.

## Parser references

- pypdf (BSD-3-Clause): https://github.com/py-pdf/pypdf
- defusedxml (PSF license): https://github.com/tiran/defusedxml
- openpyxl (MIT): https://foss.heptapod.net/openpyxl/openpyxl

No parser source code was copied into AI-Coder.
