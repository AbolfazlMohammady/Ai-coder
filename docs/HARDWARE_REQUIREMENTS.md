# Hardware requirements

## No universal minimum

There is no defensible universal VRAM/RAM minimum for an arbitrary model. Required resources depend on architecture, parameter count, precision/quantization, context length, concurrency, KV-cache dtype, batch size, runtime, offload and multimodal components.

Approximate raw weight storage is:

`parameter_count × bits_per_parameter ÷ 8`

This excludes quantization metadata, runtime buffers, activations, KV cache, CUDA graphs, fragmentation and operating-system overhead. Do not treat it as a sizing recommendation.

## Runtime direction

| Runtime | Typical hardware direction | Notes |
|---|---|---|
| llama.cpp | CPU supported; optional GPU offload | GGUF quantized model support makes it portable. RAM must fit weights plus KV cache and runtime overhead. |
| vLLM | Compatible accelerator for the included GPU profile | Optimized for throughput and batching; validate GPU architecture, driver, CUDA, dtype and model support. |
| SGLang | Compatible accelerator for the included GPU profile | Verify the current CUDA/toolkit matrix; it changes across releases. |
| Ollama | CPU and supported GPU environments | Convenient development runtime; platform/backend support depends on host and model. |

## Measure actual target hardware

Capture:
- CPU model, physical cores and RAM;
- GPU model, VRAM and driver;
- host OS, container runtime and inference image tag;
- model ID, source revision, license and quantization;
- context length, output length, concurrency and workload mix;
- load time, peak RAM/VRAM, time-to-first-token, prompt tokens/s and generation tokens/s;
- behavior under overload and memory pressure.

A benchmark is valid only when hardware, model, runtime, settings and workload are recorded together. No model-load test or GPU-detection test has been executed on the product owner's target hardware; this document makes no measured throughput or minimum-size claim.

## GPU detection

For NVIDIA Linux hosts, use `nvidia-smi` to verify host driver/device visibility. Then separately verify Docker passthrough with a compatible CUDA container and `--gpus all`. Host visibility alone does not guarantee Compose visibility.

For CPU-only hosts, select llama.cpp CPU profile. Consider GPU offload only after profiling the actual target system.
