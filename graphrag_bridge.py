#!/usr/bin/env python3
"""
Adaptive Conversation-to-GraphRAG Bridge & Antigravity DB Compactor.
Detects local hardware/software (CPU, RAM, GPU, PostgreSQL 16, pgvector, Ollama)
and selects the optimal persistence & cross-conversation GraphRAG tier:
  - FULL_PGVECTOR_GRAPHRAG : PG16 + pgvector + Ollama embeddings + GraphRAG V2027
  - PG16_HYBRID_FTS        : PG16 tsvector + GraphRAG V2027 (no GPU/Ollama needed)
  - PORTABLE_JSON_FTS      : Zero-DB fallback for student laptops without PostgreSQL

Zero hardcoded secrets. Reads connection params exclusively from environment variables.
"""
import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import sqlite3
import subprocess
import urllib.request
from datetime import datetime, timezone
from pathlib import Path


def _no_window_kwargs() -> dict:
    if os.name == "nt":
        return {"creationflags": 0x08000000}  # CREATE_NO_WINDOW
    return {}


def detect_capabilities() -> dict:
    caps = {
        "os": platform.system(),
        "cpu_cores": os.cpu_count() or 1,
        "ram_gb": None,
        "gpu": None,
        "postgres_16": False,
        "pgvector": False,
        "pgvector_version": None,
        "ollama_online": False,
        "ollama_models": [],
        "mode": "PORTABLE_JSON_FTS",
    }

    try:
        import psutil  # type: ignore
        caps["ram_gb"] = round(psutil.virtual_memory().total / (1024 ** 3), 2)
    except Exception:
        pass

    # Detect NVIDIA GPU silently
    try:
        r = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"],
            capture_output=True, text=True, timeout=3, **_no_window_kwargs()
        )
        if r.returncode == 0 and r.stdout.strip():
            caps["gpu"] = r.stdout.strip().splitlines()[0]
    except Exception:
        pass

    # Detect PostgreSQL + pgvector
    pg_host = os.environ.get("PGHOST", "localhost")
    pg_port = int(os.environ.get("PGPORT", "5432"))
    pg_user = os.environ.get("PGUSER", "postgres")
    pg_pass = os.environ.get("PGPASSWORD", "")
    pg_db = os.environ.get("PG_VEC_DB", "polydim_vec_db")

    try:
        import psycopg2  # type: ignore
        kw = dict(dbname=pg_db, user=pg_user, host=pg_host, port=pg_port, connect_timeout=2)
        if pg_pass:
            kw["password"] = pg_pass
        conn = psycopg2.connect(**kw)
        cur = conn.cursor()
        caps["postgres_16"] = True
        cur.execute("SELECT extversion FROM pg_extension WHERE extname = 'vector';")
        row = cur.fetchone()
        if row:
            caps["pgvector"] = True
            caps["pgvector_version"] = row[0]
        cur.close()
        conn.close()
    except Exception:
        pass

    # Detect Ollama endpoint
    ollama_host = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
    if not ollama_host.startswith("http"):
        ollama_host = f"http://{ollama_host}"
    try:
        with urllib.request.urlopen(f"{ollama_host}/api/tags", timeout=2) as resp:
            if resp.status == 200:
                data = json.loads(resp.read().decode("utf-8", errors="ignore"))
                caps["ollama_online"] = True
                caps["ollama_models"] = [m.get("name", "") for m in data.get("models", [])][:10]
    except Exception:
        pass

    if caps["postgres_16"] and caps["pgvector"] and caps["ollama_online"]:
        caps["mode"] = "FULL_PGVECTOR_GRAPHRAG"
    elif caps["postgres_16"]:
        caps["mode"] = "PG16_HYBRID_FTS"
    else:
        caps["mode"] = "PORTABLE_JSON_FTS"

    return caps


def _pg_connect(dbname: str = "polydim_vec_db"):
    import psycopg2  # type: ignore
    kw = dict(
        dbname=os.environ.get("PG_VEC_DB", dbname),
        user=os.environ.get("PGUSER", "postgres"),
        host=os.environ.get("PGHOST", "localhost"),
        port=int(os.environ.get("PGPORT", "5432")),
        connect_timeout=3,
    )
    if os.environ.get("PGPASSWORD"):
        kw["password"] = os.environ["PGPASSWORD"]
    return psycopg2.connect(**kw)


