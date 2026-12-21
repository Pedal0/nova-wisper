use crate::pill::constants::DONE;
use crate::pill::phase::Phase;

use super::Pill;

impl Pill {
    /// Shows the queued stages in turn, each staying at least its hold; « Terminé » hides the pill after a moment.
    pub(super) fn advance(&mut self, now: f64) {
        while !self.queue.is_empty() && now - self.phase_at >= self.phase.hold() {
            let (phase, text) = self.queue.pop_front().expect("not empty");
            (self.phase, self.phase_at) = (phase, now);
            match phase {
                Phase::Final => self.set_text(text.as_deref().filter(|t| !t.is_empty()).unwrap_or("Aucun texte reconnu"), now),
                Phase::Inserted => self.hide_at = Some(now + DONE),
                _ => {}
            }
        }
    }
}
