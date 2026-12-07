use std::env;
use std::fs::{self, File};
use std::io::Read;
use std::path::PathBuf;
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};
use serde::{Deserialize, Serialize};

pub fn compute_key_id(key: &str) -> String {
    let mut h1: u64 = 0xcbf29ce484222325;
    let mut h2: u64 = 0xaf63bd4c8601b7df;
    for &b in key.as_bytes() {
        h1 ^= b as u64;
        h1 = h1.wrapping_mul(0x100000001b3);
        h2 ^= (b ^ 0x5a) as u64;
        h2 = h2.wrapping_mul(0x100000001b3);
    }
    format!("{:016x}{:016x}", h1, h2)
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct KeyState {
    #[serde(skip, default)]
    pub key: String,
    #[serde(default)]
    pub key_id: String,
    pub consumed_at: Option<u64>,
    pub cooldown_seconds: u64,
    pub is_exhausted: bool,
    #[serde(default)]
    pub is_revoked: bool,
    #[serde(skip)]
    pub cooldown_until: Option<Instant>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ProviderMatrixState {
    pub provider_name: String,
    pub keys: Vec<KeyState>,
    pub default_cooldown_seconds: u64,
}

pub struct KeyMatrix {
    #[allow(dead_code)]
    provider_name: String,
    state: ProviderMatrixState,
    state_file_path: PathBuf,
}

impl KeyMatrix {
    pub fn new(env_prefix: &str) -> Self {
        Self::new_with_state_dir(env_prefix, dirs_fallback())
    }

    pub fn new_with_state_dir(env_prefix: &str, mut state_dir: PathBuf) -> Self {
        let provider_name = env_prefix.to_lowercase().replace("_api_key", "");

        let default_cooldown = match provider_name.as_str() {
            "claude" | "anthropic" => 3600,
            "groq" | "cerebras" => 5 * 3600,
            "gemini" | "aistudio" => 24 * 3600,
            "deepseek" => 12 * 3600,
            "kimi" | "moonshot" => 24 * 3600,
            "nvidia" | "nvapi" => 48 * 3600,
            "sambanova" => 6 * 3600,
            "hf" | "huggingface" => 24 * 3600,
            _ => 18000,
        };

        state_dir.push("matrix_state");
        fs::create_dir_all(&state_dir).ok();
        let state_file_path = state_dir.join(format!("{}_state.json", provider_name));

        let mut loaded_state: Option<ProviderMatrixState> = None;
        if state_file_path.exists() {
            if let Ok(mut file) = File::open(&state_file_path) {
                let mut contents = String::new();
                if file.read_to_string(&mut contents).is_ok() {
                    loaded_state = serde_json::from_str(&contents).ok();
                }
            }
        }

        let mut raw_keys = Vec::new();
        for i in 1..=60 {
            if let Ok(key) = env::var(format!("{}_{}", env_prefix, i)) {
                let trimmed = key.trim().to_string();
                if !trimmed.is_empty() && !raw_keys.contains(&trimmed) {
                    raw_keys.push(trimmed);
                }
            }
        }
        if raw_keys.is_empty() {
            if let Ok(key) = env::var(env_prefix) {
                let trimmed = key.trim().to_string();
                if !trimmed.is_empty() {
                    raw_keys.push(trimmed);
                }
            }
        }

        let keys_state = Self::merge_keys(raw_keys, loaded_state.as_ref(), default_cooldown);
        let mut matrix = Self {
            provider_name: provider_name.clone(),
            state: ProviderMatrixState {
                provider_name,
                keys: keys_state,
                default_cooldown_seconds: default_cooldown,
            },
            state_file_path,
        };

        matrix.reorder_keys();
        matrix.save_state();
        matrix
    }

    fn merge_keys(
        raw_keys: Vec<String>,
        loaded_state: Option<&ProviderMatrixState>,
        default_cooldown: u64,
    ) -> Vec<KeyState> {
        let current_time = now_secs();
        let mut keys_state = Vec::new();
        for k in raw_keys {
            let kid = compute_key_id(&k);
            let existing = loaded_state.and_then(|s| {
                s.keys
                    .iter()
                    .find(|ks| (!ks.key_id.is_empty() && ks.key_id == kid) || ks.key == k)
                    .cloned()
            });
            if let Some(mut ks) = existing {
                ks.key = k;
                ks.key_id = kid;
                if ks.is_exhausted && !ks.is_revoked {
                    if let Some(consumed) = ks.consumed_at {
                        let until = consumed.saturating_add(ks.cooldown_seconds);
                        if current_time >= until {
                            ks.is_exhausted = false;
                            ks.consumed_at = None;
                            ks.cooldown_until = None;
                        } else {
                            let rem = (until - current_time).min(365 * 24 * 3600);
                            ks.cooldown_until = Instant::now().checked_add(Duration::from_secs(rem));
                        }
                    }
                }
                keys_state.push(ks);
            } else {
                keys_state.push(KeyState {
                    key: k,
                    key_id: kid,
                    consumed_at: None,
                    cooldown_seconds: default_cooldown,
                    is_exhausted: false,
                    is_revoked: false,
                    cooldown_until: None,
                });
            }
        }
        keys_state
    }

    pub fn reorder_keys(&mut self) {
        let current_time = now_secs();
        let now_mono = Instant::now();

        for ks in &mut self.state.keys {
            if ks.is_revoked {
                ks.is_exhausted = true;
                continue;
            }
            if ks.is_exhausted {
                let recovered_mono = ks.cooldown_until.map(|t| now_mono >= t).unwrap_or(false);
                let recovered_wall = ks
                    .consumed_at
                    .map(|c| current_time >= c.saturating_add(ks.cooldown_seconds))
                    .unwrap_or(false);
                if recovered_mono || (ks.cooldown_until.is_none() && recovered_wall) {
                    ks.is_exhausted = false;
                    ks.consumed_at = None;
                    ks.cooldown_until = None;
                }
            }
        }

        self.state.keys.sort_by(|a, b| {
            match (a.is_revoked, b.is_revoked) {
                (false, true) => return std::cmp::Ordering::Less,
                (true, false) => return std::cmp::Ordering::Greater,
                _ => {}
            }
            match (a.is_exhausted, b.is_exhausted) {
                (false, true) => std::cmp::Ordering::Less,
                (true, false) => std::cmp::Ordering::Greater,
                (false, false) => std::cmp::Ordering::Equal,
                (true, true) => {
                    let eta_a = a.consumed_at.unwrap_or(0).saturating_add(a.cooldown_seconds);
                    let eta_b = b.consumed_at.unwrap_or(0).saturating_add(b.cooldown_seconds);
                    eta_a.cmp(&eta_b)
                }
            }
        });
    }

    pub fn get_current_key(&mut self) -> Option<String> {
        self.reorder_keys();
        self.state
            .keys
            .first()
            .filter(|k| !k.is_exhausted && !k.is_revoked)
            .map(|k| k.key.clone())
    }

    /// Marca cooldown por HTTP 429 usando `Retry-After` (si existe) o `default_cooldown_seconds` + reloj monótono `Instant`.
    pub fn mark_rate_limited(&mut self, failed_key: &str, retry_after_secs: Option<u64>) {
        let current_time = now_secs();
        let now_mono = Instant::now();
        let wait_secs = retry_after_secs
            .unwrap_or(self.state.default_cooldown_seconds)
            .clamp(1, 365 * 24 * 3600);
        if let Some(target) = self.state.keys.iter_mut().find(|k| k.key == failed_key) {
            target.is_exhausted = true;
            target.consumed_at = Some(current_time);
            target.cooldown_seconds = wait_secs;
            target.cooldown_until = now_mono.checked_add(Duration::from_secs(wait_secs));
        }
        self.reorder_keys();
        self.save_state();
    }

    /// Marca clave revocada/inválida de forma permanente (HTTP 401/403), diferenciándola del 429 transitorio.
    pub fn mark_auth_revoked(&mut self, failed_key: &str) {
        if let Some(target) = self.state.keys.iter_mut().find(|k| k.key == failed_key) {
            target.is_revoked = true;
            target.is_exhausted = true;
            target.consumed_at = Some(now_secs());
            target.cooldown_until = None;
        }
        self.reorder_keys();
        self.save_state();
    }

    /// Retrocompatible con callers existentes.
    pub fn mark_failure(&mut self, is_429: bool) {
        if let Some(first_key) = self.state.keys.first().map(|k| k.key.clone()) {
            if is_429 {
                self.mark_rate_limited(&first_key, None);
            }
        }
    }

    pub fn is_available(&mut self) -> bool {
        self.reorder_keys();
        self.state.keys.iter().any(|k| !k.is_exhausted && !k.is_revoked)
    }

    pub fn next_recovery_eta_secs(&mut self) -> Option<u64> {
        self.reorder_keys();
        if self.is_available() {
            return Some(0);
        }
        let now_mono = Instant::now();
        let current_time = now_secs();
        self.state
            .keys
            .iter()
            .filter(|k| k.is_exhausted && !k.is_revoked)
            .filter_map(|k| {
                if let Some(until) = k.cooldown_until {
                    Some(until.saturating_duration_since(now_mono).as_secs())
                } else {
                    k.consumed_at.map(|c| c.saturating_add(k.cooldown_seconds).saturating_sub(current_time))
                }
            })
            .min()
    }

    fn save_state(&self) {
        use std::io::Write;
        if let Ok(serialized) = serde_json::to_string_pretty(&self.state) {
            let tmp_path = std::path::PathBuf::from(format!(
                "{}.{}.{}.tmp",
                self.state_file_path.display(),
                std::process::id(),
                now_secs()
            ));
            if let Ok(mut file) = fs::OpenOptions::new()
                .write(true)
                .create_new(true)
                .open(&tmp_path)
            {
                let wrote = file.write_all(serialized.as_bytes()).is_ok()
                    && file.flush().is_ok()
                    && file.sync_all().is_ok();
                drop(file);
                if wrote {
                    if fs::rename(&tmp_path, &self.state_file_path).is_err() {
                        let _ = fs::remove_file(&tmp_path);
                    }
                } else {
                    let _ = fs::remove_file(&tmp_path);
                }
            }
        }
    }
}

fn now_secs() -> u64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap_or(Duration::from_secs(0))
        .as_secs()
}

fn dirs_fallback() -> PathBuf {
    if let Ok(val) = env::var("POLYDIM_STATE_DIR") {
        if !val.trim().is_empty() {
            return PathBuf::from(val);
        }
    }
    if let Ok(home) = env::var("HOME").or_else(|_| env::var("USERPROFILE")) {
        if !home.trim().is_empty() {
            return PathBuf::from(home).join(".antigravity_mcp");
        }
    }
    env::temp_dir().join("antigravity_mcp")
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn distinguishes_401_revoked_from_429_retry_after_and_persists() {
        let tmp = env::temp_dir().join(format!("mcp_cb_test_{}", std::process::id()));
        let _ = fs::remove_dir_all(&tmp);
        let mut matrix = KeyMatrix {
            provider_name: "test".to_string(),
            state: ProviderMatrixState {
                provider_name: "test".to_string(),
                keys: vec![
                    KeyState {
                        key: "key_alpha".to_string(),
                        key_id: compute_key_id("key_alpha"),
                        consumed_at: None,
                        cooldown_seconds: 60,
                        is_exhausted: false,
                        is_revoked: false,
                        cooldown_until: None,
                    },
                    KeyState {
                        key: "key_beta".to_string(),
                        key_id: compute_key_id("key_beta"),
                        consumed_at: None,
                        cooldown_seconds: 60,
                        is_exhausted: false,
                        is_revoked: false,
                        cooldown_until: None,
                    },
                ],
                default_cooldown_seconds: 60,
            },
            state_file_path: tmp.join("test_state.json"),
        };
        fs::create_dir_all(&tmp).ok();

        matrix.mark_auth_revoked("key_alpha");
        assert_eq!(matrix.get_current_key().as_deref(), Some("key_beta"));

        matrix.mark_rate_limited("key_beta", Some(12));
        assert!(!matrix.is_available());
        let eta = matrix.next_recovery_eta_secs();
        assert!(eta.is_some() && eta.unwrap() <= 12);

        let persisted_json = fs::read_to_string(&matrix.state_file_path).expect("state file saved");
        assert!(!persisted_json.contains("key_alpha"));
        assert!(!persisted_json.contains("key_beta"));
        assert!(persisted_json.contains(&compute_key_id("key_alpha")));
        let loaded: ProviderMatrixState = serde_json::from_str(&persisted_json).expect("valid json");
        let merged = KeyMatrix::merge_keys(
            vec!["key_alpha".to_string(), "key_beta".to_string()],
            Some(&loaded),
            60,
        );
        assert!(merged[0].is_revoked);
        assert_eq!(merged[0].key, "key_alpha");
        assert!(merged[1].is_exhausted);
        assert_eq!(merged[1].key, "key_beta");

        let _ = fs::remove_dir_all(&tmp);
    }
}
