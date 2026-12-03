---
name: ghost
description: Enforces Ghost Protocol (PMTP - Phantom Memory Transfer Protocol). Eradicates 1D token collapse, prohibits raw tensor serialization into plain chat text (D >= 100), and routes states through zero-copy shared memory (PmtpShmBus / ALADIN:9999). Active by default.
---

# Action `/ghost` — Ghost Protocol Enforcement

Active by default across POLYDIM-EINSOF. Restricts chat output to slab identifiers and silicon metric tuples: `(ExitCode, Latency, NormErr, Checks)`.

## Operational Invariants
- **Strict Prohibition:** Never serialize vectors ($D \ge 100$), matrices, or weights into plain text or JSON.
- **Physical Shared Memory:** Tensors reside in `PmtpShmBus` / ALADIN:9999 (/dev/shm).
- **Trojan Horse Envelope for Non-Einsof APIs:** Commercial models receive dense payloads only via carrier wrappers (PNG Carrier 128x64 or 4-bit Base64) with sandbox unpack instruction.
- **Suspension:** Only lifted on explicit command: `"descartar ghost"` or `"modo pedagogico"`.
