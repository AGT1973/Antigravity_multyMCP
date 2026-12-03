---
name: graphrag-memory-bridge
description: Adaptive Conversation-to-GraphRAG Bridge and Antigravity local DB compactor. Auto-detects CPU/RAM/GPU, PostgreSQL 16, pgvector, and Ollama to link conversations across sessions with zero hardcoded API keys.
---

# Adaptive GraphRAG Memory Bridge & Compactor

Connects separate AI conversations into a shared knowledge graph and prevents local SQLite summary bloat.

## Hardware & Software Auto-Detection
Run `python graphrag_bridge.py --detect` to inspect the host and select the optimal tier:
- `FULL_PGVECTOR_GRAPHRAG`: PostgreSQL 16 + `pgvector` + Ollama/GPU available.
- `PG16_HYBRID_FTS`: PostgreSQL 16 + `tsvector` + GraphRAG V2027 (zero GPU required).
- `PORTABLE_JSON_FTS`: Zero-DB fallback for laptops without PostgreSQL.

## Cross-Conversation Bridging
```bash
python graphrag_bridge.py --detect --sync --limit 200
```
- Creates `CONVERSATION` nodes in `polydim_v2027_graph_nodes`.
- Extracts `TOPIC` and `FILE` entities deterministically (zero LLM token cost).
- Links conversations sharing >=2 entities via `SHARES_CONTEXT` edges in `polydim_v2027_graph_edges`.

## Safe Local Compaction (< 10 MB)
```bash
python graphrag_bridge.py --compact
```
- Trims old FTS5 chunks from `conversation_summaries.db` while keeping `conversation_summaries` metadata intact, runs `optimize` + `VACUUM` + `wal_checkpoint(TRUNCATE)`.

## Zero-Leak Policy
All credentials and endpoints are read strictly from environment variables (`PGHOST`, `PGPORT`, `PGUSER`, `PGPASSWORD`, `PG_VEC_DB`, `OLLAMA_HOST`). Never hardcode API keys.
