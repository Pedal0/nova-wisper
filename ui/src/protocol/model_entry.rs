use serde::Deserialize;

#[derive(Debug, Clone, PartialEq, Deserialize)]
pub struct ModelEntry {
    pub key: String,
    pub label: String,
    pub available: bool,
}
