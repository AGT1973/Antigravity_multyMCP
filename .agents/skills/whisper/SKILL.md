---
name: whisper
description: Inter-AI vector messaging protocol using semantic routing, free-tier pools, and local offline nodes. Routes dense data via shared memory / embeddings with zero token waste and mandatory pgvector / GraphRAG persistence. Invoked with /whisper.
---

# Action `/whisper` — Sovereign Vector Messaging

Deliberates, routes states, and exchanges telemetry vectorially between agents without 1D text inflation.

## Routing Priority
1. Local ALADIN node (`<LOCAL_OR_LAN_NODE_IP>:9999`) / Ollama offline models.
2. Free-tier SOTA pools with automatic cooldown rotation.
3. Mandatory persistence in PostgreSQL 16 (`polydim_embeddings` + `einsof_graph_nodes`).
