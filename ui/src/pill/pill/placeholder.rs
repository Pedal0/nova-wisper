use crate::pill::phase::Phase;

use super::Pill;

impl Pill {
    /// What shows while there is no text yet; a flash and the final text always bring their own.
    pub fn placeholder(&self) -> Option<&'static str> {
        if !self.target.is_empty() {
            return None;
        }
        match self.phase {
            Phase::Listening | Phase::Preview => Some("Je vous écoute…"),
            Phase::Processing => Some("Finalisation de la dictée…"),
            _ => None,
        }
    }
}
