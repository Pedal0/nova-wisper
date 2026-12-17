use serde::Deserialize;

#[derive(Debug, Clone, PartialEq, Default, Deserialize)]
pub struct Segment {
    pub id: String,
    pub when: String,
    pub speaker: String,
    pub text: String,
}