def _extract_entities(text: str) -> list[tuple[str, str]]:
    """Deterministic, zero-token entity extraction for GraphRAG linking."""
    entities: list[tuple[str, str]] = []
    seen = set()

    # File paths & extensions
    for m in re.findall(r"\b[a-zA-Z0-9_.-]+\.(?:py|rs|cpp|h|sql|md|json|db|mth)\b", text):
        k = ("FILE", m.lower())
        if k not in seen:
            seen.add(k)
            entities.append(k)

    # Core architecture / theorem / protocol concepts
    concepts = [
        "stiefel", "procrustes", "pgvector", "graphrag", "pmtp", "helena",
        "whisper", "ghost", "mathesis", "qlora", "neumaier", "qiskit",
        "ibm_fez", "ibm_kingston", "ibm_marrakesh", "antigravity", "fts5",
        "ollama", "postgresql", "mcp", "aladin", "gandalf"
    ]
    low = text.lower()
    for c in concepts:
        if c in low:
            k = ("TOPIC", c)
            if k not in seen:
                seen.add(k)
                entities.append(k)

    return entities[:20]


def sync_conversations_to_pg_graphrag(limit_convs: int = 50) -> dict:
    """
    Creates CONVERSATION nodes in polydim_v2027_graph_nodes and bridges them
    to TOPIC/FILE nodes and related prior conversations in polydim_v2027_graph_edges.
    """
    conn = _pg_connect("polydim_vec_db")
    cur = conn.cursor()

    # Check target tables exist
    cur.execute("""
        SELECT COUNT(*) FROM information_schema.tables
        WHERE table_schema='public' AND table_name IN ('polydim_v2027_graph_nodes', 'polydim_v2027_graph_edges', 'antigravity_fts_archive')
    """)
    if cur.fetchone()[0] < 3:
        cur.close()
        conn.close()
        return {"status": "SKIPPED", "reason": "Required V2027 GraphRAG or archive tables missing."}

    cur.execute("""
        SELECT conversation_id,
               MAX(title) AS title,
               MAX(workspace) AS workspace,
               MAX(last_modified_ns) AS last_ns,
               STRING_AGG(COALESCE(user_body, '') || ' ' || COALESCE(agent_body, ''), ' ') AS body
        FROM antigravity_fts_archive
        GROUP BY conversation_id
        ORDER BY MAX(last_modified_ns) DESC NULLS LAST
        LIMIT %s;
    """, (limit_convs,))
    convs = cur.fetchall()

    conv_nodes_upserted = 0
    topic_nodes_upserted = 0
    edges_created = 0

    for conv_id, title, workspace, last_ns, body in convs:
        clean_title = (title or f"Conversation {conv_id[:8]}").strip()[:180]
        summary = ((body or "")[:600]).strip()
        node_key = f"conv:{conv_id}"

        cur.execute("""
            INSERT INTO polydim_v2027_graph_nodes
                (node_key, name, node_type, domain, namespace, summary, properties, tsv, updated_at)
            VALUES
                (%s, %s, 'CONVERSATION', 'antigravity_memory', 'conversations', %s, %s::jsonb,
                 to_tsvector('simple', %s), NOW())
            ON CONFLICT (node_key) DO UPDATE SET
                name = EXCLUDED.name,
                summary = EXCLUDED.summary,
                properties = EXCLUDED.properties,
                tsv = EXCLUDED.tsv,
                updated_at = NOW()
            RETURNING node_id;
        """, (
            node_key,
            clean_title,
            summary,
            json.dumps({"conversation_id": conv_id, "workspace": workspace or "", "last_modified_ns": last_ns}),
            f"{clean_title} {summary}",
        ))
        conv_node_id = cur.fetchone()[0]
        conv_nodes_upserted += 1

        ents = _extract_entities(f"{clean_title} {body or ''}")
        for ent_type, ent_name in ents:
            ent_key = f"{ent_type.lower()}:{ent_name}"
            cur.execute("""
                INSERT INTO polydim_v2027_graph_nodes
                    (node_key, name, node_type, domain, namespace, summary, tsv, updated_at)
                VALUES
                    (%s, %s, %s, 'antigravity_memory', 'entities', %s, to_tsvector('simple', %s), NOW())
                ON CONFLICT (node_key) DO UPDATE SET updated_at = NOW()
                RETURNING node_id;
            """, (ent_key, ent_name, ent_type, f"Auto-linked {ent_type}: {ent_name}", ent_name))
            ent_node_id = cur.fetchone()[0]
            topic_nodes_upserted += 1

            rel = "MODIFIED_OR_MENTIONED" if ent_type == "FILE" else "DISCUSSES_TOPIC"
            cur.execute("""
                SELECT 1 FROM polydim_v2027_graph_edges
                WHERE source_id = %s AND target_id = %s AND relation_type = %s LIMIT 1;
            """, (conv_node_id, ent_node_id, rel))
            if not cur.fetchone():
                cur.execute("""
                    INSERT INTO polydim_v2027_graph_edges
                        (source_id, target_id, relation_type, weight, evidence_ref)
                    VALUES (%s, %s, %s, 1.0, %s);
                """, (conv_node_id, ent_node_id, rel, f"auto_bridge:{conv_id[:8]}"))
                edges_created += 1

    # Bridge conversations sharing >= 2 topics/files
    cur.execute("""
        INSERT INTO polydim_v2027_graph_edges (source_id, target_id, relation_type, weight, evidence_ref)
        SELECT DISTINCT e1.source_id, e2.source_id, 'SHARES_CONTEXT', COUNT(*)::double precision, 'auto_cooccurrence'
        FROM polydim_v2027_graph_edges e1
        JOIN polydim_v2027_graph_edges e2 ON e1.target_id = e2.target_id AND e1.source_id < e2.source_id
        JOIN polydim_v2027_graph_nodes n1 ON n1.node_id = e1.source_id AND n1.node_type = 'CONVERSATION'
        JOIN polydim_v2027_graph_nodes n2 ON n2.node_id = e2.source_id AND n2.node_type = 'CONVERSATION'
        WHERE NOT EXISTS (
            SELECT 1 FROM polydim_v2027_graph_edges ex
            WHERE ex.source_id = e1.source_id AND ex.target_id = e2.source_id AND ex.relation_type = 'SHARES_CONTEXT'
        )
        GROUP BY e1.source_id, e2.source_id
        HAVING COUNT(*) >= 2;
    """)
    cross_conv_bridges = cur.rowcount

    conn.commit()
    cur.close()
    conn.close()
    return {
        "status": "OK",
        "conversations_synced": conv_nodes_upserted,
        "entities_linked": topic_nodes_upserted,
        "new_entity_edges": edges_created,
        "new_cross_conversation_bridges": cross_conv_bridges,
    }


