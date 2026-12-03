use mcp_core::server::{ProviderConfig, run_server};
use std::env;
use std::sync::OnceLock;

static OLLAMA_URL: OnceLock<String> = OnceLock::new();

struct OllamaProvider;

impl ProviderConfig for OllamaProvider {
    fn name(&self) -> &str {
        "reason_with_ollama"
    }

    fn description(&self) -> &str {
        "Delegate to Ollama node (Windows Local 127.0.0.1 or Remote ALADIN 192.168.100.21) for free open-weights inference."
    }

    fn env_prefix(&self) -> &str {
        "OLLAMA_API_KEY"
    }

    fn api_url(&self) -> &str {
        OLLAMA_URL.get_or_init(|| {
            let host = env::var("OLLAMA_HOST").unwrap_or_else(|_| "http://127.0.0.1:11434".to_string());
            format!("{}/v1/chat/completions", host.trim_end_matches('/'))
        })
    }

    fn default_model(&self) -> &str {
        "qwen2.5:7b"
    }
}

#[tokio::main]
async fn main() {
    // Si no está seteada OLLAMA_API_KEY, definir dummy para el KeyMatrix
    if env::var("OLLAMA_API_KEY").is_err() {
        env::set_var("OLLAMA_API_KEY", "ollama-local");
    }
    run_server(OllamaProvider).await;
}
