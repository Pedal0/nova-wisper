use serde::Deserialize;

#[derive(Debug, Clone, PartialEq, Deserialize)]
pub struct AppEntry {
    pub name: String,
    pub path: String,
    #[serde(default)]
    pub exe: Option<String>,
}
