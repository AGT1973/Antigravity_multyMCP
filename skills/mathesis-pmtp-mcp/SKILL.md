---
name: mathesis-pmtp-mcp
description: Pure stdio JSON-RPC 2.0 MCP server and protocol for Stiefel manifold order-4 projection, Lindblad-TREX inversion, Mathesis (.mth) compilation, hybrid QPU bridges, Atelier bimodal audio, and zero-copy PMTP tensor transfer.
---

# Skill: Mathesis & PMTP MCP Server (`mathesis_mcp_server.py`)

Documents operation and integration of the sovereign MCP server in `E:\POLYDIM_EINSOF\mathesis_mcp_server.py` (synced on ALADIN: `/home/agt/mathesis_mcp_server.py`).

## Protocol Invariant
- Pure `stdio` JSON-RPC 2.0: All stdout traffic MUST be newline-delimited JSON-RPC messages.
- `print()` to stdout is strictly forbidden; `sys.stdout` redirects to `sys.stderr` on startup.

## Tools Exposed
1. `stiefel_project_and_verify`: Newton-Schulz order-4 polar retraction with Neumaier accumulator and 64B PMTP binary header.
2. `lindblad_trex_inversion`: Inversion of SPAM + Pauli-Lindblad noise channels for IBM Eagle/Heron QPUs.
3. `compile_and_run_mathesis`: Local `.mth` compilation via `mthc.py` into standalone native executables.
4. `qpu_prepare_bridge`: Hybrid quantum bridges for IBM QASM 3.0, Cirq, QuEra AHS, and QIR.
5. `atelier_bimodal_bridge`: Bimodal voice/audio and telemetry conversion into Stiefel frames.
6. `pmtp_mcp_peer_exchange`: Direct zero-copy tensor exchange between MCP instances.
