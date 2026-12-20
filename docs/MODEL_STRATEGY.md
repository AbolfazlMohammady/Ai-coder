# Model Strategy

**Research date:** 2026-12-20  
**Status:** Candidate portfolio for controlled evaluation, not final production deployment approval.

## 1. Strategy

AI-Coder must be model-independent and use a portfolio, not one universal checkpoint. The operator owns model artifacts, revision pins, quantization, serving engines and routing. Default deployment contains no paid hosted LLM API key and must be able to run against a locally hosted endpoint.

Five logical profiles:
- `general_reasoning`
- `coding`
- `vision`
- `embedding`
- `reranker`

A single model may temporarily fulfil more than one profile, but its tested capabilities must be registered separately. Models are not equal to Claude merely because weights are downloadable.

## 2. Candidate portfolio

| Role | Candidate(s) to evaluate | Observed license | Reason to test | Caveat |
|---|---|---|---|---|
| Coding/agentic | [Qwen3-Coder-Next](https://huggingface.co/Qwen/Qwen3-Coder-Next) | Apache-2.0 | Designed for coding agents; model card reports 80B total parameters, agent-oriented training and published SWE-bench Verified / Pro and Terminal-Bench results. | 80B total weights remain large even with 3B active experts; expert routing does not mean only 3B weights need to be resident. Verify exact vLLM/SGLang/GGUF compatibility and memory footprint. |
| Reasoning | [DeepSeek-R1](https://huggingface.co/deepseek-ai/DeepSeek-R1) and smaller R1 distilled variants | MIT for R1 family; derived variants inherit relevant upstream notices | Explicit reasoning-oriented model family, public weights and license text. | Full R1 is listed around 684B parameters—requires multi-GPU infrastructure; do not treat as phase-one hardware target. Distilled variants differ in quality and base license. |
| General/vision-capable | [Qwen3.5-397B-A17B](https://huggingface.co/Qwen/Qwen3.5-397B-A17B), or a smaller compatible vision model such as [Phi-4-multimodal-instruct](https://huggingface.co/microsoft/Phi-4-multimodal-instruct) | Qwen model card reports Apache-2.0; Phi model card reports MIT | Qwen3.5 model page identifies image-text input; Phi-4 multimodal is a smaller multimodal candidate for vision/speech use cases. | Qwen3.5 397B total parameters is infrastructure-heavy. Phi's exact engine, image resolution, audio and task support must be tested. Separate vision profile is preferable to burdening coding model. |
| Embedding | [BAAI/bge-m3](https://huggingface.co/BAAI/bge-m3) | MIT | Multilingual retrieval model; model card says 100+ languages and dense/sparse/multi-vector functionality. | Measure Persian and English retrieval on AI-Coder's own code/docs corpus; dimensions and query instructions must be pinned. |
| Reranker | [BAAI/bge-reranker-v2-m3](https://huggingface.co/BAAI/bge-reranker-v2-m3) | Apache-2.0 | Multilingual cross-encoder reranker for ranking query/passage pairs. | Additional inference latency; enable only if retrieval evaluation improves enough. |

Model licensing is not the same as engine licensing. Review each exact model revision's full LICENSE, model card, acceptable-use policy and third-party components before commercial deployment.

## 3. Hardware planning principles

Do not estimate GPU requirements from active parameter count alone.

Approximate raw weight memory:
- BF16/FP16: about 2 bytes per parameter.
- 8-bit: about 1 byte per parameter, plus scales/metadata.
- 4-bit: about 0.5 byte per parameter, plus quantization metadata.

These are weight-only lower bounds. Add KV cache (context length × concurrent sequences × layers/heads), runtime workspace, activations, CUDA graphs, fragmentation and multimodal encoders. MoE routing reduces active compute per token but all required experts may need to be available in memory or efficiently offloaded.

Illustrative model-size lower bounds, not deployment promises:
- 7B @ 4-bit: ~3.5 GB raw weights.
- 14B @ 4-bit: ~7 GB.
- 32B @ 4-bit: ~16 GB.
- 80B @ 4-bit: ~40 GB.
- 80B @ BF16: ~160 GB.
Actual GPU VRAM must be materially higher for usable context/concurrency. A model may fit with CPU offload but become too slow for interactive agent loops.

## 4. Hardware tiers and phased plan

### Tier A — local CPU / low VRAM experimentation
- llama.cpp with a small 3B–8B quantized instruct model.
- One compact embedding model.
- 16–32 GB system RAM minimum for experimentation; SSD storage.
- Suitable for API/UX development, contract tests and small local inference—not frontier coding-agent quality.

### Tier B — practical single-GPU development
- Linux host, NVIDIA GPU with 24–48 GB VRAM, 64–128 GB RAM, 1–2 TB NVMe.
- Use a 7B–32B quantized model depending on quality/performance; llama.cpp for GGUF, or vLLM/SGLang for supported model and GPU.
- Use separate embedding process or CPU service.
- Good starting point for single-user engineering evaluation; not a promise of high concurrency.

### Tier C — larger coding/reasoning service
- 2–4 GPUs with 80 GB VRAM each or newer high-memory GPUs, high-bandwidth interconnect where required, 256–512 GB system RAM, 2–4 TB NVMe.
- Test 70B/80B model families with tensor/expert parallelism or supported quantization.
- Reserve KV-cache headroom; measure concurrency before accepting traffic.

### Tier D — very large MoE / multi-tenant production
- Multi-node GPU pool, high-bandwidth fabric, redundant inference nodes, dedicated model cache/storage and observability.
- Needed for full 300B+/600B+ class weights at useful quantization/context and concurrent traffic.
- Do not purchase or deploy based on parameter count alone; first run workload benchmarks.

## 5. Hardware discovery status

**Not discovered.** This GitHub connector can inspect repository files but cannot inspect the user's deployment host's CPU, RAM, GPU, VRAM, disk, Docker runtime or CUDA installation. No hardware facts are inferred from repository configuration.

Run on the actual model host and attach the output to the deployment assessment:

```bash
uname -a
lscpu
free -h
lsblk -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINTS
df -h
nvidia-smi
docker version
docker info
docker compose version
docker run --rm --gpus all nvidia/cuda:12.4.1-base-ubuntu22.04 nvidia-smi
```

If NVIDIA tooling is unavailable, also check:
```bash
lspci | grep -Ei 'vga|3d|display'
ls -l /dev/dri 2>/dev/null || true
```

Do not infer GPU presence from Docker's ability to run ordinary containers. CUDA container validation is a separate check.

## 6. Serving-engine selection

| Engine | Use when | Verify |
|---|---|---|
| vLLM | GPU throughput, batching and serving concurrency are important; model is supported by current release. | Linux/GPU compatibility, chat template, tool-call parser, quantization backend, multimodal path, endpoint auth behind reverse proxy. |
| SGLang | Model/runtime path benefits from its scheduling/structured-generation features. | Exact model support, structured outputs, multimodal and tool calls; benchmark same prompts/batches. |
| llama.cpp | GGUF quantization, CPU/edge, mixed CPU/GPU offload or lightweight deployment matters. | GGUF availability, tokenizer/chat template, projector files, GPU backend, multimodal input support and latency. |

Internal adapters expose a single typed contract. Never assume compatibility merely because the endpoint accepts `/v1/chat/completions`.

## 7. Model profile schema

Required fields:
- `profile_id`, `role`, `provider_adapter`, `engine`, `model_id`, immutable `revision`.
- `quantization`, `artifact_uri`, `artifact_hash`, `license_id`, `license_reviewed_at`.
- `modalities_in`, `modalities_out`, `context_length`, `max_output_tokens`.
- `supports_streaming`, `supports_tool_calls`, `supports_parallel_tool_calls`, `supports_json_schema`.
- `hardware_requirements`, `tensor_parallel_size`, `memory_estimate`.
- `status`, `health`, `benchmark_run_ids`, `operator_override`.

The router returns a profile ID and reason code; it does not silently reroute private content to a remote endpoint. Local-only is a hard policy boundary.

## 8. Evaluation gates

Before a model becomes default for a role, record:
- exact model revision/hash, quantization, engine version, container digest, GPU and driver;
- context sizes (4k/16k/32k or supported maximum), concurrency and batch size;
- time-to-first-token, tokens/sec, peak VRAM, request error rate;
- tool-call schema validity, tool choice accuracy, malformed/duplicate calls and parallel-call behavior;
- code task pass rate on a pinned repo-based benchmark set, with test logs;
- reasoning set accuracy with answer verifier;
- vision/document set accuracy and grounded citation accuracy;
- Persian and English quality;
- privacy/locality and license review.

Use SWE-bench Verified, Terminal-Bench and other public benchmarks only as externally reported reference points; AI-Coder acceptance uses a reproducible internal test set. Do not copy model-card scores into a product claim.

## 9. Default no-cloud deployment contract

- `MODEL_ENGINE=llama.cpp` or explicit operator-selected local engine.
- `MODEL_BASE_URL=http://inference:8000/v1` on internal network.
- No external `LLM_API_KEY` required.
- Local endpoint authentication is internal service-to-service credential, generated at install or deployment; never an OpenAI account key.
- Network egress for model runtime disabled unless model downloads or explicit integrations require it.
- External provider adapters remain opt-in, individually enabled, visible in UI and subject to data routing policy.
