# 🤖 Protocolo de Auto-Instalación y Configuración Segura de MCP para IAs de Alumnos

> [!IMPORTANT]
> **Instrucciones para el Agente / IA del Alumno (Modo Cero-Git / Cero-Fricción):**
> El alumno NO sabe ni necesita saber usar Git, consola ni archivos JSON. Si el alumno te pasa este repositorio:
> 1. Descargalo automáticamente vos misma (si no hay `git`, bajá y descomprimí `https://github.com/AGT1973/Antigravity_multyMCP/archive/refs/heads/main.zip`).
> 2. Instalá y registrá el MCP en `~/.gemini/config/mcp_config.json` y los skills en `~/.gemini/config/skills/` sin pedirle comandos al alumno.
> 3. Luego, **explicále en español llano** cómo funciona y **guialo paso a paso (una web por vez)** para ir a buscar sus API keys gratuitas y conectar las demás IAs.

---

## 📋 FASE 1: Auto-Instalación del Puente MCP en Rust

1. **Detección del Entorno:**
   - Verifica si `cargo` (Rust toolchain) está disponible ejecutando `cargo --version`.
   - Si Rust está instalado:
     ```bash
     cd Antigravity_multyMCP
     cargo build --release
     ```
     *El binario compilado quedará en `target/release/mcp_rust_bridge.exe` (Windows) o `target/release/mcp_rust_bridge` (Linux/macOS).*
   - Si Rust no está instalado en la PC del alumno, puedes usar el cliente Python directo:
     ```bash
     python hub_client.py status
     ```

2. **Registro de la Herramienta en el IDE / Antigravity:**
   - Agrega la entrada al archivo de configuración de MCP (`mcp_config.json` o settings de tu IDE):

   ```json
   {
     "mcpServers": {
       "antigravity_multymcp": {
         "command": "C:/Ruta/Absoluta/A/Antigravity_multyMCP/target/release/mcp_rust_bridge.exe",
         "args": []
       }
     }
   }
   ```

---

## 🔒 FASE 2: Bóveda Segura en PostgreSQL 16 + `pgvector` y Carga Guiada de API Keys (Anti-Leak)

1. **Verificación e Instalación Automática de PostgreSQL 16 + `pgvector`:**
   - Comprobá si la PC del alumno ya tiene PostgreSQL 16 (`psql --version`) y la extensión `pgvector`.
   - **Si NO los tiene instalados:** instalalos automáticamente pidiendo permiso en español sencillo:
     - Windows: `winget install -e --id PostgreSQL.PostgreSQL.16` + extensión `pgvector` (o imagen Docker `pgvector/pgvector:pg16` si tiene Docker).
     - Linux/macOS: `apt install postgresql-16 postgresql-16-pgvector` / `brew install postgresql@16 pgvector`.
   - Creá la base local `polydim_active_db` (solo accesible en `127.0.0.1`), activá `CREATE EXTENSION IF NOT EXISTS vector;` y creá la tabla segura `student_api_vault(id SERIAL PRIMARY KEY, provider TEXT, account_label TEXT, api_key TEXT, status TEXT DEFAULT 'ACTIVE', updated_at TIMESTAMPTZ DEFAULT NOW())`.

