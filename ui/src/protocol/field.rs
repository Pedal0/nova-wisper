use serde::Deserialize;

use super::value::Value;

#[derive(Debug, Clone, PartialEq, Deserialize)]
pub struct Field {
    pub key: String,
    pub label: String,
    /// `bool`, `choice` or `text`.
    pub kind: String,
    pub value: Value,
    #[serde(default)]
    pub choices: Vec<String>,
}
