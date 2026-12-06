#!/usr/bin/env python3
"""
MCP Kaggle Compute v1.1 (Portable & Sanitized)
==============================================
Servidor MCP para enviar y monitorear kernels en GPU/TPU de Kaggle sin rutas Windows hardcodeadas.
"""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
try:
    from mcp.server.mcpserver import MCPServer as FastMCP
except ImportError:
    from mcp.server.fastmcp import FastMCP

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

server = FastMCP("Antigravity-Kaggle-Compute")

KAGGLE_DIR = Path.home() / ".kaggle"
KAGGLE_DIR.mkdir(parents=True, exist_ok=True)
WORKSPACE_ROOT = Path(os.environ.get("POLYDIM_WORKSPACE", Path.cwd()))


def _sanitize_kaggle_slug(raw: str, label: str = "username") -> str:
    clean = raw.strip()
    if not re.fullmatch(r"[A-Za-z0-9\-]{1,64}", clean):
        raise ValueError(f"Fail-closed: invalid Kaggle {label} slug '{raw}'")
    return clean


@server.tool(name="check_auth")
def kaggle_check_auth() -> str:
    """Verifica si existen credenciales locales de Kaggle sin imprimir secretos."""
    token_path = KAGGLE_DIR / "access_token"
    json_path = KAGGLE_DIR / "kaggle.json"
    if token_path.exists() or json_path.exists():
        return "[OK] Kaggle credentials found in ~/.kaggle"
    return "[ERROR] Kaggle credentials not configured in ~/.kaggle"


@server.tool(name="run_bench")
def kaggle_run_benchmark(username: str, accelerator: str = "gpu") -> str:
    """Empuja y ejecuta el benchmark usando POLYDIM_WORKSPACE/rutas relativas y slug sanitizado."""
    safe_user = _sanitize_kaggle_slug(username, "username")
    acc = accelerator.strip().lower()
    if acc not in ("gpu", "tpu"):
        raise ValueError("accelerator must be 'gpu' or 'tpu'")

    bench_script = WORKSPACE_ROOT / "benchmark_polydim_hardware.py"
    if not bench_script.exists():
        return f"[ERROR] Benchmark script not found at {bench_script}"

    work_dir = WORKSPACE_ROOT / "kaggle_kernel"
    work_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(bench_script, work_dir / "benchmark_polydim_hardware.py")

    meta = {
        "id": f"{safe_user}/polydim-hardware-benchmark-{acc}",
        "title": f"polydim-hardware-benchmark-{acc}",
        "code_file": "benchmark_polydim_hardware.py",
        "language": "python",
        "kernel_type": "script",
        "is_private": True,
        "enable_gpu": acc == "gpu",
        "enable_tpu": acc == "tpu",
        "enable_internet": True,
    }
    (work_dir / "kernel-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    try:
        res = subprocess.run(
            [sys.executable, "-m", "kaggle", "kernels", "push", "-p", str(work_dir)],
            capture_output=True,
            text=True,
            check=True,
            timeout=120,
        )
        return f"[OK] Kernel pushed:\n{res.stdout.strip()}"
    except subprocess.TimeoutExpired:
        return "[ERROR] kaggle kernels push timed out (120s)"
    except subprocess.CalledProcessError as exc:
        return f"[ERROR] kaggle push failed (rc={exc.returncode}): {exc.stderr.strip()}"


@server.tool(name="pull_results")
def kaggle_pull_results(username: str, accelerator: str = "gpu") -> str:
    """Descarga outputs a POLYDIM_WORKSPACE/eval_logs/kaggle_results."""
    safe_user = _sanitize_kaggle_slug(username, "username")
    acc = accelerator.strip().lower()
    if acc not in ("gpu", "tpu"):
        raise ValueError("accelerator must be 'gpu' or 'tpu'")
    out_dir = WORKSPACE_ROOT / "eval_logs" / "kaggle_results"
    out_dir.mkdir(parents=True, exist_ok=True)
    kernel_id = f"{safe_user}/polydim-hardware-benchmark-{acc}"
    try:
        res = subprocess.run(
            [sys.executable, "-m", "kaggle", "kernels", "output", kernel_id, "-p", str(out_dir)],
            capture_output=True,
            text=True,
            check=True,
            timeout=120,
        )
        return f"[OK] Results pulled to {out_dir}:\n{res.stdout.strip()}"
    except Exception as exc:
        return f"[ERROR] kaggle output pull failed: {type(exc).__name__}"
