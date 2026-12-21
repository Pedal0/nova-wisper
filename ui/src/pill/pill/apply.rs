use crate::pill::phase::Phase;
use crate::protocol::In;

use super::Pill;

impl Pill {
    /// Applies one message; `Some(true)` asks the caller to show the native overlay.
    pub fn apply(&mut self, msg: &In, now: f64) -> Option<bool> {
        match msg {
            In::PillShow => {
                self.hide_at = None;
                self.queue.clear();
                (self.phase, self.phase_at) = (Phase::Listening, now);
                self.appear(now)
            }
            In::PillHide => {
                self.hide_at = None;
                self.queue.clear();
                self.visible = false;
                None
            }
            In::PillText { text } => {
                self.hide_at = None;
                if !text.is_empty() && matches!(self.phase, Phase::Listening | Phase::Preview) {
                    self.phase = Phase::Preview;
                }
                self.set_text(text, now);
                None
            }
            In::PillPhase { phase, text } => {
                if let Some(phase) = Phase::named(phase) {
                    self.queue.push_back((phase, text.clone()));
                    self.advance(now);
                }
                None
            }
            In::PillFlash { text, ms } => {
                self.queue.clear();
                (self.phase, self.phase_at) = (Phase::Status, now);
                self.set_text(text, now);
                self.hide_at = Some(now + *ms as f64 / 1000.0);
                self.appear(now)
            }
            In::PillConfig { width } => {
                self.width = *width;
                None
            }
            _ => None,
        }
    }
}
