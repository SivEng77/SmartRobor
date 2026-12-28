# Active Runtime Models

Only **two pretrained models** are actively executed by the live FastAPI server:
1. `models/v5/e5/` — `intfloat/multilingual-e5-small` (384-dim CPU semantic embeddings for Hybrid RAG)
2. `models/v5/ollama/` — `qwen3:4b` (`Q4_K_M`, 2.50 GB on disk, ~3.0 GB GTX 1660 Ti VRAM via portable Ollama on port 11434)

Original paths are preserved untouched so runtime loading and SHA-256 checksums stay 100% intact.
