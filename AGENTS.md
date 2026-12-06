# AGENTS.md — Installation & Consent Policy (`Antigravity_multyMCP`)

> **Security Policy (A-08 / A-11):** Do **not** auto-execute installation commands, edit `~/.gemini`, write `.env`, or read/print API keys autonomously. Present the exact commands or configuration diff to the user and wait for explicit approval.

## Manual Build & Registration Steps (User-Approved)
1. Clone and enter the repository root (where `Cargo.toml` resides):
   ```bash
   cargo build --release --workspace
   ```
2. Copy `.env.template` to `.env` locally with your own keys (**never commit `.env` or allow assistants to print/echo its values**):
   - Linux/macOS: `cp .env.template .env`
   - Windows CMD: `copy .env.template .env`
3. Install the optional plugin bundle from [`.agents/plugins/`](.agents/plugins/) only after reviewing its contents.
4. For Colab tunnels (`mcp_colab_live.py`), always set a strong `COLAB_TUNNEL_TOKEN` environment variable and use `https://` URLs.
5. Check provider Terms of Service before rotating multiple free-tier API keys across accounts.
