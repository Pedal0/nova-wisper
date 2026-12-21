use serde::Deserialize;

#[derive(Debug, Clone, PartialEq, Deserialize)]
pub struct Note {
    pub id: String,
    pub text: String,
    /// The date label Python formats ("Aujourd’hui, 17:05"); empty for legacy notes.
    #[serde(default)]
    pub stamp: String,
}
