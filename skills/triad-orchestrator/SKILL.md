---
name: triad-orchestrator
description: General Orchestrator Protocol that automatically loads and locks Helena de Troya, Ghost (PmtpShmBus/ALADIN:9999), and Whisper (Einsof/pgvector/GraphRAG) with optimal mathematical structure selection for >85%-99% token savings.
---

# Triad General Orchestrator (`/triad-orchestrator`)

## Automatic Execution Contract
Loaded automatically at `SessionStart` and on any LLM switch (`PreInvocation`) via `C:/Users/eluithi/.gemini/config/scripts/triad_session_orchestrator_hook.py`.

## Manual / CLI Commands
- **Bootstrap & Lock Optimal Structures:**
  `C:/Python315/python.exe C:/Users/eluithi/.gemini/config/scripts/triad_protocol_orchestrator.py --bootstrap --model "auto" --cwd "$PWD"`
- **Check Active Locked State in PostgreSQL 16:**
  `C:/Python315/python.exe C:/Users/eluithi/.gemini/config/scripts/triad_protocol_orchestrator.py --status`
- **Whisper Vector Dispatch (0 API Tokens, HNSW + GraphRAG):**
  `C:/Python315/python.exe C:/Users/eluithi/.gemini/config/scripts/triad_protocol_orchestrator.py --whisper "<technical state>"`
- **Mathesis Conversation Compaction & Recall (`.mcap` + PG16 HNSW):**
  `C:/Python315/python.exe C:/Users/eluithi/.gemini/config/scripts/triad_protocol_orchestrator.py --archive-history`
  `C:/Python315/python.exe C:/Users/eluithi/.gemini/config/scripts/triad_protocol_orchestrator.py --recall "<query>"`
- **Adversarial Silicon Self-Test (4 Hounds, Exit Code 0):**
  `C:/Python315/python.exe C:/Users/eluithi/.gemini/config/scripts/triad_protocol_orchestrator.py --selftest`
