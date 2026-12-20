# Multimodal Architecture

**Status:** Typed image/vision adapter contract and image ingestion boundary implemented; model-gateway/UI integration pending.

## Content contracts

`Modality`, `VisionRequest`, `VisionResult` and `VisionAdapter` define the multimodal boundary. Binary data should be stored in controlled object storage in a later integration. Vision output includes the model ID and usage metadata for provenance.

## Image understanding

1. Validate upload size, filename and image MIME allowlist.
2. Hash bytes for stable asset identity.
3. Ask the model gateway for a profile explicitly advertising vision capability.
4. Pass bytes and user prompt through a concrete `VisionAdapter`.
5. Preserve model ID and generated text as provenance.
6. Chunk/index the resulting description through the normal text pipeline.
7. Keep original binary and ACL metadata in object storage when available.

`extract_image_with_vision` requires an injected adapter and has no fake fallback. The adapter resolver is not wired to the model gateway yet. A text-only model is never treated as a vision model.

## Supported visual tasks

The contract can carry screenshots, UI designs, wireframes, architecture diagrams, photos and code screenshots when the selected model supports that input and task. OCR for scanned PDFs is a separate capability and remains unavailable. The current module does not claim that every local model or inference engine supports vision.

## Design-to-implementation workflow

A future workflow should produce structured observations for layout, hierarchy, typography, spacing, colors, visible controls, confidence and assumptions; map these observations to existing components and tokens; implement within the target codebase; then capture browser screenshots at target viewports for verification. A screenshot cannot reveal hidden states, responsive rules, interaction logic, exact CSS values or font licensing.

## Audio and video

Audio transcription, speech generation, realtime audio and video-frame analysis are not implemented. Add those modality adapters only after the actual model/engine pair is tested for the relevant task.
