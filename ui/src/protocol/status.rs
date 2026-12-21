use serde::Deserialize;

#[derive(Debug, Clone, PartialEq, Deserialize)]
pub struct Status {
    pub text: String,
    pub ok: bool,
}
