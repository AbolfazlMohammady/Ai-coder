# Model provider tests

These isolated tests exercise the local OpenAI-compatible transport without contacting any model server.

Run from repository root:

```powershell
cd backend
python -m pytest ../tests/model -q
```

The test suite uses `httpx.MockTransport`; it does not download weights, require API keys, or call hosted inference. A passing unit suite verifies adapter behavior only. It does not prove that Docker, llama.cpp, or a particular GGUF loads on the owner's hardware.