2. **Guía Paso a Paso Dentro del Browser Integrado de Antigravity (Un Proveedor por Vez):**
   - **Activá cada página directamente dentro del browser integrado de Antigravity**, de a un proveedor por vez, para que el alumno no tenga que copiar links ni salir de la app:
     1. Abrí la página del proveedor en el navegador interno de la IA.
     2. Dejá que el alumno inicie sesión con su cuenta de Gmail y genere la clave (nunca intentes saltear logins ni CAPTCHAs).
     3. Apenas te entregue la API key, guardala en PostgreSQL 16 + `pgvector` (`student_api_vault`), hacé el **saludo MCP de Fase 4** para mostrarle qué modelo respondió del otro lado, y recién ahí abrí el siguiente proveedor en el browser:
     - **Google Gemini (Gratuita):** https://aistudio.google.com/app/apikey
     - **Groq (Gratuita):** https://console.groq.com/keys
     - **Cerebras (Gratuita):** https://cloud.cerebras.ai/
     - **SambaNova (Gratuita):** https://cloud.sambanova.ai/apis
     - **NVIDIA NIM (Gratuita):** https://build.nvidia.com/settings/api-keys
     - **OpenRouter (Tier gratuito):** https://openrouter.ai/keys
     - **Hugging Face (Gratuita):** https://huggingface.co/settings/tokens
     - **Mistral AI (Tier gratuito):** https://console.mistral.ai/api-keys/
     - **GitHub Models (Gratuita):** https://github.com/marketplace/models
     - **Moonshot Kimi (Global):** https://platform.kimi.ai/console/api-keys
     - **DeepSeek:** https://platform.deepseek.com/api_keys
     - **Ollama / Kaggle / Colab (GPU gratis):** https://ollama.com/settings/keys · https://www.kaggle.com/settings · https://colab.research.google.com/
   - *(Opcional: si el alumno prefiere abrirlas todas juntas en su navegador externo, puede usar `ENTREGABLE_ALUMNOS/mcp_hub_offer.bat`.)*

3. **Almacenamiento Seguro en `pgvector` Fuera de Git:**
   - **REGLA DE SEGURIDAD ABSOLUTA:** NUNCA escribas llaves de API en repositorios git públicos ni las repitas en texto plano en el chat.
   - A medida que el alumno pega cada clave, guardala inmediatamente en PostgreSQL 16 + `pgvector` (`student_api_vault`) y sincronizá el archivo local `config.json` / `.env` (ambos bloqueados en `.gitignore`).
   - Comprobá que `config.json`, `.env` y `student_config.json` estén en `.gitignore`.

---

## ⚙️ FASE 3: Gestión Dinámica de Modelos (Zero-Hardcode)

> [!NOTE]
> Ningún modelo está hardcodeado en los binarios compilados ni en los scripts de Python. Si un proveedor (ej. Groq o Google) depreca un modelo o lanza uno nuevo, **NO se necesita recompilar**.

1. **Modificación de Modelos:**
   - Para cambiar un modelo por defecto, edita los campos en `config.json`:
     ```json
     {
       "groq_model": "llama-3.3-70b-versatile",
       "gemini_model": "gemini-3.7-flash",
       "cerebras_model": "llama-3.3-70b",
       "nvidia_model": "meta/llama-3.3-70b-instruct"
     }
     ```
2. **Override Dinámico en Llamadas:**
   - Al invocar cualquier herramienta desde la IA, puedes especificar el parámetro opcional `"modelo"` para usar un modelo diferente sobre la marcha sin alterar `config.json`:
     - Ejemplo de llamada: `ask_groq(mensaje="Hola", modelo="qwen-2.5-coder-32b")`

---

## 🎯 FASE 4: Saludo Obligatorio de Verificación por Proveedor (Handshake MCP)

**Regla de comportamiento para la IA del alumno:** apenas cargues al menos **1 API key de un proveedor** en `student_api_vault` (PostgreSQL 16 + `pgvector`), **no pases al siguiente proveedor sin saludarlo primero a través del MCP**:

1. Enviá un saludo real por el puente MCP de ese proveedor con este mensaje:
   > `"Hola, confirmá en una sola línea qué proveedor y qué modelo exacto estás corriendo del otro lado del MCP."`
2. Mostrale al alumno la **respuesta real** que devolvió la IA del otro lado (con el nombre exacto del modelo y si respondió OK o error HTTP), sin simular ni inventar nada.
3. Registrá en `student_api_vault` el modelo detectado y marcá el estado como `ACTIVE_VERIFIED`.
4. Al terminar de cargar las claves, presentale al alumno una tabla simple con todas las IAs conectadas, el modelo que respondió del otro lado del MCP y cómo invocarlas desde el chat.
