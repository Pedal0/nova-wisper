use serde::Deserialize;

use super::field::Field;

#[derive(Debug, Clone, PartialEq, Deserialize)]
pub struct Section {
    pub title: String,
    pub fields: Vec<Field>,
    #[serde(default)]
    pub note: String,
}
