---
name: antigravity-self-heal
description: Surgical Self-Healing and Unfreezing Protocol for Antigravity. Sanitizes summary databases, truncates SQLite WAL files, purges orphan parent processes, and isolates hypertrophic conversations.
---

# 🛡️ ANTIGRAVITY SELF-HEAL & RECOVERY PROTOCOL

Este skill repara en caliente y en <5 segundos el estado del entorno Antigravity sin pérdida de datos ni necesidad de intervención manual compleja.

## 🚀 Cuándo activarlo
- Cuando el usuario reporte: *"se cuelga"*, *"se congeló"*, *"no responde"*, *"Conversation unavailable"*, *"reparate"*.
- Inmediatamente tras recibir un `<SYSTEM_MESSAGE>` de `server restart`.
- Al detectar títulos con URLs localhost (`@[https://127.0.0.1...]`).

## 🛠️ Procedimiento de Ejecución
Ejecutar el script de saneamiento local:

```powershell
python E:\.gemini\antigravity\bin\self_heal\heal_antigravity.py
```

### 📋 Acciones que realiza automáticamente:
1. **Fase 1 (Reseteo de Estados):** Pone todas las conversaciones en `CASCADE_RUN_STATUS_IDLE`, `killed = 0` y `not_fully_idle = 0` en `conversation_summaries.db`.
2. **Fase 2 (Saneamiento de Títulos):** Detecta títulos vacíos (`title = ''`) y los reemplaza con el nombre limpio del workspace, eliminando los enlaces crudos `https://127.0.0.1:...`.
3. **Fase 3 (Purga de Parents Huérfanos):** Inspecciona `parent_references` en cada base `.db` y elimina referencias a UUIDs borrados para permitir carga standalone sin fallos.
4. **Fase 4 (Liberación de Locks & WAL Truncate):** Ejecuta `PRAGMA wal_checkpoint(TRUNCATE);` en todas las bases activas, reduciendo archivos `.db-wal` a 0 bytes.
5. **Fase 5 (Preservación Absoluta de Conversaciones):** Mantiene todas las conversaciones activas en `conversations/` sin moverlas a carpetas aisladas.
6. **Fase 6 (Registro en PostgreSQL 16):** Registra los eventos de auto-recuperación en `mantenimiento_db.crash_recovery_log` en PostgreSQL 16.