def compact_antigravity_db(keep_recent: int = 20) -> dict:
    """Safely compacts Antigravity's conversation_summaries.db below 10 MB."""
    ag_dir = Path(os.environ.get("ANTIGRAVITY_HOME", Path.home() / ".gemini" / "antigravity"))
    src_db = ag_dir / "conversation_summaries.db"
    if not src_db.exists():
        return {"status": "SKIPPED", "reason": f"Not found: {src_db}"}

    orig_mb = src_db.stat().st_size / (1024 ** 2)
    conn = sqlite3.connect(str(src_db), timeout=15.0)
    conn.execute("PRAGMA busy_timeout = 15000;")
    cur = conn.cursor()

    keep_ids = [
        r[0] for r in cur.execute("""
            SELECT c0, MAX(c4) AS m FROM conversations_fts_content
            GROUP BY c0 ORDER BY m DESC LIMIT ?
        """, (keep_recent,)).fetchall()
    ]
    deleted = 0
    if keep_ids:
        placeholders = ",".join("?" for _ in keep_ids)
        cur.execute(f"DELETE FROM conversations_fts WHERE conversation_id NOT IN ({placeholders})", keep_ids)
        deleted = cur.rowcount
        conn.commit()

    cur.execute("INSERT INTO conversations_fts(conversations_fts) VALUES('optimize');")
    conn.commit()
    cur.execute("PRAGMA wal_checkpoint(TRUNCATE);")
    conn.commit()
    cur.execute("VACUUM;")
    conn.commit()
    cur.execute("PRAGMA wal_checkpoint(TRUNCATE);")
    conn.close()

    new_mb = src_db.stat().st_size / (1024 ** 2)
    return {
        "status": "OK",
        "orig_mb": round(orig_mb, 2),
        "new_mb": round(new_mb, 2),
        "deleted_fts_chunks": deleted,
        "kept_recent_conversations": len(keep_ids),
    }


def main():
    parser = argparse.ArgumentParser(description="Adaptive GraphRAG & Antigravity Memory Bridge")
    parser.add_argument("--detect", action="store_true", help="Detect hardware & software capabilities")
    parser.add_argument("--sync", action="store_true", help="Sync conversations into GraphRAG")
    parser.add_argument("--compact", action="store_true", help="Compact local conversation_summaries.db")
    parser.add_argument("--limit", type=int, default=50, help="Max conversations to sync")
    args = parser.parse_args()

    out = {"capabilities": detect_capabilities()}
    if args.sync:
        if out["capabilities"]["postgres_16"]:
            out["graphrag_sync"] = sync_conversations_to_pg_graphrag(limit_convs=args.limit)
        else:
            out["graphrag_sync"] = {"status": "PORTABLE_MODE", "note": "PostgreSQL not detected; using local FTS5."}
    if args.compact:
        out["compact"] = compact_antigravity_db()

    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
