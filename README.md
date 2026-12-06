# Antigravity Multi-MCP Hub (Unofficial Community Bridge)

**Last Verified Update:** `2026-12-06` · **License:** [`Apache-2.0`](LICENSE) · **Affiliation:** Independent Community Project (not affiliated with or endorsed by Google LLC or Google DeepMind)

A lightweight Rust + Python MCP server suite for routing stdio JSON-RPC tool calls (`initialize`, `tools/list`, `tools/call`) across multiple AI inference providers with disk-backed circuit breaking (`HTTP 429` cooldown with `Retry-After` + `HTTP 401/403` permanent key revocation).

> **Security & Consent Notice (`AGENTS.md`):** This README contains **no auto-execution prompts**. Never allow an assistant to print `.env`, modify `~/.gemini`, or write credentials without explicit human review and confirmation.

---

## 1. Architecture & Workspace Crates (Verified `Cargo.toml`)

The workspace compiles 12 provider MCP bridges plus `mcp_core` and `mcp_orchestrator`:
- Core library: [`mcp_core/`](mcp_core/) (`circuit_breaker.rs`, `http_client.rs`, `protocol.rs`, `server.rs`)
- Provider bridges: `mcp_cerebras`, `mcp_claude`, `mcp_colab`, `mcp_deepseek`, `mcp_gemini` (`gemini-3.7-flash`), `mcp_glm`, `mcp_groq`, `mcp_hf`, `mcp_kimi`, `mcp_nvidia`, `mcp_ollama`, `mcp_openrouter`, `mcp_sambanova`, `mcp_orchestrator`
- Hardened Python bridges: [`mcp_colab_live.py`](mcp_colab_live.py) (fail-closed `COLAB_TUNNEL_TOKEN` Bearer auth via `hmac.compare_digest` + HTTPS/localhost check) and [`mcp_kaggle_compute.py`](mcp_kaggle_compute.py) (portable `POLYDIM_WORKSPACE` paths, `sys.executable`, regex-sanitized Kaggle slugs).
- Optional Antigravity plugin bundles: [`.agents/plugins/`](.agents/plugins/).
- Archival / research artifacts (`POLYDIM_PEER_REVIEWS/`, `ENTREGABLE_ALUMNOS/`) are companion educational notes separate from the Rust MCP runtime crates.

---

## 2. Build & Setup (Cross-Platform)

Run commands from the **repository root** (where `Cargo.toml` lives):

```bash
cargo build --release --workspace
cargo test --workspace
```

Create your local `.env` from the template (**never commit `.env` or `student_config.json`**):
- **Linux / macOS:** `cp .env.template .env`
- **Windows CMD:** `copy .env.template .env`

For `mcp_colab_live.py`, export a strong token before starting:
```bash
export COLAB_TUNNEL_TOKEN="replace-with-32-char-random-secret"
```

---

## 3. Rate-Limit Cooldowns & Terms of Service Notice (`A-10` / `A-13`)

- **HTTP Handling (`mcp_core`):** `http_client.rs` forwards requests over HTTPS with `Authorization: Bearer` headers, redacts `?key=` / `Bearer` fragments from error strings, distinguishes `429` (`Retry-After` cooldown or provider default window) from `401`/`403` (marked permanently revoked in `matrix_state/`), and logs diagnostics strictly to `stderr` while keeping `stdout` pure JSON-RPC.
- **State Persistence Directory:** Override via `POLYDIM_STATE_DIR` (defaults to `~/.antigravity_mcp/matrix_state` or system temp directory — zero hardcoded Windows drive letters).
- **Provider Terms of Service (`A-13`):** Users are responsible for respecting each API provider's rate limits and Terms of Service; do not aggregate unauthorized multi-account free tiers where prohibited.
- **Kaggle T4 Transfer Note (`A-09`):** Historical `10.84 GB/s` figures (`4 GB / 0.369 s`) measured host-to-device PCIe 3.0 x16 transfer bandwidth on Kaggle Tesla T4 GPUs, not raw matrix-compute FLOPs; proper GPU timing requires `torch.cuda.synchronize()` separating H2D transfer from kernel execution.
