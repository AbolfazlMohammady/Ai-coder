# AI-Coder Model Strategy

**Review date:** 2026-12-20  
**Status:** Candidate strategy, not an implemented model catalog.

## 1. Model role separation

| Profile | Purpose | Requirements |
|---|---|---|
| `general_reasoning` | Planning, explanation, research synthesis and Q&A | Instruction following, long context, robust structured output |
| `coding` | Repository navigation, edits, debugging and test repair | Code understanding, patch quality, tool-call discipline, long-context performance |
| `vision` | Screenshots, diagrams, images and visual QA | Image-text input; documents tested separately |
| `embedding` | Index documents and code snippets | Multilingual retrieval, stable dimensions |
| `reranker` | Re-rank retrieved chunks | Query/passage relevance and acceptable latency |

The same artifact may fill multiple profiles only after tests. Router preserves operator override and enforces local-only policy.

## 2. Candidate families (verify exact artifact and revision)

| Role | Candidate | License observed at model card | Notes / limitations |
|---|---|---|---|
| Coding | [Qwen3-Coder-Next](https://huggingface.co/Qwen/Qwen3-Coder-Next) | Apache-2.0 | Model card currently lists text generation. Verify parameter details, quantizations, tool formats and engine compatibility. |
| Vision | [Qwen3-VL-8B-Instruct](https://huggingface.co/Qwen/Qwen3-VL-8B-Instruct) | Apache-2.0 | Image-text-to-text model card. Confirm runtime vision path, image resolution behavior and memory footprint. |
| Embedding | [BAAI/bge-m3](https://huggingface.co/BAAI/bge-m3) | MIT | Model card describes multilingual use and dense/sparse/multi-vector capabilities. Evaluate Persian + English corpus. |
| Reranker | [BAAI/bge-reranker-v2-m3](https://huggingface.co/BAAI/bge-reranker-v2-m3) | Apache-2.0 | Multilingual cross-encoder; adds latency. Keep optional until evaluated. |

A reasoning-specialist model should be added after separate benchmark and resource assessment. Do not silently use a large reasoning model as default coding model.

## 3. Benchmarking rules

Do not claim a model equals Claude, ChatGPT or any closed model without controlled reproducible evaluation.

Record for each candidate: exact model revision/hash, license and acceptable-use policy, quantization, engine/image digest, tokenizer/chat template, tool parser, hardware/driver, context/concurrency, coding pass rate, reasoning accuracy, tool-call schema validity, Persian/English quality, vision accuracy, TTFT, tokens/sec, peak VRAM/RAM and error rate.

Separate published model-card benchmarks from AI-Coder test results.

## 4. Memory and VRAM planning

Weight-only lower bounds:
- FP16/BF16: about 2 bytes/parameter.
- 8-bit: about 1 byte/parameter plus scales/metadata.
- 4-bit: about 0.5 byte/parameter plus quantization metadata.

These omit KV cache, runtime buffers, activations, CUDA graphs, fragmentation and multimodal components. Context length/concurrency can dominate memory. MoE active parameter count does not equal total weight storage.

Planning tiers (not exact requirements for listed models):
- CPU experimentation: 16–32 GB system RAM, SSD, llama.cpp and a small quantized model. Useful for plumbing, not advanced coding-agent quality guarantees.
- Single-GPU engineering host: 24–48 GB VRAM, 64–128 GB RAM, 1–2 TB NVMe. Evaluate mid-sized quantized models on actual repo tasks.
- Larger model evaluation: 2–4 high-memory GPUs (e.g. 80 GB class), 256–512 GB RAM and high-bandwidth interconnect where required.
- Very large MoE/multi-tenant: multi-node GPU pool, high-bandwidth fabric and dedicated inference operations.

Use actual model config, engine compatibility and measured peak memory before provisioning.

## 5. Serving engine roles

- llama.cpp: portable CPU/GGUF and mixed CPU/GPU offload.
- vLLM: high-throughput serving where current release supports the model, quantization and accelerator.
- SGLang: alternative high-performance LLM/multimodal serving; evaluate under equivalent workload.
- Ollama: operator-friendly local development/model lifecycle.

Do not run competing model engines on the same GPU simultaneously without explicit device/memory allocation.

## 6. Hardware discovery limitation

The GitHub repository connector cannot inspect the actual deployment server. No CPU/RAM/GPU/VRAM/disk/CUDA claims are made.

Run on the model host:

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

If no NVIDIA device is available, check `lspci` and `/dev/dri`. Hardware validation must happen before model selection is finalized.

## 7. Local-only routing policy

- Local inference is default and needs no paid hosted provider key.
- External model providers are opt-in, visible and controlled by explicit data-routing settings.
- Never fall back from local to remote on timeout/error.
- Keep inference endpoints private and behind an authenticated gateway if remote access is ever needed.
- Log profile/revision and routing decision without logging prompt content or secrets.


## 8. CYCLE-02 operational policy (binding)

- AI-Coder orchestrates open-weight models; it is not training its own foundation model in this cycle.
- The default product route is self-hosted/local. Commercial hosted LLM credentials are neither required nor included in default configuration. No error, timeout, unavailable model or overload condition may silently route prompts, repository files or memory to a hosted service.
- An /v1 path or OpenAI-compatible schema describes wire compatibility only. It does not imply OpenAI cloud usage, provider equivalence, tool-call parity, vision support or cancellation support.
- CPU llama.cpp, vLLM and SGLang are alternative deployment profiles, not concurrent default services. GPU inference remains opt-in pending inspection of the actual Windows/Docker Desktop hardware.
- INFERENCE_MODE=mock is a deterministic demo/test fixture, explicitly labelled as not an AI model. It must never be treated as local model inference or evidence of model quality. INFERENCE_MODE=local uses the configured operator-controlled runtime.
- No model weights are fetched automatically by Compose or application startup. The operator supplies a model file/revision and accepts its license. A manifest records immutable revision/hash, license, quantization, engine/image version, context cap and measured host requirements.
- Do not advertise a model as suitable until the owner provides CPU/RAM/GPU/VRAM data and an actual load/latency test. Any resource envelope before then is a proposal, not a measured result.
- Current provider still exposes text streaming, not normalized tool calls, image parts, embedding, usage or general capability negotiation. Unsupported features must fail explicitly.
