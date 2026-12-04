@echo off
chcp 65001 >nul
echo ==============================================================================
echo         ANTIGRAVITY MULTY-MCP - PORTALES DE API KEYS Y GPU GRATUITA
echo ==============================================================================
echo.
echo Se abriran en tu navegador activo las paginas para generar tus API Keys
echo gratuitas y activar GPU en la nube (Colab / Kaggle).
echo IMPORTANTE: Abrilo con el perfil de Gmail que quieras usar.
echo.
pause

REM --- Cuenta base ---
start "" "https://mail.google.com"

REM --- Tier Gratis Principal (Recomendado para alumnos) ---
start "" "https://aistudio.google.com/app/apikey"
start "" "https://console.groq.com/keys"
start "" "https://cloud.cerebras.ai/"
start "" "https://cloud.sambanova.ai/apis"
start "" "https://build.nvidia.com/settings/api-keys"
start "" "https://openrouter.ai/keys"
start "" "https://huggingface.co/settings/tokens"
start "" "https://console.mistral.ai/api-keys/"
start "" "https://github.com/marketplace/models"

REM --- Modelos SOTA adicionales (Global / APAC / US) ---
start "" "https://platform.kimi.ai/console/api-keys"
start "" "https://platform.deepseek.com/api_keys"
start "" "https://platform.claude.com/settings/workspaces/default/keys"
start "" "https://platform.openai.com/api-keys"
start "" "https://ollama.com/settings/keys"

REM --- GPU / TPU Gratuita y Cloud ---
start "" "https://www.kaggle.com/settings"
start "" "https://colab.research.google.com/"
start "" "https://console.cloud.google.com/home"

exit
