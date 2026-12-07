use reqwest::Client;
use serde_json::{json, Value};
use std::error::Error;
use std::time::Duration;

fn redact_sensitive(input: &str) -> String {
    let mut out = input.to_string();
    for needle in ["key=", "api_key=", "Bearer "] {
        if let Some(idx) = out.find(needle) {
            let prefix_end = idx + needle.len();
            let suffix_end = out[prefix_end..]
                .find(|c: char| c == '&' || c.is_whitespace() || c == '"')
                .map(|o| prefix_end + o)
                .unwrap_or(out.len());
            out.replace_range(prefix_end..suffix_end, "[REDACTED]");
        }
    }
    out
}

pub async fn execute_openai_compatible(
    url: &str,
    model: &str,
    api_key: &str,
    prompt: &str,
) -> Result<String, Box<dyn Error>> {
    let parsed_url = reqwest::Url::parse(url).map_err(|_| "Invalid target URL")?;
    if parsed_url.scheme() != "https" {
        return Err("Only HTTPS URLs are allowed".into());
    }
    let host = parsed_url
        .host_str()
        .ok_or("URL missing host")?
        .to_ascii_lowercase();

    let client = Client::builder()
        .https_only(true)
        .timeout(Duration::from_secs(60))
        .build()?;

    let mut request_body = json!({
        "model": model,
        "messages": [
            {"role": "user", "content": prompt}
        ]
    });

    let is_anthropic = host == "anthropic.com" || host.ends_with(".anthropic.com");
    let is_moonshot = host == "moonshot.cn" || host.ends_with(".moonshot.cn")
        || host == "moonshot.ai" || host.ends_with(".moonshot.ai");

    if !is_anthropic {
        let temp = if is_moonshot { 1.0 } else { 0.0 };
        request_body["temperature"] = json!(temp);
    }

    let project_id = std::env::var("KIMI_PROJECT_ID").unwrap_or_else(|_| "default".to_string());

    let res = client
        .post(url)
        .header("Authorization", format!("Bearer {}", api_key))
        .header("Content-Type", "application/json")
        .header("User-Agent", "Antigravity-Community-MCP/2.0")
        .header("X-Moonshot-Project-ID", &project_id)
        .json(&request_body)
        .send()
        .await
        .map_err(|e| redact_sensitive(&e.to_string()))?;

    let status = res.status();

    if status.as_u16() == 429 {
        let retry_after = res
            .headers()
            .get("retry-after")
            .and_then(|v| v.to_str().ok())
            .and_then(|s| s.trim().parse::<u64>().ok());
        return match retry_after {
            Some(secs) => Err(format!("HTTP 429: Retry-After={}", secs).into()),
            None => Err("HTTP 429: Too Many Requests / Quota Exhausted".into()),
        };
    }

    if status.as_u16() == 401 || status.as_u16() == 403 {
        return Err(format!("HTTP {}: Auth Invalid or Revoked", status.as_u16()).into());
    }

    if !status.is_success() {
        let err_text = res.text().await.unwrap_or_default();
        return Err(format!("HTTP Error {}: {}", status, redact_sensitive(&err_text)).into());
    }

    let json_res: Value = res.json().await?;
    let msg = &json_res["choices"][0]["message"];
    let content = msg["content"]
        .as_str()
        .or_else(|| msg["reasoning"].as_str())
        .unwrap_or("Empty response")
        .to_string();

    Ok(content)
}
