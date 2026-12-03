---
name: vector-ingest
description: Decouples bulk data, code, image, and video capture (/ingest) from semantic deduplication, HNSW indexing, and GraphRAG knowledge structuring in PostgreSQL 16 (/process-logic). Invoked with /vector-ingest (legacy alias: /ingesta-logica-pgvector).
---

# Action `/vector-ingest` — Passive Vector Ingestion & Deferred GraphRAG Logic in PostgreSQL 16

> [!IMPORTANT]
> **CORE DOCTRINE: STRICT DECOUPLING BETWEEN INGESTION AND PROCESSING**
> This skill separates two operational phases:
> 1. **Ingestion Phase (`/ingest` or `/ingesta`)**: The agent operates as a silent passive receiver. It chunks, vectorizes on $S^{D-1}$ ($D=1536$), and stores in PostgreSQL 16 (`polydim_vec_db.knowledge_vectors`) with status `'PENDIENTE_LOGICA'` without evaluating, coding, or wasting conversational tokens.
> 2. **Logic Phase (`/process-logic` or `/inicia_logica`)**: The agent activates analytical processing, displays a 6-option Interactive Menu, and executes cosine deduplication, GraphRAG node/edge extraction, fast lookup summaries, HNSW hybrid indexing, and obsolescence checks on PostgreSQL 16.

## Mode 1: `/ingest [project_id]` (Pure Passive Vectorization)
- **Strict Prohibitions:** Do not evaluate, critique, refactor, explain, or write project code while in passive ingestion mode.
- **Execution Engine:**
  ```powershell
  python ~/.gemini\config\skills\vector-ingest\scripts\ingesta_pgvector_engine.py ingest <project_id> <type> <doc_id> <content_or_file>
  ```
- **Single-Line Response Template:**
  ```text
  ✅ Ingested in pgvector | Type: <type> | Chunks: <N> | Status: PENDIENTE_LOGICA. Send next resource or type 'end ingest' / 'fin de ingesta'.
  ```
- **Exit Trigger:** `"end ingest"` / `"fin de ingesta"` -> runs `count <project_id>` and prompts for `/process-logic`.

## Mode 2: `/process-logic [project_id]` (Interactive Menu + GraphRAG & pgvector Consolidation)
Displays the 6-option menu (`[1]` Cosine Deduplication, `[2]` GraphRAG Construction, `[3]` Fast Lookup Summaries, `[4]` HNSW Hybrid Indexing, `[5]` Coherence & Obsolescence Audit, `[6]` Full Atomic Pipeline) and executes:
```powershell
python ~/.gemini\config\skills\vector-ingest\scripts\ingesta_pgvector_engine.py execute <project_id> <options>
```
Promotes processed records from `'PENDIENTE_LOGICA'` to `'CONSOLIDADO'` with Exit Code 0.
